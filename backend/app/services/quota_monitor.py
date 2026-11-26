"""Bounded quota sampling; unreadable providers are marked unsupported, not zero."""
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.models import Mailbox, MailboxQuotaSnapshot, SystemMailSettings, User
from app.services.connections import imap_connect
from app.services.imap_quota import quota_from_connection
from app.services.system_mail import enqueue, is_email_allowed

log = logging.getLogger('xtrapec.quota')


def refresh_quota(db, box):
    conn = imap_connect(box)
    try:
        quota = quota_from_connection(conn, box.imap_folder)
    finally:
        try:
            conn.logout()
        except Exception:
            pass
    row = db.get(MailboxQuotaSnapshot, box.id)
    if row is None:
        row = MailboxQuotaSnapshot(mailbox_id=box.id)
        db.add(row)
    row.supported = quota is not None
    row.used_kib = quota['used_kib'] if quota else None
    row.limit_kib = quota['limit_kib'] if quota else None
    row.percent = quota['percent'] if quota else None
    row.checked_at = datetime.now(timezone.utc)
    row.refresh_requested_at = None
    row.refresh_status = 'ready' if quota else 'unsupported'
    row.error_type = None
    db.commit()
    return row


def snapshot_out(row, threshold):
    if not row:
        return {'supported': False, 'quota': None, 'warning': False, 'checked_at': None,
                'status': 'never', 'error_type': None, 'refresh_requested_at': None}
    quota = ({'used_kib': row.used_kib, 'limit_kib': row.limit_kib, 'percent': row.percent}
             if row.supported else None)
    return {'supported': row.supported, 'quota': quota,
            'warning': bool(quota and quota['percent'] >= threshold),
            'checked_at': row.checked_at, 'status': getattr(row, 'refresh_status', 'ready'),
            'error_type': getattr(row, 'error_type', None), 'refresh_requested_at': getattr(row, 'refresh_requested_at', None)}


def request_quota_checks(db, boxes):
    now = datetime.now(timezone.utc)
    scheduled = 0
    for box in boxes:
        row = db.get(MailboxQuotaSnapshot, box.id)
        if row is None:
            row = MailboxQuotaSnapshot(mailbox_id=box.id)
            db.add(row)
        if row.refresh_status not in ('pending', 'checking'):
            row.refresh_status = 'pending'
            row.refresh_requested_at = now
            row.error_type = None
            scheduled += 1
    db.commit()
    return scheduled


def monitor_quotas(db, *, now=None, limit=2):
    now = now or datetime.now(timezone.utc)
    config = db.get(SystemMailSettings, 1)
    # This monitor always samples active mailboxes, even without system email enabled.
    processed = 0
    boxes = db.scalars(select(Mailbox).where(Mailbox.active.is_(True)).order_by(Mailbox.name)).all()
    for box in boxes:
        row = db.get(MailboxQuotaSnapshot, box.id)
        checked = row.checked_at if row else None
        if checked and checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        stale = checked is None or now - checked >= timedelta(hours=6)
        if row and row.refresh_status == 'checking':
            requested = row.refresh_requested_at
            if requested and requested.tzinfo is None:
                requested = requested.replace(tzinfo=timezone.utc)
            # The previous worker may have died mid-check. Retry once in a later cycle.
            if not requested or now - requested < timedelta(minutes=5):
                continue
        if processed < limit and (stale or (row and row.refresh_status in ('pending', 'checking'))):
            if row is None:
                row = MailboxQuotaSnapshot(mailbox_id=box.id)
                db.add(row)
                db.flush()
            row.refresh_status = 'checking'
            if not row.refresh_requested_at:
                row.refresh_requested_at = now
            db.commit()
            try:
                row = refresh_quota(db, box)
            except Exception as exc:
                db.rollback()
                row = db.get(MailboxQuotaSnapshot, box.id)
                row.checked_at = datetime.now(timezone.utc)  # Backoff on provider failure.
                row.refresh_status = 'error'
                row.error_type = type(exc).__name__[:100]
                row.refresh_requested_at = None
                db.commit()
                log.warning('Quota check failed mailbox=%s error=%s', box.id, type(exc).__name__)
            processed += 1
        row = db.get(MailboxQuotaSnapshot, box.id)
        if not config or not row or not row.supported:
            continue
        if row.percent is not None and row.percent >= config.quota_threshold_percent:
            previous = row.alerted_at
            if previous and previous.tzinfo is None:
                previous = previous.replace(tzinfo=timezone.utc)
            if not previous or now - previous >= timedelta(hours=24):
                from app.services.notifications import candidate_users,in_app_allowed
                from app.services.browser_push import eligible_subscriptions,enqueue_push
                from app.models import Notification
                for user in candidate_users(db,box,kind='quota'):
                    if is_email_allowed(db,user,box,'quota'):
                        enqueue(db, key=f'quota:{box.id}:{now.date()}:{user.id}', address=user.email, kind='quota',user_id=user.id,mailbox_id=box.id,subject='XtraPEC: quota PEC oltre soglia',body=f'Casella {box.name}: quota {row.percent:.1f}% (soglia {config.quota_threshold_percent}%).\n')
                    enabled=in_app_allowed(db,user,box.id,'quota')
                    subs=eligible_subscriptions(db,user,box,'quota',None)
                    if enabled or subs:
                        n=Notification(user_id=user.id,mailbox_id=box.id,kind='quota',title=f'Quota PEC oltre soglia: {box.name}'[:200],in_app_visible=enabled)
                        db.add(n);db.flush();enqueue_push(db,n,subs)
                row.alerted_at = now
                db.commit()
        elif row.alerted_at:
            row.alerted_at = None
            db.commit()
    return processed
