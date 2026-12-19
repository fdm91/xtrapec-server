from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import select, func, update, or_, and_, exists
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, mailbox_permissions
from app.models import Mailbox, Notification, User, UserEmailPreference, MailboxEmailPreference, SystemMailSettings, MailboxGrant, GroupMailboxGrant, GroupMember, AccessGroup, Message, MessageAssignee, MessageGroupAssignee
from app.schemas import NotificationPrefsIn, EmailPrefsIn, MailboxEmailPrefsIn
from app.services.auditing import audit
from app.services.host_storage import DISK_KINDS
PLATFORM_KINDS = ('retention_paused','backup_failure','audit_integrity_alert','initial_sync_report', *DISK_KINDS)

router = APIRouter(prefix='/notifications', tags=['Notifications'])


def visible(db, user, notification):
    if not notification.in_app_visible:
        return False
    if notification.mailbox_id is not None:
        from app.services.notifications import in_app_allowed
        if not in_app_allowed(db,user,notification.mailbox_id,notification.kind):return False
    if notification.mailbox_id is None:
        return user.role=='admin' and user.active and not user.admin_disabled and notification.kind in PLATFORM_KINDS
    box = db.get(Mailbox, notification.mailbox_id)
    if not box or not box.active:
        return False
    read, _send, manage = mailbox_permissions(db, user, box)
    if notification.message_id:
        from app.routes.messages import may_view_message
        if not may_view_message(db,user,db.get(Message,notification.message_id)):return False
    if box.mode == 'controlled' and not manage and notification.kind not in ('sync_error', 'quota'):
        msg = db.get(Message, notification.message_id) if notification.message_id else None
        from app.services.assignments import is_assigned
        if not msg or not is_assigned(db, msg, user):
            return False
    return read


def visible_query(db,user):
    """Filter current ACL before count/pagination/mutations, not after LIMIT."""
    q=select(Notification).outerjoin(Mailbox,Mailbox.id==Notification.mailbox_id).where(
        Notification.user_id==user.id,Notification.in_app_visible.is_(True))
    if not user.active or user.admin_disabled:return q.where(False)
    from app.models import UserEmailPreference
    global_pref=db.get(UserEmailPreference,user.id)
    if global_pref and not global_pref.push_enabled:q=q.where(Notification.mailbox_id.is_(None))
    clauses=[]
    for kind,key,enabled in (('new_mail','new_mail',user.notify_new_mail),('assigned','assigned',user.notify_new_mail),('sync_error','sync_errors',user.notify_errors),('quota','quota_alerts',user.notify_errors)):
        if enabled:
            disabled=select(MailboxEmailPreference.mailbox_id).where(MailboxEmailPreference.user_id==user.id,or_(MailboxEmailPreference.in_app_enabled.is_(False),MailboxEmailPreference.push_enabled.is_(False),getattr(MailboxEmailPreference,'notify_'+key).is_(False)))
            clauses.append(and_(Notification.kind==kind,~Notification.mailbox_id.in_(disabled)))
    q=q.where(or_(Notification.mailbox_id.is_(None),*clauses))
    if user.role=='admin':return q.where(or_(Mailbox.active.is_(True),and_(Notification.mailbox_id.is_(None),Notification.kind.in_(PLATFORM_KINDS))))
    q=q.where(Mailbox.active.is_(True))
    from app.services.installation import mode,private_scope
    if mode(db)=='private':
        return q.where(Mailbox.id.in_(private_scope(user)),or_(Notification.message_id.is_(None),Notification.message_id.in_(select(Message.id).where(Message.mailbox_id.in_(private_scope(user))))))
    groups=select(GroupMember.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True))
    direct=select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,or_(MailboxGrant.can_read.is_(True),MailboxGrant.can_manage.is_(True)))
    grouped=select(GroupMailboxGrant.mailbox_id).where(GroupMailboxGrant.group_id.in_(groups),or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))
    manage=or_(Mailbox.id.in_(select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,MailboxGrant.can_manage.is_(True))),Mailbox.id.in_(select(GroupMailboxGrant.mailbox_id).where(GroupMailboxGrant.group_id.in_(groups),GroupMailboxGrant.can_manage.is_(True)))) if user.role!='readonly' else False
    assigned=exists(select(Message.id).where(Message.id==Notification.message_id,or_(Message.assigned_to_user_id==user.id,Message.id.in_(select(MessageAssignee.message_id).where(MessageAssignee.user_id==user.id)),Message.id.in_(select(MessageGroupAssignee.message_id).join(GroupMailboxGrant,GroupMailboxGrant.group_id==MessageGroupAssignee.group_id).where(MessageGroupAssignee.group_id.in_(groups),GroupMailboxGrant.mailbox_id==Message.mailbox_id,or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))))))
    from app.routes.messages import _visibility_query
    visible_messages=_visibility_query(db,user).with_only_columns(Message.id).correlate(None)
    return q.where(or_(Mailbox.id.in_(direct),Mailbox.id.in_(grouped)),or_(Mailbox.mode=='shared',manage,Notification.kind.in_(('sync_error','quota')),assigned),or_(Notification.message_id.is_(None),Notification.message_id.in_(visible_messages)))


