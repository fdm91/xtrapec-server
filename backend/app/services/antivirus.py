"""Bounded local ClamAV scans. Mail and engine paths are never sent to the daemon."""
import hashlib
import re
import socket
import struct
import threading
import time
from datetime import datetime, timedelta, timezone
from email import policy

from fastapi import HTTPException
from sqlalchemy import select
from app.config import get_settings
from app.models import MailScanResult, Message

MAX_BYTES = 32 * 1024 * 1024
MAX_SIGNATURE_AGE = timedelta(days=3)
HEALTH_AGE = timedelta(minutes=3)
RESULT_AGE = timedelta(days=1)
RETRY_AGE = timedelta(minutes=15)
HEALTH = 'health'
_slots = threading.BoundedSemaphore(2)
_cursor = None


def enabled():
    return bool(get_settings().antivirus_socket)


def _exchange(command, raw=None):
    if not _slots.acquire(timeout=0.1):
        raise TimeoutError('Scanner busy')
    try:
        until = time.monotonic() + 8
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            def bound():
                remaining = until - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('Scanner deadline')
                conn.settimeout(min(remaining, 2))
            bound()
            conn.connect(get_settings().antivirus_socket)
            conn.sendall(b'z' + command + b'\0')
            if raw is not None:
                for start in range(0, len(raw), 65536):
                    chunk = raw[start:start + 65536]
                    bound()
                    conn.sendall(struct.pack('!I', len(chunk)) + chunk)
                bound()
                conn.sendall(b'\0'*4)
            data = bytearray()
            while len(data) < 512:
                bound()
                chunk = conn.recv(512 - len(data))
                if not chunk:
                    break
                data.extend(chunk)
                if data.endswith(b'\0'):
                    return bytes(data[:-1]).decode('ascii', errors='strict')
            raise ValueError('Unframed scanner reply')
    finally:
        _slots.release()


def engine_version(now):
    result = _exchange(b'VERSION')
    match = re.fullmatch(r'ClamAV ([0-9.]{3,30})/([0-9]{1,14})/(.{20,32})', result)
    if not match:
        raise ValueError('Signature database unavailable')
    signed_at = datetime.strptime(match[3], '%a %b %d %H:%M:%S %Y').replace(tzinfo=timezone.utc)
    if not -timedelta(days=1) < now-signed_at <= MAX_SIGNATURE_AGE:
        raise ValueError('Signature database stale')
    return match[1] + '/' + match[2]


def scan(raw):
    if not raw:
        return 'unsupported'
    if len(raw) > MAX_BYTES:
        return 'limited'
    try:
        reply = _exchange(b'INSTREAM', raw)
    except (OSError, ValueError):
        return 'error'
    if reply == 'stream: OK':
        # Encrypted MIME bodies cannot be inspected by the recipient's scanner.
        if re.search(rb'^content-type:[ \t]*(?:multipart/encrypted|application/(?:x-)?pkcs7-mime)[ \t;\r\n]',
                     raw, re.MULTILINE | re.IGNORECASE):
            return 'encrypted'
        return 'clean'
    if reply.startswith('stream: Heuristics.Encrypted') and reply.endswith(' FOUND'):
        return 'encrypted'
    if 'size limit exceeded' in reply or reply.startswith('stream: Heuristics.Limits.Exceeded'):
        return 'limited'
    if reply.startswith('stream: Heuristics.Broken'):
        return 'unsupported'
    if re.fullmatch(r'stream: [\x21-\x7e]{1,200} FOUND', reply):
        return 'detected'
    return 'error'


