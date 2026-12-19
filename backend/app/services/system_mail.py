"""Independent platform SMTP and durable notification outbox.

An outbox item is marked `attempting` and committed BEFORE network activity.
Uncertain SMTP results are not retried automatically (duplicate suppression).
No credentials, PEC bodies or stack traces are placed in outbox/audit records.
"""
import logging
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from contextlib import contextmanager
from sqlalchemy import select, text, update
from app.models import EmailOutbox, Mailbox, Message, MailboxEmailPreference, UserEmailPreference, SystemMailSettings, User
from app.security import decrypt_secret

log = logging.getLogger('xtrapec.system_mail')
MAIL_POLICY_LOCK = 0x585452414D41494C


def policy_lock(db, *, exclusive=False):
    if db.get_bind().dialect.name == 'postgresql':
        fn = 'pg_advisory_xact_lock' if exclusive else 'pg_advisory_xact_lock_shared'
        db.execute(text(f'SELECT {fn}(:key)'), {'key': MAIL_POLICY_LOCK})


def current_config(db):
    return db.scalar(select(SystemMailSettings).where(SystemMailSettings.id == 1)
                     .execution_options(populate_existing=True))


def suppress_pending(db):
    # Keep the event identity and delivery history; clear obsolete payloads.
    db.execute(update(EmailOutbox).where(EmailOutbox.kind!='retention_paused', EmailOutbox.status.in_(('pending', 'retry')))
               .values(status='suppressed', body='').execution_options(synchronize_session='fetch'))


@contextmanager
def delivery_guard(db):
    # The physical connection owns the lock across the durable SMTP claim/commit.
    # A configuration edit waits only for the current bounded send, never a queue.
    bind = db.get_bind()
    if bind.dialect.name != 'postgresql':
        yield True
        return
    with (bind.engine if hasattr(bind, 'engine') else bind).connect() as conn:
        acquired = bool(conn.scalar(text('SELECT pg_try_advisory_lock_shared(:key)'), {'key': MAIL_POLICY_LOCK}))
        conn.commit()
        try:
            yield acquired
        finally:
            if acquired and not conn.invalidated:
                conn.execute(text('SELECT pg_advisory_unlock_shared(:key)'), {'key': MAIL_POLICY_LOCK})
                conn.commit()



def config_safe(config):
    if not config:
        return {'configured': False, 'enabled': False}
    return {'configured': True, **{k: getattr(config, k) for k in (
        'enabled', 'provider', 'graph_tenant', 'graph_client', 'host', 'port', 'security', 'username', 'from_address',
        'send_new_mail', 'send_sync_errors', 'send_quota_alerts', 'quota_threshold_percent')},
        'password_configured': bool(config.password_encrypted), 'graph_secret_configured':bool(config.graph_secret_encrypted)}


def connect(config):
    context = ssl.create_default_context()
    if config.security == 'ssl':
        conn = smtplib.SMTP_SSL(config.host, config.port, context=context, timeout=20)
    elif config.security == 'starttls':
        conn = smtplib.SMTP(config.host, config.port, timeout=20)
        try:
            conn.ehlo()
            conn.starttls(context=context)
            conn.ehlo()
        except Exception:
            conn.close();raise
    else:
        raise ValueError('SMTP amministrativo richiede TLS')
    try:
        if config.username:
            conn.login(config.username, decrypt_secret(config.password_encrypted))
        return conn
    except Exception:
        conn.close()
        raise


def send_email(config, recipient, subject, body):
    if config.provider=='graph':
        from app.services.graph_mail import send_graph
        return send_graph(config,recipient,subject,body)
    if config.provider not in ('smtp','exchange','exo_oauth'): raise ValueError('Unknown notification transport')
    message = EmailMessage()
    message['From'] = config.from_address
    message['To'] = recipient
    message['Subject'] = subject
    message.set_content(body)
    if config.provider=='exo_oauth':
        from app.services.graph_mail import access_token
        token=access_token(config,'https://outlook.office365.com/.default')
        conn=smtplib.SMTP('smtp.office365.com',587,timeout=20)
        try:
            conn.ehlo();conn.starttls(context=ssl.create_default_context());conn.ehlo()
            # smtplib base64-encodes this SASL payload. Never enable debug logging.
            conn.auth('XOAUTH2',lambda challenge=None: f'user={config.from_address}\x01auth=Bearer {token}\x01\x01' if challenge is None else '',initial_response_ok=True)
        except Exception:
            conn.close();raise
    else:conn = connect(config)
    try:
        refused = conn.send_message(message, from_addr=config.from_address, to_addrs=[recipient])
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)
    finally:
        try:
            conn.quit()
        except (OSError, smtplib.SMTPException):
            conn.close()