@router.get('')
def list_notifications(user: User = Depends(current_user), db: OrmSession = Depends(get_db), offset:int=0, limit:int=50):
    offset=max(0,min(offset,1000000));limit=max(1,min(limit,100))
    q=visible_query(db,user)
    total=db.scalar(select(func.count()).select_from(q.subquery())) or 0
    unread=db.scalar(select(func.count()).select_from(q.where(Notification.read_at.is_(None)).subquery())) or 0
    rows=db.scalars(q.order_by(Notification.created_at.desc(),Notification.id.desc()).offset(offset).limit(limit)).all()
    return {'unread':unread,'total':total,'items':[{k:getattr(n,k) for k in ('id','mailbox_id','message_id','kind','title','created_at','read_at')} for n in rows]}


def change_visible(db,user,values,notification_id=None,unread=False):
    q=visible_query(db,user).with_only_columns(Notification.id)
    if notification_id is not None:q=q.where(Notification.id==notification_id)
    if unread:q=q.where(Notification.read_at.is_(None))
    return db.execute(update(Notification).where(Notification.user_id==user.id,Notification.id.in_(q)).values(**values).execution_options(synchronize_session="fetch")).rowcount


@router.delete('')
def dismiss_all(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    count=change_visible(db,user,{'in_app_visible':False})
    if count:audit(db,'notification.dismiss_all',user,request=request,details={'count':count})
    db.commit();return {'count':count}


@router.delete('/{notification_id}')
def dismiss_one(notification_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    count=change_visible(db,user,{'in_app_visible':False},notification_id)
    if not count:raise HTTPException(404,'Notifica non disponibile')
    audit(db,'notification.dismiss',user,request=request,details={'notification_id':notification_id})
    db.commit();return {'ok':True}


@router.get('/email-preferences')
def email_preferences(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.services.system_mail import user_email_choices
    global_choices = user_email_choices(db, user)
    boxes = []
    for box in db.scalars(select(Mailbox).where(Mailbox.active.is_(True)).order_by(Mailbox.name)):
        if not mailbox_permissions(db, user, box)[0]:
            continue
        preference = db.get(MailboxEmailPreference, (user.id, box.id))
        boxes.append({'mailbox_id': box.id, 'name': box.name, 'mode': box.mode,'can_manage':mailbox_permissions(db,user,box)[2],
                      **{k:global_choices[k] and (getattr(preference,k) if preference else True) for k in ('new_mail','assigned','sync_errors','quota_alerts')},
                      **{k:getattr(preference,k) if preference else True for k in ('push_enabled','in_app_enabled','notify_new_mail','notify_assigned','notify_sync_errors','notify_quota_alerts')}})
    config = db.get(SystemMailSettings, 1)
    return {'global': global_choices, 'mailboxes': boxes,
            'platform_enabled': bool(config and config.enabled),
            'platform_channels': {
                'new_mail': bool(config and config.enabled and config.send_new_mail),
                'assigned': bool(config and config.enabled and config.send_new_mail),
                'sync_errors': bool(config and config.enabled and config.send_sync_errors),
                'quota_alerts': bool(config and config.enabled and config.send_quota_alerts)}}


@router.put('/email-preferences')
def save_email_preferences(data: EmailPrefsIn, request: Request,
                           user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    item = db.get(UserEmailPreference, user.id)
    if item is None:
        item = UserEmailPreference(user_id=user.id)
        db.add(item)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    for key in ('new_mail','assigned','sync_errors','quota_alerts'):
        if not getattr(data,key):
            db.execute(update(MailboxEmailPreference).where(MailboxEmailPreference.user_id==user.id).values({key:False}))
    audit(db, 'user.email_preferences', user, request=request, details=data.model_dump())
    db.commit()
    return data.model_dump()


@router.put('/email-preferences/mailboxes/{box_id}')
def save_mailbox_email_preferences(box_id: str, data: MailboxEmailPrefsIn, request: Request,
                                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    box = db.get(Mailbox, box_id)
    if not box or not box.active or not mailbox_permissions(db, user, box)[0]:
        raise HTTPException(403, 'Casella PEC non autorizzata')
    item = db.get(MailboxEmailPreference, (user.id, box_id))
    if item is None:
        item = MailboxEmailPreference(user_id=user.id, mailbox_id=box_id)
        db.add(item)
    values=data.model_dump(exclude_none=True)
    from app.services.system_mail import user_email_choices
    glob=user_email_choices(db,user)
    for key in ('new_mail','assigned','sync_errors','quota_alerts'):
        if not glob[key]:values[key]=False
    if 'push_enabled' in values or 'in_app_enabled' in values:
        enabled=all(values.get(k,True) for k in ('push_enabled','in_app_enabled'))
        values.update(push_enabled=enabled,in_app_enabled=enabled)
    for key in ('new_mail','assigned','sync_errors','quota_alerts'):
        if not (user.notify_new_mail if key in ('new_mail','assigned') else user.notify_errors):values['notify_'+key]=False
    if not mailbox_permissions(db,user,box)[2]:
        for key in ('sync_errors','quota_alerts'):values.pop(key,None)
    for key,value in values.items():
        setattr(item,key,value)
    audit(db, 'user.mailbox_email_preferences', user, request=request,
          mailbox_id=box_id, details=data.model_dump())
    db.commit()
    return {'mailbox_id': box_id, **{k:getattr(item,k) for k in ('new_mail','assigned','push_enabled','in_app_enabled','sync_errors','quota_alerts','notify_new_mail','notify_assigned','notify_sync_errors','notify_quota_alerts')}}


@router.post('/read-all')
def read_all(request: Request, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    count=change_visible(db,user,{'read_at':datetime.now(timezone.utc)},unread=True)
    if count:
        audit(db, 'notification.read_all', user, request=request, details={'count': count})
    db.commit()
    return {'count': count}


@router.post('/{notification_id}/read')
def mark_read(notification_id: str, request: Request,
              user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != user.id or not visible(db, user, row):
        raise HTTPException(404, 'Notifica non disponibile')
    row.read_at = datetime.now(timezone.utc)
    db.commit()
    return {'ok': True}


@router.patch('/preferences')
def update_preferences(data: NotificationPrefsIn, request: Request,
                       user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if db.get(UserEmailPreference,user.id) is None:
        from app.services.system_mail import user_email_choices
        db.add(UserEmailPreference(user_id=user.id,**user_email_choices(db,user)))
    for enabled,keys in ((data.notify_new_mail,('notify_new_mail','notify_assigned')),(data.notify_errors,('notify_sync_errors','notify_quota_alerts'))):
        if not enabled:db.execute(update(MailboxEmailPreference).where(MailboxEmailPreference.user_id==user.id).values({k:False for k in keys}))
    user.notify_new_mail = data.notify_new_mail
    user.notify_errors = data.notify_errors
    audit(db, 'user.notification_preferences', user, request=request,
          details=data.model_dump())
    db.commit()
    return {'notify_new_mail': user.notify_new_mail, 'notify_errors': user.notify_errors}
