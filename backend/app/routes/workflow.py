from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, need_mailbox, extra_permission
from app.models import AssignmentRule, Label, LabelMailbox, Mailbox, Message, MessageLabel, User
from app.schemas import LabelIn, LabelColorIn, RuleIn
from app.services.auditing import audit
from app.routes.messages import permitted
from app.services.imap_discovery import choose_label_color

router = APIRouter(prefix='/workflow', tags=['Workflow'])


def require_curator(db, user, box_id):
    box = need_mailbox(db, user, box_id, 'manage')
    if not box.active or not user.active:
        raise HTTPException(403, 'Solo manager e amministratori possono modificare le regole')
    return box


def label_out(item, db):
    extras = list(db.scalars(select(LabelMailbox.mailbox_id).where(LabelMailbox.label_id == item.id)))
    return {**{k: getattr(item,k) for k in ('id','mailbox_id','name','color')},
            'mailbox_ids':[item.mailbox_id,*extras]}


def label_available(db, label, mailbox_id):
    return bool(label and (label.mailbox_id == mailbox_id or db.scalar(select(LabelMailbox.id).where(
        LabelMailbox.label_id == label.id, LabelMailbox.mailbox_id == mailbox_id))))


def labels_for_mailbox(db, mailbox_id):
    return select(Label).where(or_(Label.mailbox_id == mailbox_id,
                                   Label.id.in_(select(LabelMailbox.label_id).where(LabelMailbox.mailbox_id == mailbox_id))))



def rule_out(item):
    return {k: getattr(item, k) for k in ('id', 'mailbox_id', 'name', 'active', 'priority',
                                         'match_field', 'match_text', 'expression', 'stop_processing', 'assign_user_id', 'assign_group_id', 'state', 'label_id')}


def rule_list_out(db, rows):
    """Resolve action labels in bounded batches, without exposing identity details."""
    from app.models import AccessGroup
    rows=list(rows)
    users={u.id:(' '.join((u.first_name or '',u.last_name or '')).strip() or u.username) for u in db.scalars(select(User).where(User.id.in_([r.assign_user_id for r in rows if r.assign_user_id]),User.active.is_(True),User.retired_at.is_(None)))}
    groups={g.id:g.name for g in db.scalars(select(AccessGroup).where(AccessGroup.id.in_([r.assign_group_id for r in rows if r.assign_group_id]),AccessGroup.active.is_(True),AccessGroup.retired_at.is_(None)))}
    return [{**rule_out(r),'assign_user_name':users.get(r.assign_user_id),'assign_group_name':groups.get(r.assign_group_id)} for r in rows]


