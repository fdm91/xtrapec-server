"""Session-bound Android push outbox; local mail/ACL authority remains XtraPEC."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select, update
from app.models import MobilePushDevice, MobilePushJob, Notification, User, Session, Mailbox, Message
from app.security import decrypt_secret
from app.services.browser_push import authorized
from app.services import mobile_push_relay as relay

KINDS = ('new_mail','assigned','sync_error','quota')
MAX_DEVICES = 5
QUEUE_TTL = timedelta(minutes=5)


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def session_allowed(db, user, session, now):
    from app.services.session_security import workspace_session_allowed
    return workspace_session_allowed(db,user,session,now,'/api/v1/mobile/devices/current')

def device_allowed(db, device, user, box, kind, message, now):
    if (not device or not user or device.user_id != user.id or utc(device.expires_at) <= now
            or device.gateway_id != relay.identity() or kind not in KINDS):
        return False
    if not session_allowed(db,user,db.get(Session,device.session_id),now):
        return False
    # Reuse the same per-event preferences and authoritative mailbox/message ACLs as Web Push.
    # Do NOT consult IntegrationSettings.push_enabled or VAPID: those belong to Web Push only.
    return authorized(db,device,user,box,message,kind)


@relay.configured
def eligible_devices(db,user,box,kind,message):
    if not relay.enabled():
        return []
    now = datetime.now(timezone.utc)
    devices = db.scalars(select(MobilePushDevice).where(
        MobilePushDevice.user_id == user.id, MobilePushDevice.expires_at > now
    ).order_by(MobilePushDevice.created_at).limit(MAX_DEVICES)).all()
    return [d for d in devices if device_allowed(db,d,user,box,kind,message,now)]


@relay.configured
def enqueue_mobile_push(db, notification, devices):
    if not relay.enabled():
        return
    for device in devices:
        db.add(MobilePushJob(device_id=device.id,notification_id=notification.id))


@relay.configured
def process_mobile_push(db, limit=1):
    """Only the existing coordinator/combined worker invokes this.
    PostgreSQL SKIP LOCKED claims are committed before I/O. No blind resend.
    No plaintext PEC fields, identifiers, origins or account names leave the instance.
    """
    now = datetime.now(timezone.utc)
    db.execute(delete(MobilePushDevice).where(MobilePushDevice.expires_at <= now).execution_options(synchronize_session=False))
    db.execute(delete(MobilePushJob).where(MobilePushJob.created_at < now-timedelta(days=1)).execution_options(synchronize_session=False))
    db.execute(update(MobilePushJob).where(
        MobilePushJob.status=='pending', MobilePushJob.created_at < now-QUEUE_TTL
    ).values(status='expired').execution_options(synchronize_session=False))
    # A previous candidate may have left queued Android jobs. Do not send or replay
    # them when push is unavailable; retain normal expiry/cleanup and other channels.
    if not relay.enabled():
        db.execute(update(MobilePushJob).where(MobilePushJob.status=='pending')
            .values(status='suppressed').execution_options(synchronize_session=False))
        db.commit()
        db.expire_all()
        return 0
    # Let the database compare timestamps; SQLite ORM objects may be offset-naive.
    # Expire the identity map after bulk DML rather than evaluating date predicates in Python.
    gateway_id = relay.identity()
    db.execute(delete(MobilePushDevice).where(MobilePushDevice.gateway_id.is_(None) | (MobilePushDevice.gateway_id != gateway_id)).execution_options(synchronize_session=False))
    db.commit()
    db.expire_all()
    accepted = 0
    for _ in range(max(0,min(int(limit),3))):
        job = db.scalar(select(MobilePushJob).where(MobilePushJob.status=='pending')
            .order_by(MobilePushJob.created_at,MobilePushJob.id).limit(1)
            .with_for_update(skip_locked=True))
        if job is None:
            db.rollback()
            break
        jid = job.id
        job.status = 'attempting'
        db.commit()
        # Do not keep a claim lock through network I/O; re-read everything after claiming.
        db.expire_all()
        job = db.get(MobilePushJob,jid)
        if not job:
            db.rollback()
            continue
        d = db.get(MobilePushDevice,job.device_id)
        n = db.get(Notification,job.notification_id)
        u = db.get(User,d.user_id) if d else None
        box = db.get(Mailbox,n.mailbox_id) if n and n.mailbox_id else None
        msg = db.get(Message,n.message_id) if n and n.message_id else None
        current = datetime.now(timezone.utc)
        if (not d or not n or n.user_id != d.user_id or not n.in_app_visible or n.read_at
                or utc(job.created_at) < current-QUEUE_TTL
                or not device_allowed(db,d,u,box,n.kind,msg,current)):
            job.status = 'suppressed'; db.commit(); continue
        if relay.live_identity(db) != gateway_id:
            job.status = 'suppressed'
            db.commit()
            break
        did = d.id
        try:
            grant = decrypt_secret(d.grant_encrypted)
            binding = d.binding
        except Exception:
            job.status = 'rejected'; db.commit(); continue
        # Release the read transaction; a revoke racing network I/O cannot recall a
        # generic wakeup already in flight. The client must still match its binding.
        db.rollback()
        result = relay.deliver(grant,binding)
        del grant
        db.expire_all()
        job = db.get(MobilePushJob,jid)
        if job and job.status == 'attempting':
            job.status = result.value
            if result == relay.Outcome.REVOKED:
                device = db.get(MobilePushDevice,did)
                if device: db.delete(device)
            if result == relay.Outcome.ACCEPTED: accepted += 1
        db.commit()
    return accepted
