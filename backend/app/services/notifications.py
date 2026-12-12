"""Private notifications with RBAC evaluated at creation AND at listing time."""
from sqlalchemy import select
from app.models import Mailbox, MailboxGrant, Message, Notification, User


def candidate_users(db, box: Mailbox, *, assigned_id=None, message=None, kind=None):
    """Controlled: only managers and assignee; shared: read grantees; admins always."""
    if not box.active:return
    users = db.scalars(select(User).where(User.active.is_(True))).all()
    from app.dependencies import mailbox_permissions
    from app.services.assignments import is_assigned
    for user in users:
        read, _send, manage = mailbox_permissions(db, user, box)
        if kind in ('sync_error','quota') and read:
            yield user
        elif box.mode == 'shared' and read:
            yield user
        elif box.mode == 'controlled' and (manage or (read and (assigned_id == user.id or (message is not None and is_assigned(db, message, user))))):
            yield user


def in_app_allowed(db,user,box_id,kind):
    from app.models import MailboxEmailPreference,UserEmailPreference
    global_pref=db.get(UserEmailPreference,user.id)
    if global_pref and not global_pref.push_enabled:return False
    enabled=bool(user.notify_new_mail if kind in {'new_mail','assigned'} else user.notify_errors)
    row=db.get(MailboxEmailPreference,(user.id,box_id))
    key={'new_mail':'new_mail','assigned':'assigned','sync_error':'sync_errors','quota':'quota_alerts'}.get(kind)
    return bool(key and enabled and (row is None or (row.in_app_enabled and row.push_enabled and getattr(row,'notify_'+key))))


def create_notifications(db, box, kind, *, message: Message | None = None,
                         target_user_id: str | None = None):
    if kind not in {'new_mail', 'sync_error', 'assigned','quota'}:
        raise ValueError('Tipo notifica non valido')
    from app.routes.messages import may_view_message
    for user in candidate_users(db, box, assigned_id=target_user_id, message=message, kind=kind):
        if message is not None and not may_view_message(db,user,message):continue
        if target_user_id and kind == 'assigned' and user.id != target_user_id:
            continue
        in_app_enabled = in_app_allowed(db,user,box.id,kind)
        from app.services.system_mail import is_email_allowed
        from app.services.browser_push import eligible_subscriptions,enqueue_push
        push_subs=eligible_subscriptions(db,user,box,kind,message)
        from app.services.mobile_push import eligible_devices,enqueue_mobile_push
        mobile_devices=eligible_devices(db,user,box,kind,message) if in_app_enabled else []
        if not in_app_enabled and not push_subs and not is_email_allowed(db, user, box, kind, message=message):
            continue
        if kind == 'new_mail':
            title = f'Nuova PEC: {box.name}'
        elif kind == 'sync_error':
            title = f'Errore sincronizzazione: {box.name}'
        elif kind == 'quota':
            title = f'Quota PEC oltre soglia: {box.name}'
        else:
            title = f'PEC assegnata: {box.name}'
        exists = db.scalar(select(Notification.id).where(
            Notification.user_id == user.id,
            Notification.message_id == (message.id if message else None),
            Notification.kind == kind)) if message else None
        if not exists:
            notification = Notification(user_id=user.id, mailbox_id=box.id,
                                        message_id=message.id if message else None,
                                        kind=kind, title=title[:200], in_app_visible=in_app_enabled)
            db.add(notification)
            db.flush()
            from app.services.system_mail import enqueue_notification
            enqueue_notification(db, user, box, kind, notification)
            enqueue_push(db,notification,push_subs)
            enqueue_mobile_push(db,notification,mobile_devices)


def new_mail_copy(message, locale):
    """Render only an authorized notification's headers, never its body.

    Prefer the existing display semantics for the embedded PEC original.
    The persisted encrypted transport headers are the fallback when the
    original is unavailable. Neither representation is sent to the relay.
    """
    from email.utils import getaddresses
    from unicodedata import category
    from app.services.storage import resolve_eml
    from app.services.mime import parse_exact, _nested_original

    def clean(value, limit):
        return ' '.join(''.join(' ' if category(c) in ('Cc', 'Cf') else c
                               for c in str(value or '')).split())[:limit]

    sender, subject = message.sender, message.subject
    if message.raw_path:
        try:
            original = _nested_original(parse_exact(resolve_eml(message.raw_path).read_bytes()))
            if original is not None:
                sender = str(original.get('From', ''))
                subject = str(original.get('Subject', ''))
        except (OSError, ValueError, TypeError):
            # A notification is not an archive integrity attestation.
            pass
    addresses = [addr for _, addr in getaddresses([clean(sender, 998)])
                 if addr and '@' in addr and not any(c.isspace() for c in addr)]
    address = clean(addresses[0], 320) if len(addresses) == 1 else ''
    english = locale == 'en'
    address = address or ('unknown sender' if english else 'mittente sconosciuto')
    subject = clean(subject, 1000) or ('No subject' if english else 'Nessun oggetto')
    if english:
        return (f'Xtrapec - New PEC from {address}',
                f'Hello, you received a new PEC from {address} with the subject "{subject}"')
    return (f'Xtrapec - Nuova PEC da {address}',
            f'Ciao, hai ricevuto una nuova PEC da {address} avente per oggetto "{subject}"')
