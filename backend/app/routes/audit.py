"""Filtered audit with permission-safe full CSV exports and no message bodies."""
import csv
import io
import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, or_, select, func, Text, cast
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db, SessionLocal
from app.dependencies import current_user
from app.models import AuditEvent, Mailbox, MailboxGrant, GroupMailboxGrant, GroupMember, AccessGroup, Message, User

router = APIRouter(prefix='/audit', tags=['Audit'])


def allowed_query(user, mailbox_id=None, mailbox_ids=None, user_id=None, message_id=None, action=None,
                  start=None, end=None, sender=None, recipient=None, subject=None,db=None):
    query = select(AuditEvent)
    if user.role != 'admin':
        query=query.where(or_(AuditEvent.mailbox_id.is_(None),AuditEvent.mailbox_id.in_(select(Mailbox.id).where(Mailbox.active.is_(True)))))
        group_ids=select(GroupMember.group_id).join(AccessGroup,
            AccessGroup.id == GroupMember.group_id).where(
            GroupMember.user_id == user.id, AccessGroup.active.is_(True))
        direct_read = select(MailboxGrant.mailbox_id).join(Mailbox,
            Mailbox.id==MailboxGrant.mailbox_id).where(
            MailboxGrant.user_id == user.id, Mailbox.mode == 'shared',
            or_(MailboxGrant.can_read.is_(True), MailboxGrant.can_manage.is_(True)))
        direct_manage = select(MailboxGrant.mailbox_id).join(Mailbox,
            Mailbox.id==MailboxGrant.mailbox_id).where(
            MailboxGrant.user_id == user.id, Mailbox.mode == 'controlled',
            MailboxGrant.can_manage.is_(True))
        group_read=select(GroupMailboxGrant.mailbox_id).join(Mailbox,
            Mailbox.id==GroupMailboxGrant.mailbox_id).where(
            GroupMailboxGrant.group_id.in_(group_ids),Mailbox.mode=='shared',
            or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))
        group_manage=select(GroupMailboxGrant.mailbox_id).join(Mailbox,
            Mailbox.id==GroupMailboxGrant.mailbox_id).where(
            GroupMailboxGrant.group_id.in_(group_ids),Mailbox.mode=='controlled',
            GroupMailboxGrant.can_manage.is_(True))
        visible = or_(AuditEvent.mailbox_id.in_(direct_read),
                      AuditEvent.mailbox_id.in_(group_read))
        if user.role != 'readonly':
            visible = or_(visible,AuditEvent.mailbox_id.in_(direct_manage),
                          AuditEvent.mailbox_id.in_(group_manage))
        query=query.where(visible)
    if mailbox_ids is not None:
        # Repeated mailbox UUIDs are conjunctively scoped by the access query above.
        if len(mailbox_ids) > 100:
            raise HTTPException(status_code=422, detail='Seleziona al massimo 100 caselle')
        query = query.where(AuditEvent.mailbox_id.in_(mailbox_ids))
    if mailbox_id:
        query = query.where(AuditEvent.mailbox_id == mailbox_id)
    if user_id:
        query = query.where(AuditEvent.actor_user_id == user_id)
    if message_id:
        query = query.where(AuditEvent.message_id == message_id)
    if action:
        query = query.where(AuditEvent.action.ilike('%' + action[:90] + '%'))
    if start:
        query = query.where(AuditEvent.at >= start)
    if end:
        query = query.where(AuditEvent.at <= end)
    if any((sender, subject, recipient)):
        from app.services.search import bounded_matches,contains
        if db is None:raise HTTPException(422,'Ricerca audit non disponibile')
        msgq=select(Message).where(Message.id.in_(query.with_only_columns(AuditEvent.message_id)))
        match=bounded_matches(db,msgq,Message,[Message.sender,Message.recipients,Message.subject],lambda a,b,c:(not sender or contains(a,sender[:254])) and (not recipient or contains(b,recipient[:254])) and (not subject or contains(c,subject[:200])))
        query=query.where(AuditEvent.message_id.in_(select(Message.id).where(match)))
    return query


def args(mailbox_id, mailbox_ids, user_id, message_id, action, start, end, sender, recipient, subject):
    return dict(mailbox_id=mailbox_id, mailbox_ids=mailbox_ids, user_id=user_id, message_id=message_id,
                action=action, start=start, end=end, sender=sender,
                recipient=recipient, subject=subject)


