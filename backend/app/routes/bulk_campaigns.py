"""Personalised PEC campaigns: explicit activation, row-level report, and no retries."""
import csv
import io
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, only_admin, need_bulk_send, may_bulk_send
from app.models import BulkCampaign, BulkRecipient, BulkSettings, BulkAttachment, Message, User
from app.services.auditing import audit
from app.services.bulk_campaigns import prepare, stats, prepare_attachments, utc
from app.schemas import AttachmentIn

router = APIRouter(prefix='/bulk-campaigns', tags=['Bulk PEC'])


class CampaignAttachmentIn(AttachmentIn):
    recipient_email: str | None = Field(default=None,max_length=254)


class PrepareIn(BaseModel):
    mailbox_id: str
    name: str = Field(default='Campagna PEC', min_length=1, max_length=140)
    source_format: Literal['csv', 'xlsx', 'text']
    content: str = Field(default='', max_length=2500000)
    source_base64: str = Field(default='', max_length=3000000)
    subject_template: str = Field(min_length=1, max_length=998)
    body_template: str = Field(min_length=1, max_length=200000)
    attachments: list[CampaignAttachmentIn] = Field(default_factory=list,max_length=100)


class BulkConfigIn(BaseModel):
    enabled: bool
    min_interval_seconds: int = Field(default=30, ge=10, le=3600)


class ConfirmIn(BaseModel):
    confirmed: bool
    scheduled_at: datetime | None = None


def check_campaign(db, user, campaign_id):
    item = db.get(BulkCampaign, campaign_id)
    if not item:
        raise HTTPException(404, 'Campagna non trovata')
    need_bulk_send(db, user, item.mailbox_id)
    return item