@router.get('/mailboxes/{box_id}/labels')
def list_labels(box_id: str, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    need_mailbox(db, user, box_id, 'read')
    return [label_out(x,db) for x in db.scalars(labels_for_mailbox(db,box_id).order_by(Label.name))]


@router.post('/mailboxes/{box_id}/labels', status_code=201)
def create_label(box_id: str, data: LabelIn, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    targets = list(dict.fromkeys([box_id,*data.mailbox_ids]))
    if len(targets)>25: raise HTTPException(422,'Massimo 25 caselle per etichetta')
    for target in targets:
        require_curator(db,user,target)
        existing=db.scalar(labels_for_mailbox(db,target).where(Label.name == data.name.strip()))
        if existing: raise HTTPException(409,'Etichetta gia presente in una delle caselle')
    label = Label(mailbox_id=box_id, created_by_id=user.id, name=data.name.strip(), color=data.color or choose_label_color(db, box_id))
    db.add(label)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Etichetta gia presente')
    for target in targets:
        if target != box_id:db.add(LabelMailbox(label_id=label.id,mailbox_id=target))
    audit(db, 'label.created', user, request=request, mailbox_id=box_id,
          details={'label_id': label.id, 'name': label.name, 'mailbox_ids': targets})
    db.commit()
    return label_out(label,db)


@router.patch('/mailboxes/{box_id}/labels/{label_id}')
def update_label_color(box_id: str, label_id: str, payload: LabelColorIn, request: Request,
                       user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    require_curator(db, user, box_id)
    label = db.get(Label, label_id)
    if not label_available(db, label, box_id):
        raise HTTPException(404, 'Etichetta non trovata')
    targets = [label.mailbox_id, *db.scalars(select(LabelMailbox.mailbox_id).where(
        LabelMailbox.label_id == label.id)).all()]
    for target in targets:
        require_curator(db, user, target)
    previous = label.color
    label.color = payload.color.upper()
    audit(db, 'label.color_changed', user, request=request, mailbox_id=box_id,
          details={'label_id': label_id, 'before': previous, 'after': label.color})
    db.commit()
    return label_out(label, db)


@router.delete('/mailboxes/{box_id}/labels/{label_id}')
def delete_label(box_id: str, label_id: str, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    require_curator(db, user, box_id)
    label = db.get(Label, label_id)
    if not label_available(db,label,box_id):
        raise HTTPException(404, 'Etichetta non trovata')
    # Shared label removal affects every associated mailbox: require management of all.
    links=list(db.scalars(select(LabelMailbox).where(LabelMailbox.label_id == label.id)))
    for target in [label.mailbox_id,*[row.mailbox_id for row in links]]:
        require_curator(db,user,target)
    for link in links:db.delete(link)
    # Updating explicit dependent rows also works on SQLite without FK enforcement.
    for ref in db.scalars(select(MessageLabel).where(MessageLabel.label_id == label_id)).all():
        db.delete(ref)
    for rule in db.scalars(select(AssignmentRule).where(AssignmentRule.label_id == label_id)):
        rule.label_id = None
        if not rule.assign_user_id and not rule.assign_group_id and not rule.state:
            rule.active = False
    db.delete(label)
    audit(db, 'label.deleted', user, request=request, mailbox_id=box_id, details={'label_id': label_id})
    db.commit()
    return {'ok': True}


@router.get('/mailboxes/{box_id}/rules')
def list_rules(box_id: str, paginated: bool = False,
               offset: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=250),
               user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    require_curator(db, user, box_id)
    query = select(AssignmentRule).where(AssignmentRule.mailbox_id == box_id)
    if not paginated:
        return rule_list_out(db,db.scalars(query.order_by(AssignmentRule.priority, AssignmentRule.id)))
    count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(AssignmentRule.priority, AssignmentRule.id)
                      .offset(min(offset,100000)).limit(limit))
    return {'total': count, 'items': rule_list_out(db,rows)}


def validate_rule(db, box, data):
    from app.services.installation import require_enterprise
    if data.assign_user_id or data.assign_group_id:require_enterprise(db)
    if data.assign_user_id:
        target = db.get(User, data.assign_user_id)
        if not target or not target.active or target.admin_disabled or target.retired_at is not None:
            raise HTTPException(422, 'Utente di destinazione non attivo')
        from app.dependencies import mailbox_permissions
        if not mailbox_permissions(db, target, box)[0]:
            raise HTTPException(422, 'Destinatario senza permesso di lettura sulla casella')
        if box.mode != 'controlled':
            raise HTTPException(422, 'Le assegnazioni automatiche richiedono accesso controllato')
    if data.assign_group_id:
        from app.models import AccessGroup, GroupMailboxGrant
        group = db.get(AccessGroup, data.assign_group_id)
        grant = db.scalar(select(GroupMailboxGrant).where(
            GroupMailboxGrant.group_id == data.assign_group_id,
            GroupMailboxGrant.mailbox_id == box.id))
        if box.mode != 'controlled' or not group or not group.active or group.retired_at is not None or not grant or not (grant.can_read or grant.can_manage):
            raise HTTPException(422, 'Gruppo senza accesso controllato alla casella')
    if data.label_id:
        label = db.get(Label, data.label_id)
        if not label_available(db,label,box.id):
            raise HTTPException(422, 'Etichetta non associata alla casella')


@router.post('/mailboxes/{box_id}/rules', status_code=201)
def create_rule(box_id: str, data: RuleIn, request: Request, user: User = Depends(current_user),
                db: OrmSession = Depends(get_db)):
    box = require_curator(db, user, box_id)
    validate_rule(db, box, data)
    rule = AssignmentRule(mailbox_id=box_id, created_by_id=user.id,
                          **data.model_dump(exclude={'match_text'}), match_text=data.match_text.strip())
    db.add(rule)
    db.flush()
    audit(db, 'rule.created', user, request=request, mailbox_id=box_id, details={'rule_id': rule.id})
    db.commit()
    return rule_out(rule)


@router.put('/mailboxes/{box_id}/rules/{rule_id}')
def update_rule(box_id: str, rule_id: str, data: RuleIn, request: Request,
                user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    box = require_curator(db, user, box_id)
    rule = db.scalar(select(AssignmentRule).where(AssignmentRule.id==rule_id).with_for_update().execution_options(populate_existing=True))
    if not rule or rule.mailbox_id != box_id:
        raise HTTPException(404, 'Regola non trovata')
    validate_rule(db, box, data)
    for k, v in data.model_dump().items():
        if k=='stop_processing' and k not in data.model_fields_set:continue
        setattr(rule, k, v.strip() if k == 'match_text' else v)
    audit(db, 'rule.updated', user, request=request, mailbox_id=box_id, details={'rule_id': rule.id})
    db.commit()
    return rule_out(rule)


@router.delete('/mailboxes/{box_id}/rules/{rule_id}')
def delete_rule(box_id: str, rule_id: str, request: Request,
                user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    require_curator(db, user, box_id)
    rule = db.scalar(select(AssignmentRule).where(AssignmentRule.id==rule_id).with_for_update().execution_options(populate_existing=True))
    if not rule or rule.mailbox_id != box_id:
        raise HTTPException(404, 'Regola non trovata')
    db.delete(rule)
    audit(db, 'rule.deleted', user, request=request, mailbox_id=box_id, details={'rule_id': rule_id})
    db.commit()
    return {'ok': True}


@router.get('/messages/{message_id}/labels')
def message_labels(message_id: str, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    return [label_out(label,db) for label in db.scalars(select(Label).join(
        MessageLabel, Label.id == MessageLabel.label_id).where(MessageLabel.message_id == message_id))]


@router.put('/messages/{message_id}/labels/{label_id}')
def attach_label(message_id: str, label_id: str, request: Request,
                 user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.scalar(select(Message).where(Message.id==message_id).with_for_update().execution_options(populate_existing=True))
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    from app.dependencies import mailbox_permissions
    box = db.get(Mailbox, msg.mailbox_id)
    can_read, can_send, can_manage = mailbox_permissions(db, user, box)
    if not extra_permission(db,user,box,'workflow'):
        raise HTTPException(403, 'La casella consente solo lettura e download')
    label = db.get(Label, label_id)
    if not label_available(db,label,msg.mailbox_id):
        raise HTTPException(404, 'Etichetta non trovata')
    already = db.scalar(select(MessageLabel).where(MessageLabel.message_id == message_id,
                                                     MessageLabel.label_id == label_id))
    if not already:
        db.add(MessageLabel(message_id=message_id, label_id=label_id))
        audit(db, 'message.label_added', user, request=request, mailbox_id=msg.mailbox_id,
              message_id=message_id, details={'label_id': label_id})
        db.commit()
    return {'ok': True}


@router.delete('/messages/{message_id}/labels/{label_id}')
def detach_label(message_id: str, label_id: str, request: Request,
                 user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.scalar(select(Message).where(Message.id==message_id).with_for_update().execution_options(populate_existing=True))
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    from app.dependencies import mailbox_permissions
    box = db.get(Mailbox, msg.mailbox_id)
    can_read, can_send, can_manage = mailbox_permissions(db, user, box)
    if not extra_permission(db,user,box,'workflow'):
        raise HTTPException(403, 'La casella consente solo lettura e download')
    found = db.scalar(select(MessageLabel).where(MessageLabel.message_id == message_id,
                                                 MessageLabel.label_id == label_id))
    if found:
        db.delete(found)
        audit(db, 'message.label_removed', user, request=request, mailbox_id=msg.mailbox_id,
              message_id=msg.id, details={'label_id': label_id})
        db.commit()
    return {'ok': True}


from pydantic import BaseModel, Field
from app.models import RuleRun

class RulePreviewIn(BaseModel):
    include_processed: bool=False

class RuleConfirmIn(BaseModel):
    expected_count: int=Field(ge=1)

@router.post('/mailboxes/{box_id}/rules/{rule_id}/preview', status_code=202)
def preview_rule(box_id:str,rule_id:str,payload:RulePreviewIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.rule_runs import start
    box=require_curator(db,user,box_id)
    rule=db.get(AssignmentRule,rule_id)
    if not rule or rule.mailbox_id!=box.id:raise HTTPException(404,'Regola non trovata')
    if not rule.active:raise HTTPException(409,'Regola modificata o non più attiva: ripetere anteprima')
    return start(db,box,rule,user,payload.include_processed,request)

@router.get('/mailboxes/{box_id}/rule-runs/latest')
def latest_rule_run(box_id:str,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.rule_runs import out
    require_curator(db,user,box_id)
    return out(db.scalar(select(RuleRun).where(RuleRun.mailbox_id==box_id,RuleRun.actor_id==user.id).order_by(RuleRun.created_at.desc(),RuleRun.id.desc()).limit(1)))

@router.post('/mailboxes/{box_id}/rule-runs/{run_id}/confirm',status_code=202)
def confirm_rule_run(box_id:str,run_id:str,payload:RuleConfirmIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.rule_runs import confirm
    return confirm(db,box_id,run_id,user,payload.expected_count,request)

@router.post('/mailboxes/{box_id}/rule-runs/{run_id}/cancel')
def cancel_rule_run(box_id:str,run_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.rule_runs import cancel
    return cancel(db,box_id,run_id,user,request)


@router.get('/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx')
def rule_run_report(box_id:str,run_id:str,request:Request,lang:str=Query('it',pattern='^(it|en)$'),user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.rule_reports import report
    result=report(db,box_id,run_id,user,lang)
    audit(db,'rule.run_report_downloaded',user,request=request,mailbox_id=box_id,details={'run_id':run_id})
    db.commit()
    return result
