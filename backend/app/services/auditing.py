from fastapi import Request
from sqlalchemy.orm import Session
from app.models import AuditEvent, User, uuidstr, now
from app.services.audit_integrity import seal


def audit(db: Session, action: str, user: User | None = None, *, request: Request | None = None,
          mailbox_id: str | None = None, message_id: str | None = None, details: dict | None = None):
    # Never put passwords, tokens, message bodies, or attachment contents into logs.
    from app.services.client_ip import resolve_client_ip
    preview = getattr(request.state, 'preview', None) if request else None
    if isinstance(preview, dict):
        user = request.state.preview_actor
        details = {**(details or {}), 'impersonated_user_id': preview['target_user_id'],
                   'impersonated_username': preview['target_username'], 'impersonation': True}
    item = AuditEvent(id=uuidstr(), at=now(), action=action, actor_user_id=user.id if user else None,
                      actor_username=user.username if user else None, mailbox_id=mailbox_id,
                      message_id=message_id,
                      ip=resolve_client_ip(request,db)['ip'] if request else None,
                      details={**(details or {}), **({'actor_email': user.email} if user else {})})
    item.integrity_digest=seal(item)
    from app.services.log_delivery import enqueue
    # Flush audit event before creating the FK-dependent outbox row.
    db.add(item)
    db.flush()
    enqueue(db,item)
    return item


def audit_many(db: Session, action: str, user: User | None = None, *,
               request: Request | None = None, mailbox_id: str | None = None, entries):
    """Record one sealed event per entry, atomically with the caller's changes."""
    from app.services.client_ip import resolve_client_ip
    from app.services.log_delivery import enqueue_many
    preview = getattr(request.state, 'preview', None) if request else None
    extra = {}
    if isinstance(preview, dict):
        user = request.state.preview_actor
        extra = {'impersonated_user_id': preview['target_user_id'],
                 'impersonated_username': preview['target_username'], 'impersonation': True}
    ip = resolve_client_ip(request, db)['ip'] if request else None
    items = []
    for message_id, details in entries:
        item = AuditEvent(id=uuidstr(), at=now(), action=action,
                          actor_user_id=user.id if user else None,
                          actor_username=user.username if user else None,
                          mailbox_id=mailbox_id, message_id=message_id, ip=ip,
                          details={**(details or {}), **extra,
                                   **({'actor_email': user.email} if user else {})})
        item.integrity_digest = seal(item)
        items.append(item)
    if items:
        db.add_all(items)
        db.flush()
        enqueue_many(db, items)
    return items
