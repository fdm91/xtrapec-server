"""Mailbox-scoped bearer API tokens. Tokens never grant access to UI endpoints."""
from datetime import datetime, timedelta, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin, current_user
from app.models import ApiToken, Mailbox, Message, User, Label, LabelMailbox
from app.schemas import TokenIn, SendIn, StateIn, AssignmentsIn, LabelIn, LabelColorIn, RuleIn
from app.security import random_token, token_hash
from app.services.auditing import audit
from app.services.storage import resolve_eml
from app.services.antivirus import require_access
from app.services.mime import attachments
from app.services.outgoing import decode_attachment, send_outbound, MAX_ATTACHMENTS_TOTAL
from app.serializers import mailbox_out, message_out, current_message_outputs

router = APIRouter(prefix='/integrations', tags=['Integration Tokens'])
external = APIRouter(prefix='/external', tags=['External API'])


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def token_out(token):
    return {k: getattr(token, k) for k in ('id', 'label', 'mailbox_ids', 'scopes',
                                          'created_by_id', 'created_at', 'expires_at', 'revoked_at')}


@router.get('/tokens')
def list_tokens(paginated: bool = False, offset: int = Query(default=0, ge=0),
                limit: int = Query(default=25, ge=1, le=250),
                admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    query = select(ApiToken)
    if not paginated:
        return [token_out(x) for x in db.scalars(query.order_by(ApiToken.created_at.desc()))]
    count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(query.order_by(ApiToken.created_at.desc()).limit(limit).offset(min(offset,100000)))
    return {'total': count, 'items': [token_out(x) for x in items]}


@router.post('/tokens', status_code=201)
def create_token(data: TokenIn, request: Request, admin: User = Depends(only_admin),
                 db: OrmSession = Depends(get_db)):
    ids = list(dict.fromkeys(data.mailbox_ids))
    scopes = list(dict.fromkeys(data.scopes))
    boxes = list(db.scalars(select(Mailbox.id).where(Mailbox.id.in_(ids))))
    if len(boxes) != len(ids):
        raise HTTPException(422, 'Caselle selezionate non valide')
    secret = 'mp_' + random_token()
    token = ApiToken(label=data.label.strip(), token_hash=token_hash(secret), mailbox_ids=ids,
                     scopes=scopes, created_by_id=admin.id,
                     expires_at=datetime.now(timezone.utc) + timedelta(days=data.expires_in_days))
    db.add(token)
    db.flush()
    audit(db, 'integration.token_created', admin, request=request,
          details={'token_id': token.id, 'scopes': scopes, 'mailbox_count': len(ids)})
    db.commit()
    return {**token_out(token), 'token': secret, 'warning': 'Copiare ora: il token non sara piu mostrato'}


@router.delete('/tokens/{token_id}')
def revoke_token(token_id: str, request: Request, admin: User = Depends(only_admin),
                 db: OrmSession = Depends(get_db)):
    token = db.get(ApiToken, token_id)
    if not token:
        raise HTTPException(404, 'Token non trovato')
    token.revoked_at = datetime.now(timezone.utc)
    audit(db, 'integration.token_revoked', admin, request=request, details={'token_id': token.id})
    db.commit()
    return {'ok': True}


def bearer_token(authorization: Annotated[str | None, Header()] = None,
                 db: OrmSession = Depends(get_db)) -> ApiToken:
    from app.services.installation import require_enterprise
    require_enterprise(db)
    if not authorization or not authorization.startswith('Bearer '):
        raise HTTPException(401, 'Bearer token richiesto', headers={'WWW-Authenticate': 'Bearer'})
    raw = authorization[7:].strip()
    if not raw.startswith('mp_') or len(raw) > 200 or len(raw) < 35:
        raise HTTPException(401, 'Token non valido', headers={'WWW-Authenticate': 'Bearer'})
    token = db.scalar(select(ApiToken).where(ApiToken.token_hash == token_hash(raw)))
    if not token or token.revoked_at or token.expires_at and utc(token.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Token revocato o scaduto', headers={'WWW-Authenticate': 'Bearer'})
    creator=db.get(User,token.created_by_id) if token.created_by_id else None
    if not creator or not creator.active or creator.admin_disabled or creator.password_change_required or creator.role!='admin':raise HTTPException(401,'Token non abilitato: amministratore non attivo')
    return token


def require_scope(token, mailbox_id, scope, db=None):
    if db is not None:
        box=db.get(Mailbox,mailbox_id)
        if not box or not box.active: raise HTTPException(403, 'Casella PEC disabilitata')
    if scope in ('read','download'):
        raise HTTPException(403,'Consultazione PEC riservata alla sessione applicativa')
    if scope not in token.scopes or mailbox_id not in token.mailbox_ids:
        raise HTTPException(403, 'Permesso insufficiente per questa casella')


@external.get('/mailboxes')
def external_boxes(token: ApiToken = Depends(bearer_token), db: OrmSession = Depends(get_db)):
    if not any(scope in token.scopes for scope in ('read', 'download', 'send', 'manage')):
        raise HTTPException(403, 'Nessun permesso')
    return [{'id': x.id, 'name': x.name, 'email_address': x.email_address}
            for x in db.scalars(select(Mailbox).where(Mailbox.id.in_(token.mailbox_ids),Mailbox.active.is_(True)))]


@external.get('/messages')
def external_messages(mailbox_id: str, limit: int = 50, offset: int = 0,
                      token: ApiToken = Depends(bearer_token), db: OrmSession = Depends(get_db)):
    require_scope(token, mailbox_id, 'read', db)
    rows = db.scalars(select(Message).where(Message.mailbox_id == mailbox_id)
                      .order_by(Message.received_at.desc()).limit(min(max(1, limit), 100))
                      .offset(max(0, offset)))
    return current_message_outputs(db,rows)


@external.get('/messages/{message_id}')
def external_message(message_id: str, token: ApiToken = Depends(bearer_token),
                     db: OrmSession = Depends(get_db)):
    row = db.get(Message, message_id)
    if not row:
        raise HTTPException(404, 'Messaggio non trovato')
    require_scope(token, row.mailbox_id, 'read', db)
    require_access(db,row)
    return {**current_message_outputs(db,[row])[0], 'body_text': row.body_text}


@external.get('/messages/{message_id}/eml')
def external_eml(message_id: str, token: ApiToken = Depends(bearer_token),
                 db: OrmSession = Depends(get_db)):
    row = db.get(Message, message_id)
    if not row:
        raise HTTPException(404, 'Messaggio non trovato')
    require_scope(token, row.mailbox_id, 'download', db)
    try:
        path = resolve_eml(row.raw_path)
    except FileNotFoundError:
        raise HTTPException(404, 'EML non disponibile')
    audit(db, 'integration.download_eml', mailbox_id=row.mailbox_id, message_id=row.id,
          details={'token_id': token.id})
    db.commit()
    require_access(db,row)
    raw = path.read_bytes()
    require_access(db,row,raw)
    return Response(raw,media_type='message/rfc822',headers={'Content-Disposition':f'attachment; filename="{row.id}.eml"','Cache-Control':'no-store'})


@external.get('/messages/{message_id}/attachments/{index}')
def external_attachment(message_id: str, index: int, token: ApiToken = Depends(bearer_token),
                        db: OrmSession = Depends(get_db)):
    row = db.get(Message, message_id)
    if not row:
        raise HTTPException(404, 'Messaggio non trovato')
    require_scope(token, row.mailbox_id, 'download', db)
    try:
        require_access(db,row)
        raw = resolve_eml(row.raw_path).read_bytes()
        require_access(db,row,raw)
        parts = attachments(raw)
    except FileNotFoundError:
        raise HTTPException(404, 'EML non disponibile')
    if index < 0 or index >= len(parts):
        raise HTTPException(404, 'Allegato non trovato')
    content = parts[index].get_payload(decode=True) or b''
    audit(db, 'integration.download_attachment', mailbox_id=row.mailbox_id, message_id=row.id,
          details={'token_id': token.id, 'index': index})
    db.commit()
    from urllib.parse import quote
    from app.services.outgoing import safe_filename
    name = safe_filename(parts[index].get_filename() or f'allegato-{index + 1}')
    return Response(content=content, media_type='application/octet-stream', headers={
        'Content-Disposition': f"attachment; filename*=UTF-8''{quote(name)}",
        'X-Content-Type-Options': 'nosniff'
    })


@external.post('/send', status_code=201)
def external_send(data: SendIn, request: Request,
                  token: ApiToken = Depends(bearer_token), db: OrmSession = Depends(get_db)):
    require_scope(token, data.mailbox_id, 'send', db)
    box = db.get(Mailbox, data.mailbox_id)
    creator = db.get(User, token.created_by_id) if token.created_by_id else None
    if not box or not box.active or not creator or not creator.active or creator.admin_disabled or creator.role != 'admin':
        raise HTTPException(403, 'Token non abilitato all invio')
    if data.reply_message_id:raise HTTPException(403,'Risposta non autorizzata per questo messaggio')
    if data.forward_message_id:
        origin=db.get(Message,data.forward_message_id)
        if not origin:raise HTTPException(403,'Inoltro non autorizzato')
        require_scope(token,origin.mailbox_id,'read',db)
    files = [decode_attachment(item) for item in data.attachments]
    if sum(len(content) for _, _, content in files) > MAX_ATTACHMENTS_TOTAL:
        raise HTTPException(413, 'Allegati troppo grandi')
    audit(db, 'integration.send_requested', mailbox_id=box.id,
          details={'token_id': token.id, 'recipient_count': len(data.to) + len(data.cc) + len(data.bcc)})
    db.commit()
    # The full outgoing message audit records the creating admin; a separate
    # event above identifies the exact delegated API token.
    return send_outbound(db, box, creator, request, to=data.to, cc=data.cc, bcc=data.bcc,
                         subject=data.subject, body=data.body, in_reply_to=data.in_reply_to, files=files,body_html=data.body_html,forward_message_id=data.forward_message_id)


def management_actor(db,token,mailbox_id,request,operation,message_id=None):
    require_scope(token, mailbox_id, 'manage', db)
    actor=db.get(User,token.created_by_id) if token.created_by_id else None
    if not actor or not actor.active or actor.admin_disabled or actor.role!='admin':raise HTTPException(403,'Token non abilitato alla gestione')
    audit(db,'integration.manage_requested',actor,request=request,mailbox_id=mailbox_id,message_id=message_id,details={'token_id':token.id,'operation':operation})
    # The delegated operation commits its own mutation and audit in the same transaction.
    return actor


def managed_message(db,token,message_id,request,operation):
    msg=db.get(Message,message_id)
    if not msg:raise HTTPException(404,'Messaggio non trovato')
    actor=management_actor(db,token,msg.mailbox_id,request,operation,message_id)
    return msg,actor


@external.patch('/messages/{message_id}/state')
def external_state(message_id:str,data:StateIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.messages import set_state
    msg,actor=managed_message(db,token,message_id,request,'state')
    set_state(msg.id,data,request,actor,db)
    return {'ok':True,'id':msg.id,'workflow_state':msg.workflow_state}

@external.put('/messages/{message_id}/assignments')
def external_assignments(message_id:str,data:AssignmentsIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.messages import set_assignments
    msg,actor=managed_message(db,token,message_id,request,'assignments')
    set_assignments(msg.id,data,request,actor,db)
    return {'ok':True,'id':msg.id}

@external.put('/messages/{message_id}/labels/{label_id}')
def external_attach_label(message_id:str,label_id:str,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import attach_label
    msg,actor=managed_message(db,token,message_id,request,'attach_label')
    result=attach_label(msg.id,label_id,request,actor,db);db.commit();return result

@external.delete('/messages/{message_id}/labels/{label_id}')
def external_detach_label(message_id:str,label_id:str,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import detach_label
    msg,actor=managed_message(db,token,message_id,request,'detach_label')
    result=detach_label(msg.id,label_id,request,actor,db);db.commit();return result

@external.get('/mailboxes/{mailbox_id}/labels')
def external_labels(mailbox_id:str,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import labels_for_mailbox,label_out
    from app.models import Label
    require_scope(token, mailbox_id, 'read', db)
    # Do not disclose IDs of shared mailboxes outside the token scope.
    rows=[label_out(l,db) for l in db.scalars(labels_for_mailbox(db,mailbox_id).order_by(Label.name))]
    for row in rows:
        row['mailbox_ids']=[mid for mid in row['mailbox_ids'] if mid in token.mailbox_ids]
        if row['mailbox_id'] not in token.mailbox_ids:row['mailbox_id']=mailbox_id
    return rows

@external.post('/mailboxes/{mailbox_id}/labels',status_code=201)
def external_create_label(mailbox_id:str,data:LabelIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import create_label
    for mid in data.mailbox_ids:require_scope(token, mid, 'manage', db)
    actor=management_actor(db,token,mailbox_id,request,'create_label')
    return create_label(mailbox_id,data,request,actor,db)


def require_all_label_mailboxes(db,token,mailbox_id,label_id):
    from app.routes.workflow import label_available
    label=db.get(Label,label_id)
    if not label_available(db,label,mailbox_id):raise HTTPException(404,'Etichetta non trovata')
    for mid in [label.mailbox_id,*db.scalars(select(LabelMailbox.mailbox_id).where(LabelMailbox.label_id==label_id))]:require_scope(token, mid, 'manage', db)

@external.patch('/mailboxes/{mailbox_id}/labels/{label_id}')
def external_label_color(mailbox_id:str,label_id:str,data:LabelColorIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import update_label_color
    require_scope(token, mailbox_id, 'manage', db);require_all_label_mailboxes(db,token,mailbox_id,label_id)
    actor=management_actor(db,token,mailbox_id,request,'label_color')
    return update_label_color(mailbox_id,label_id,data,request,actor,db)

@external.delete('/mailboxes/{mailbox_id}/labels/{label_id}')
def external_delete_label(mailbox_id:str,label_id:str,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import delete_label
    require_scope(token, mailbox_id, 'manage', db);require_all_label_mailboxes(db,token,mailbox_id,label_id)
    actor=management_actor(db,token,mailbox_id,request,'delete_label')
    return delete_label(mailbox_id,label_id,request,actor,db)

@external.get('/mailboxes/{mailbox_id}/rules')
def external_rules(mailbox_id:str,offset:int=Query(0,ge=0),limit:int=Query(20,ge=1,le=250),token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import list_rules
    require_scope(token, mailbox_id, 'manage', db)
    actor=db.get(User,token.created_by_id)
    return list_rules(mailbox_id,True,offset,limit,actor,db)

@external.post('/mailboxes/{mailbox_id}/rules',status_code=201)
def external_create_rule(mailbox_id:str,data:RuleIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import create_rule
    actor=management_actor(db,token,mailbox_id,request,'create_rule')
    return create_rule(mailbox_id,data,request,actor,db)

@external.put('/mailboxes/{mailbox_id}/rules/{rule_id}')
def external_update_rule(mailbox_id:str,rule_id:str,data:RuleIn,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import update_rule
    actor=management_actor(db,token,mailbox_id,request,'update_rule')
    return update_rule(mailbox_id,rule_id,data,request,actor,db)

@external.delete('/mailboxes/{mailbox_id}/rules/{rule_id}')
def external_delete_rule(mailbox_id:str,rule_id:str,request:Request,token:ApiToken=Depends(bearer_token),db:OrmSession=Depends(get_db)):
    from app.routes.workflow import delete_rule
    actor=management_actor(db,token,mailbox_id,request,'delete_rule')
    return delete_rule(mailbox_id,rule_id,request,actor,db)