@router.get('/availability')
def availability(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    conf=db.get(BulkSettings,1)
    return {'enabled':bool(conf and conf.enabled)}


@router.get('/settings')
def get_settings(admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    conf = db.get(BulkSettings, 1)
    return {'enabled': bool(conf and conf.enabled),
            'min_interval_seconds': conf.min_interval_seconds if conf else 30}


@router.put('/settings')
def put_settings(payload: BulkConfigIn, request: Request,
                 admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    conf = db.get(BulkSettings, 1)
    if not conf:
        conf = BulkSettings(id=1)
        db.add(conf)
    conf.enabled = payload.enabled
    conf.min_interval_seconds = payload.min_interval_seconds
    audit(db, 'bulk.settings_changed', admin, request=request, details={
        'enabled': conf.enabled, 'min_interval_seconds': conf.min_interval_seconds})
    db.commit()
    return {'enabled': conf.enabled, 'min_interval_seconds': conf.min_interval_seconds}


@router.post('/preview')
def preview(data: PrepareIn, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    need_bulk_send(db, user, data.mailbox_id)
    parsed = prepare(data.source_format, data.content, data.source_base64,
                     data.subject_template, data.body_template)
    attachments = prepare_attachments(data.attachments, parsed['rows'])
    return {**{k: v for k, v in parsed.items() if k != 'rows'}, 'attachment_count':len(attachments)}


@router.post('', status_code=201)
def create_campaign(data: PrepareIn, request: Request, user: User = Depends(current_user),
                    db: OrmSession = Depends(get_db)):
    need_bulk_send(db, user, data.mailbox_id)
    parsed = prepare(data.source_format, data.content, data.source_base64,
                     data.subject_template, data.body_template)
    attachments = prepare_attachments(data.attachments, parsed['rows'])
    c = BulkCampaign(mailbox_id=data.mailbox_id, created_by_id=user.id, name=data.name.strip(),
                     subject_template=data.subject_template, body_template=data.body_template,
                     recipient_count=parsed['count'], status='draft')
    db.add(c)
    db.flush()
    db.add_all(BulkRecipient(campaign_id=c.id, **row) for row in parsed['rows'])
    db.add_all(BulkAttachment(campaign_id=c.id,**a) for a in attachments)
    audit(db, 'bulk.created', user, request=request, mailbox_id=c.mailbox_id,
          details={'campaign_id':c.id,'recipient_count':parsed['count']})
    db.commit()
    return stats(db, c)


@router.get('')
def list_campaigns(mailbox_id: str | None = None, offset: int = Query(0, ge=0),
                   limit: int = Query(25, ge=1, le=100), q: str | None = None,
                   status: str | None = None,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.models import Mailbox
    if mailbox_id:
        need_bulk_send(db, user, mailbox_id)
        allowed_ids = [mailbox_id]
    else:
        allowed_ids = [box.id for box in db.scalars(select(Mailbox))
                       if may_bulk_send(db,user,box)]
    query = select(BulkCampaign).where(BulkCampaign.mailbox_id.in_(allowed_ids))
    if status:
        if status not in {'draft','scheduled','running','paused','completed','completed_with_errors','cancelled','failed'}:
            raise HTTPException(422, 'Filtro stato campagna non valido')
        query = query.where(BulkCampaign.status == status)
    if q and q.strip():
        from app.services.search import bounded_matches,contains
        query=query.where(bounded_matches(db,query,BulkCampaign,[BulkCampaign.name],lambda name:contains(name,q[:140])))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.order_by(BulkCampaign.created_at.desc()).offset(min(offset,100000)).limit(limit)).all()
    return {'total':total,'items':[stats(db,c) for c in items]}


@router.get('/{campaign_id}')
def campaign_detail(campaign_id: str, offset: int = Query(0, ge=0),
                    limit: int = Query(50, ge=1, le=250),
                    user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    campaign = check_campaign(db,user,campaign_id)
    rows = db.scalars(select(BulkRecipient).where(BulkRecipient.campaign_id == campaign_id)
        .order_by(BulkRecipient.ordinal).limit(limit).offset(min(offset,100000))).all()
    return {**stats(db,campaign), 'recipients':[{**{
        k:getattr(row,k) for k in ('id','ordinal','email','status','message_id','attempted_at','finished_at','error_type')},
        'delivery_status': (db.get(Message,row.message_id).delivery_status if row.message_id and db.get(Message,row.message_id) else None)}
        for row in rows]}


@router.post('/{campaign_id}/start')
def start_campaign(campaign_id: str, payload: ConfirmIn, request: Request,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    campaign = check_campaign(db,user,campaign_id)
    config = db.get(BulkSettings,1)
    if not config or not config.enabled:
        raise HTTPException(409, 'L amministratore deve abilitare gli invii massivi')
    if not payload.confirmed:
        raise HTTPException(422, 'Confermare l invio separato di ogni PEC')
    if campaign.status not in ('draft','paused'):
        raise HTTPException(409, 'La campagna non puo essere avviata')
    if not db.scalar(select(BulkRecipient.id).where(BulkRecipient.campaign_id == campaign_id,
            BulkRecipient.status == 'pending').limit(1)):
        raise HTTPException(409, 'Nessun destinatario ancora da inviare')
    now = datetime.now(timezone.utc)
    if payload.scheduled_at and (payload.scheduled_at.tzinfo is None or utc(payload.scheduled_at) <= now):
        raise HTTPException(422,'Pianificazione non valida: scegliere una data futura con fuso orario')
    campaign.scheduled_at = utc(payload.scheduled_at)
    campaign.status='scheduled' if campaign.scheduled_at else 'running'
    if campaign.status == 'running':
        campaign.started_at = campaign.started_at or now
    audit(db,'bulk.started',user,request=request,mailbox_id=campaign.mailbox_id,
          details={'campaign_id':campaign.id,'scheduled_at':campaign.scheduled_at.isoformat() if campaign.scheduled_at else None})
    db.commit()
    return stats(db,campaign)


@router.post('/{campaign_id}/pause')
def pause_campaign(campaign_id: str, request: Request,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    campaign=check_campaign(db,user,campaign_id)
    if campaign.status not in ('running','scheduled'):
        raise HTTPException(409,'Campagna non attiva')
    campaign.status='paused'
    audit(db,'bulk.paused',user,request=request,mailbox_id=campaign.mailbox_id,
          details={'campaign_id':campaign.id})
    db.commit()
    return stats(db,campaign)


@router.post('/{campaign_id}/cancel')
def cancel_campaign(campaign_id: str, payload: ConfirmIn, request: Request,
                    user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    campaign=check_campaign(db,user,campaign_id)
    if not payload.confirmed or campaign.status not in ('running','scheduled','paused','draft'):
        raise HTTPException(409,'Conferma richiesta o campagna non annullabile')
    campaign.status='cancelled'
    campaign.completed_at=datetime.now(timezone.utc)
    db.execute(update(BulkRecipient).where(BulkRecipient.campaign_id==campaign.id,
        BulkRecipient.status=='pending').values(status='cancelled'))
    audit(db,'bulk.cancelled',user,request=request,mailbox_id=campaign.mailbox_id,
          details={'campaign_id':campaign.id})
    db.commit()
    return stats(db,campaign)


def protect_cell(value):
    value = str(value or '')
    return "'"+value if value and value.lstrip().startswith(('=','+','-','@')) else value


@router.get('/{campaign_id}/export.csv')
def report_csv(campaign_id: str, user: User=Depends(current_user),db:OrmSession=Depends(get_db)):
    campaign=check_campaign(db,user,campaign_id)
    stream=io.StringIO()
    writer=csv.writer(stream)
    writer.writerow(['ordinal','email','status','delivery_status','message_id','attempted_at','error_type'])
    rows=db.scalars(select(BulkRecipient).where(BulkRecipient.campaign_id==campaign.id)
        .order_by(BulkRecipient.ordinal)).all()
    for r in rows:
        msg=db.get(Message,r.message_id) if r.message_id else None
        writer.writerow([protect_cell(v) for v in [r.ordinal,r.email,r.status,
            msg.delivery_status if msg else '',r.message_id or '',r.attempted_at or '',r.error_type or '']])
    audit(db,'bulk.report_exported',user,mailbox_id=campaign.mailbox_id,
          details={'campaign_id':campaign.id,'rows':len(rows)})
    db.commit()
    return StreamingResponse(iter([stream.getvalue().encode('utf-8-sig')]),media_type='text/csv',
        headers={'Content-Disposition':f'attachment; filename="xtrapec-campaign-{campaign.id}.csv"',
                 'Cache-Control':'no-store'})
