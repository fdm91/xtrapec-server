"""Per-event HMAC authentication. No backdating, no false claim of append-only storage."""
import base64
import hashlib
import hmac
import json
from datetime import timezone
from app.config import get_settings


def _key():
    raw=base64.urlsafe_b64decode(get_settings().app_encryption_key.strip())
    if len(raw)!=32: raise RuntimeError('Invalid encryption key')
    return hmac.digest(raw,b'XtraPEC audit integrity v1', 'sha256')


def seal(event):
    at=event.at
    if at.tzinfo is None: at=at.replace(tzinfo=timezone.utc)
    data=[event.id,at.astimezone(timezone.utc).isoformat(),event.action,event.actor_user_id,
          event.actor_username,event.mailbox_id,event.message_id,event.ip,event.details]
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')
    return hmac.new(_key(),raw,hashlib.sha256).hexdigest()


def status(event):
    if not event.integrity_digest:return 'legacy_unsealed'
    try:return 'valid' if hmac.compare_digest(event.integrity_digest,seal(event)) else 'mismatch'
    except (ValueError,TypeError,RuntimeError):return 'unavailable'