def user_email_choices(db, user):
    row = db.get(UserEmailPreference, user.id)
    if row is not None:
        return {k: bool(getattr(row, k)) for k in ('new_mail', 'assigned', 'sync_errors', 'quota_alerts')}
    # Preserve legacy opt-out until user saves explicit, independent email choices.
    return {'new_mail': bool(user.notify_new_mail), 'assigned': bool(user.notify_new_mail),
            'sync_errors': bool(user.notify_errors), 'quota_alerts': bool(user.notify_errors)}


def is_email_allowed(db, user, box, kind, *, message=None):
    from app.dependencies import mailbox_permissions
    from app.services.assignments import is_assigned
    if not user or not user.active or not user.email or not box or not box.active:
        return False
    read, _send, _manage = mailbox_permissions(db, user, box)
    if not read:
        return False
    config = db.get(SystemMailSettings, 1)
    if not config or not config.enabled:
        return False
    if kind in ('new_mail', 'assigned'):
        if not config.send_new_mail or not message:
            return False
        if message.mailbox_id!=box.id:return False
        from app.routes.messages import may_view_message
        if not may_view_message(db,user,message):return False
        if box.mode == 'controlled' and not is_assigned(db, message, user):
            return False
    elif kind == 'sync_error':
        if not _manage or not config.send_sync_errors:
            return False
    elif kind == 'quota':
        if not _manage or not config.send_quota_alerts:
            return False
    else:
        return False
    prefs = user_email_choices(db, user)
    pref_key = {'new_mail':'new_mail','assigned':'assigned','sync_error':'sync_errors','quota':'quota_alerts'}[kind]
    if not prefs.get(pref_key, False):
        return False
    per_box = db.get(MailboxEmailPreference, (user.id, box.id))
    if per_box and not getattr(per_box, pref_key):
        return False
    return True


def enqueue(db, *, key, address, subject, body, kind, user_id=None, mailbox_id=None, message_id=None):
    policy_lock(db)
    config = current_config(db)
    if not config or not config.enabled:
        return False
    # DB uniqueness provides a second barrier to duplicate emails.
    if db.scalar(select(EmailOutbox.id).where(EmailOutbox.dedupe_key == key)):
        return False
    db.add(EmailOutbox(dedupe_key=key, to_address=address, subject=subject[:200],
                       body=body[:4000], kind=kind, user_id=user_id,
                       mailbox_id=mailbox_id, message_id=message_id))
    return True


def enqueue_notification(db, user: User, box, kind, notification):
    msg = db.get(Message, notification.message_id) if notification.message_id else None
    if not is_email_allowed(db, user, box, kind, message=msg):
        return
    enqueue(db, key=f'notification:{notification.id}', address=user.email,
            subject=notification.title,
            body='Accedi a XtraPEC per consultare la notifica.\n', kind=kind,
            user_id=user.id, mailbox_id=box.id,
            message_id=notification.message_id)


def process_outbox(db, *, limit=20):
    sent = 0
    for _ in range(max(0, min(limit, 100))):
        with delivery_guard(db) as acquired:
            if not acquired:
                break
            processed, delivered = _process_one(db)
        sent += delivered
        if not processed:
            break
    return sent


