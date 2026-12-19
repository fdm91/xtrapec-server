"""Admin-only platform reports, persistent dedupe and generic push payloads."""
from uuid import NAMESPACE_URL, uuid5
from sqlalchemy import select,text
from app.models import User,EmailOutbox,Notification,IntegrationSettings,BrowserPushSubscription
from app.services.system_mail import enqueue

def emit(db,kind,event_id,subject_it,subject_en,body_it,body_en):
    # Keep deduplication and in-app creation atomic even when email transport is disabled.
    if db.bind.dialect.name=='postgresql':db.execute(text('SELECT pg_advisory_xact_lock(87204119213050)'))
    from app.services.browser_push import authorized_platform,enqueue_push
    config=db.get(IntegrationSettings,1)
    for user in db.scalars(select(User).where(User.role=='admin',User.active.is_(True),User.admin_disabled.is_(False),User.retired_at.is_(None))):
        key=f'{kind}:{event_id}:{user.id}'
        subject=subject_en if user.locale=='en' else subject_it;body=body_en if user.locale=='en' else body_it
        notification_id = str(uuid5(NAMESPACE_URL, 'xtrapec:admin-alert:' + key))
        # Legacy versions used the email outbox as the event dedupe record.
        if db.get(Notification, notification_id) or db.scalar(select(EmailOutbox.id).where(EmailOutbox.dedupe_key == key)):
            continue
        enqueue(db,key=key,address=user.email,subject=subject,body=body,kind=kind,user_id=user.id)
        n=Notification(id=notification_id,user_id=user.id,kind=kind,title=subject[:200],in_app_visible=True);db.add(n);db.flush()
        if config and config.push_enabled and config.vapid_private_encrypted:
            subs=[s for s in db.scalars(select(BrowserPushSubscription).where(BrowserPushSubscription.user_id==user.id).limit(5)) if authorized_platform(db,s,user)]
            enqueue_push(db,n,subs)