def visible_details(db,user,event):
    details=event.details or {}
    # A subsequent change from controlled to shared must not disclose rejection notes.
    if event.action=='message.assignment_rejected' and user.role!='admin':
        from app.dependencies import mailbox_permissions
        box=db.get(Mailbox,event.mailbox_id) if event.mailbox_id else None
        if not box or not mailbox_permissions(db,user,box)[2]:
            return {k:v for k,v in details.items() if k!='note'}
    return details


@router.get('')
def get_audit(mailbox_id: str | None = None, mailbox_ids: list[str] | None = Query(default=None), user_id: str | None = None,
              message_id: str | None = None, action: str | None = None,
              start: datetime | None = None, end: datetime | None = None,
              sender: str | None = None, recipient: str | None = None, subject: str | None = None,
              limit: int = Query(default=100, ge=1, le=500),
              offset: int = Query(default=0, ge=0, le=100000),
              user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    query = allowed_query(user, db=db, **args(mailbox_id, mailbox_ids, user_id, message_id, action,
                                       start, end, sender, recipient, subject))
    count = db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(db.scalars(query.order_by(AuditEvent.at.desc()).limit(limit).offset(offset)))
    actors={u.id:u for u in db.scalars(select(User).where(User.id.in_({it.actor_user_id for it in items if it.actor_user_id})))}
    def address(it):
        snapshot=(it.details or {}).get('actor_email')
        if isinstance(snapshot,str):return snapshot
        u=actors.get(it.actor_user_id)
        return (u.retired_email or u.email) if u else None
    return {'total': count, 'items': [
        {**{k: getattr(it, k) for k in ('id', 'at', 'action', 'actor_user_id', 'actor_username',
                                     'mailbox_id', 'message_id', 'ip')}, 'details':visible_details(db,user,it), 'actor_email':address(it)} for it in items]}


def safe_csv(value):
    """Prevent spreadsheet formula evaluation on untrusted metadata."""
    text = '' if value is None else str(value)
    return "'" + text if text.lstrip().startswith(('=', '+', '-', '@')) else text


@router.get('/export.csv')
def export_csv(mailbox_id: str | None = None, mailbox_ids: list[str] | None = Query(default=None), user_id: str | None = None,
               message_id: str | None = None, action: str | None = None,
               start: datetime | None = None, end: datetime | None = None,
               sender: str | None = None, recipient: str | None = None,
               subject: str | None = None,
               user: User = Depends(current_user)):
    filters = args(mailbox_id, mailbox_ids, user_id, message_id, action, start, end, sender, recipient, subject)
    # Snapshot only stable principal fields; new session in generator prevents
    # dependency's db from closing before streaming begins.
    role, principal_id = user.role, user.id

    def stream():
        yield '\ufeff'
        buf = io.StringIO()
        writer = csv.writer(buf)
        header = ['timestamp', 'action', 'email', 'user_id', 'mailbox_id', 'message_id',
                  'sender', 'recipients', 'subject', 'ip', 'details_json']
        writer.writerow(header)
        yield buf.getvalue()
        with SessionLocal() as db:
            principal = db.get(User, principal_id)
            if not principal or not principal.active:
                return
            query = allowed_query(principal, db=db, **filters)
            query = query.outerjoin(Message, Message.id == AuditEvent.message_id).add_columns(
                Message.sender, Message.recipients, Message.subject).order_by(AuditEvent.at.desc())
            # Cap server load; can request narrower time window for large datasets.
            for event, mail_sender, mail_recipients, mail_subject in db.execute(query.limit(50000)).yield_per(500):
                buf.seek(0)
                buf.truncate(0)
                actor=db.get(User,event.actor_user_id) if event.actor_user_id else None
                address=(event.details or {}).get('actor_email') or ((actor.retired_email or actor.email) if actor else '')
                fields = [event.at.isoformat(), event.action, address,
                          event.actor_user_id or '', event.mailbox_id or '', event.message_id or '',
                          mail_sender or '', '; '.join(mail_recipients or []), mail_subject or '',
                          event.ip or '', json.dumps(visible_details(db,principal,event), ensure_ascii=False)]
                writer.writerow([safe_csv(item) for item in fields])
                yield buf.getvalue()

    return StreamingResponse(stream(), media_type='text/csv; charset=utf-8', headers={
        'Content-Disposition': 'attachment; filename="xtrapec-audit.csv"',
        'Cache-Control': 'no-store',
        'X-Content-Type-Options': 'nosniff',
    })