def _process_one(db):
    # Remove expired or revoked recovery payloads even when delivery is disabled.
    from sqlalchemy import update
    from app.models import LoginChallenge
    valid_keys=select(LoginChallenge.id).where(LoginChallenge.purpose.in_(("password_recovery","mfa_recovery","email_login")),LoginChallenge.expires_at>datetime.now(timezone.utc),LoginChallenge.attempts<5)
    db.execute(update(EmailOutbox).where(EmailOutbox.kind.in_(("password_recovery","mfa_recovery","email_login")),EmailOutbox.status=="pending",~EmailOutbox.dedupe_key.in_(select("recovery:"+LoginChallenge.id).where(LoginChallenge.id.in_(valid_keys)))).values(status="suppressed",body="").execution_options(synchronize_session="fetch"))
    db.commit()
    config = current_config(db)
    if not config or not config.enabled:
        suppress_pending(db)
        db.commit()
        return False, 0
    pending = db.scalars(select(EmailOutbox).where(EmailOutbox.status == 'pending')
                         .order_by(EmailOutbox.created_at, EmailOutbox.id).limit(1)
                         .with_for_update(skip_locked=True).execution_options(populate_existing=True)).all()
    sent = 0
    for item in pending:
        user = db.get(User, item.user_id) if item.user_id else None
        box = db.get(Mailbox, item.mailbox_id) if item.mailbox_id else None
        msg = db.get(Message, item.message_id) if item.message_id else None
        # Legacy unscoped items (from older versions) cannot be re-authorized safely.
        from app.services.host_storage import DISK_KINDS
        recovery=item.kind in ('password_recovery','mfa_recovery','email_login')
        if recovery:
            from app.models import LoginChallenge
            from app.routes.auth import utc
            from app.routes.recovery import available,mfa_eligible,password_eligible,email_login_eligible
            row=db.get(LoginChallenge,item.dedupe_key.removeprefix('recovery:'))
            allowed=bool(user and row and row.user_id==user.id and row.purpose==item.kind and utc(row.expires_at)>datetime.now(timezone.utc) and row.attempts<5 and user.email==item.to_address and available(db,user) and (password_eligible(db,user) if item.kind=='password_recovery' else email_login_eligible(db,user) if item.kind=='email_login' else mfa_eligible(db,user)))
            if allowed and item.kind=='email_login':
                import json
                parent=db.get(LoginChallenge,json.loads(row.challenge or '{}').get('login_id'))
                allowed=bool(parent and parent.user_id==user.id and parent.purpose=='login' and utc(parent.expires_at)>datetime.now(timezone.utc) and parent.attempts<5)
        elif item.kind in DISK_KINDS:
            allowed = bool(user and user.active and not user.admin_disabled and user.role=='admin'
                           and user.email == item.to_address and item.mailbox_id is None and item.message_id is None
                           and config.send_sync_errors and user_email_choices(db,user)['sync_errors'])
        elif item.kind in ('retention_paused','security_login','backup_failure','audit_integrity_alert','initial_sync_report'):
            allowed = bool(user and user.active and not user.admin_disabled and user.email == item.to_address
                           and item.mailbox_id is None and item.message_id is None
                           and (item.kind=='security_login' or user.role=='admin'))
        else:
            allowed = is_email_allowed(db, user, box, item.kind, message=msg) and user.email == item.to_address
        if not allowed:
            item.status = 'suppressed'
            if recovery:item.body=''
            db.commit()
            continue
        subject, body = item.subject, item.body
        if item.kind == 'new_mail':
            # Render after the current ACL, recipient and channel preference checks.
            # Do not persist the expanded notification or send it to the push relay.
            from app.services.notifications import new_mail_copy
            subject, body = new_mail_copy(msg, user.locale)
        if recovery:
            # Keep only ciphertext before claiming; clear the persistent code before SMTP.
            item.body=''
        item.status = 'attempting'
        item.attempted_at = datetime.now(timezone.utc)
        db.commit()  # Unknown SMTP outcome MUST NOT cause an automatic retry.
        try:
            send_email(config, item.to_address, subject, decrypt_secret(body) if recovery else body)
            item.status = 'sent'
            sent += 1
        except Exception as exc:
            item.status = 'unknown'
            item.error_type = type(exc).__name__[:100]
            log.warning('System email not confirmed: id=%s error=%s', item.id, type(exc).__name__)
        db.commit()
    if not pending:
        db.commit()
    return bool(pending), sent