def _utc(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def scanner_health(db, now=None):
    if not enabled():
        return 'disabled', ''
    now = now or datetime.now(timezone.utc)
    item = db.get(MailScanResult, HEALTH, populate_existing=True)
    if item and item.state == 'ready' and now - _utc(item.checked_at) <= HEALTH_AGE:
        return 'ready', item.engine
    return 'unavailable', ''


def verdict(db, msg):
    health, engine = scanner_health(db)
    if health != 'ready':
        return 'disabled' if health == 'disabled' else 'error'
    if not msg.eml_sha256:
        return 'unsupported'
    row = db.get(MailScanResult, msg.eml_sha256, populate_existing=True)
    if not row or row.engine != engine or datetime.now(timezone.utc)-_utc(row.checked_at) > RESULT_AGE:
        return 'pending'
    return row.state


def require_access(db, msg, raw=None):
    status = verdict(db, msg)
    if status == 'disabled':
        return
    if status != 'clean' or (raw is not None and hashlib.sha256(raw).hexdigest() != msg.eml_sha256):
        raise HTTPException(423, 'Contenuto bloccato dalla scansione antivirus')


def require_clean(raw):
    if not enabled():
        return
    try:
        now = datetime.now(timezone.utc)
        version = engine_version(now)
        state = scan(raw)
        unchanged = engine_version(datetime.now(timezone.utc)) == version
    except (OSError, ValueError):
        state, unchanged = 'error', False
    if state != 'clean' or not unchanged:
        raise HTTPException(503 if state == 'error' or not unchanged else 422,
                            'Invio o allegato bloccato dalla scansione antivirus')


def smtp_bytes(message):
    """Serialize once, then use precisely these bytes for storage and SMTP DATA."""
    return message.as_bytes(policy=policy.SMTP)


def _store(db, digest, state, engine, now):
    row = db.get(MailScanResult, digest) or MailScanResult(digest=digest)
    row.state, row.engine, row.checked_at = state, engine, now
    db.add(row)


def worker_step(db):
    """Coordinator only. Read a few immutable objects each cycle, independently of IMAP."""
    global _cursor
    if not enabled():
        return
    now = datetime.now(timezone.utc)
    try:
        engine = engine_version(now)
    except (OSError, ValueError):
        _store(db, HEALTH, 'error', '', now)
        db.commit()
        return
    _store(db, HEALTH, 'ready', engine, now)
    db.commit()

    from app.services.storage import resolve_eml
    query = select(Message.id, Message.eml_sha256, Message.raw_path).order_by(Message.id).limit(256)
    if _cursor is not None:
        query = query.where(Message.id > _cursor)
    window = db.execute(query).all()
    results = {r.digest:r for r in db.scalars(select(MailScanResult).where(
        MailScanResult.digest.in_({r.eml_sha256 for r in window if r.eml_sha256})))}
    candidates = []
    for message_id, digest, path in window:
        _cursor = message_id
        if not digest or not path:
            continue
        row = results.get(digest)
        age_limit = RETRY_AGE if row and row.state == 'error' else RESULT_AGE
        if not row or row.engine != engine or now - _utc(row.checked_at) > age_limit:
            candidates.append((digest,path))
            if len(candidates) == 4:
                break
    else:
        if len(window) < 256:
            _cursor = None
    db.rollback()
    seen = set()
    for digest, path in candidates:
        if digest in seen:
            continue
        seen.add(digest)
        try:
            file = resolve_eml(path)
            if file.stat().st_size > MAX_BYTES:
                state = 'limited'
            else:
                raw = file.read_bytes()
                state = scan(raw) if hashlib.sha256(raw).hexdigest() == digest else 'error'
            if engine_version(datetime.now(timezone.utc)) != engine:
                return
        except (OSError, ValueError, TypeError):
            state = 'error'
        _store(db, digest, state, engine, datetime.now(timezone.utc))
        db.commit()


def rescan(db, msg):
    """Recheck a specific verified original without introducing an allow override."""
    if not enabled() or not msg.raw_path or not msg.eml_sha256:
        raise HTTPException(422, 'Scansione non disponibile')
    from app.services.storage import resolve_eml
    try:
        version = engine_version(datetime.now(timezone.utc))
        source = resolve_eml(msg.raw_path)
        if source.stat().st_size > MAX_BYTES:
            state = 'limited'
        else:
            raw = source.read_bytes()
            state = scan(raw) if hashlib.sha256(raw).hexdigest() == msg.eml_sha256 else 'error'
        if engine_version(datetime.now(timezone.utc)) != version:
            raise ValueError('Signature database changed')
    except (OSError, ValueError):
        raise HTTPException(503, 'Scansione non disponibile') from None
    _store(db, msg.eml_sha256, state, version, datetime.now(timezone.utc))
    return state
