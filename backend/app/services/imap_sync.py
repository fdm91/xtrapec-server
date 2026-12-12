"""Read-only IMAP ingestion with crash-safe historical import boundaries."""
import hashlib
import logging
import re
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import Mailbox, Message
from app.services.auditing import audit
from app.services.connections import imap_connect
from app.services.initial_import import is_initial_message, should_auto_manage
from app.services.mime import parse_email
from app.services.storage import store_eml
from app.services.rules import apply_inbound_rules
from app.services.receipts import correlate_inbound_receipt
from app.services.notifications import create_notifications

log = logging.getLogger('xtrapec.imap')
BATCH_SIZE = 100


def _imap_response_integer(connection, key: str) -> int:
    _status, values = connection.response(key)
    if not values or not values[0]:
        raise RuntimeError(f'IMAP {key} unavailable; no reliable initial boundary')
    raw = values[0]
    if isinstance(raw, bytes):
        raw = raw.decode('ascii', errors='strict')
    raw = str(raw).strip()
    if not raw.isdecimal():
        raise RuntimeError(f'Invalid IMAP {key} response')
    return int(raw)


def _search_response(connection, criterion: str) -> list[int]:
    status, data = connection.uid('search', None, 'UID', criterion)
    if status != 'OK':
        raise RuntimeError('IMAP UID SEARCH failed')
    # An explicit empty SEARCH response is b''; a missing untagged response
    # (None) is not evidence that a message disappeared.
    if not data or len(data) != 1 or not isinstance(data[0], bytes):
        raise RuntimeError('Missing IMAP UID SEARCH response')
    tokens = data[0].split()
    if any(not re.fullmatch(rb'[0-9]+', token) for token in tokens):
        raise RuntimeError('Invalid IMAP UID SEARCH response')
    uids = [int(token) for token in tokens]
    if any(uid < 1 or uid > 4294967295 for uid in uids):
        raise RuntimeError('Invalid IMAP UID SEARCH response')
    return uids


def _search_uids(connection, lower: int, upper: int | None) -> list[int]:
    if upper is not None and lower > upper:
        return []
    criterion = f'{lower}:{upper if upper is not None else "*"}'
    # IMAP may interpret a lower:* range backwards; enforce both bounds.
    return sorted(set(uid for uid in _search_response(connection, criterion)
                      if uid >= lower and (upper is None or uid <= upper)))


def _confirm_uid_absent(connection, uid: int):
    # A successful FETCH without requested data is ambiguous. Advance only
    # after a second, exact UID SEARCH confirms that the message was expunged.
    if _search_response(connection, f'{uid}:{uid}'):
        raise RuntimeError(f'Incomplete IMAP FETCH for UID {uid}; cursor retained')


def _fetch_metadata(connection, uid: int):
    """Check size and authoritative received date before fetching full EML."""
    status, parts = connection.uid('fetch', str(uid), '(RFC822.SIZE INTERNALDATE)')
    if status != 'OK':
        raise RuntimeError(f'IMAP metadata FETCH failed for UID {uid}')
    data = b' '.join(part[0] if isinstance(part, tuple) else part
                     for part in (parts or []) if isinstance(part, (bytes, tuple)))
    if not data.strip():
        _confirm_uid_absent(connection, uid)
        return None  # Confirmed expunged between SEARCH and FETCH.
    size = re.search(rb'\bRFC822\.SIZE\s+(\d+)', data, re.IGNORECASE)
    internal = re.search(rb'\bINTERNALDATE\s+"([^"\r\n]+)"', data, re.IGNORECASE)
    if not size or not internal:
        raise RuntimeError(f'Incomplete IMAP metadata for UID {uid}')
    try:
        received = datetime.strptime(internal.group(1).decode('ascii'), '%d-%b-%Y %H:%M:%S %z')
    except (UnicodeDecodeError, ValueError) as exc:
        raise RuntimeError(f'Invalid IMAP INTERNALDATE for UID {uid}') from exc
    return int(size.group(1)), received


def _fetch_eml(connection, uid: int, expected_size: int | None = None):
    status, parts = connection.uid('fetch', str(uid), '(BODY.PEEK[])')
    if status != 'OK':
        raise RuntimeError(f'IMAP BODY.PEEK FETCH failed for UID {uid}')
    bodies = [part[1] for part in (parts or [])
              if isinstance(part, tuple) and len(part) == 2 and isinstance(part[1], bytes)]
    if not bodies:
        _confirm_uid_absent(connection, uid)
        return None  # Confirmed expunged since metadata FETCH.
    if len(bodies) != 1 or not bodies[0] or (
        expected_size is not None and len(bodies[0]) != expected_size
    ):
        raise RuntimeError(f'Invalid IMAP EML size or literal for UID {uid}; cursor retained')
    return bodies[0]


def check_restored_ingestion(db, connection, box, source_key, folder, validity, uid, raw, received_at):
    """Read-only guard; a restored UID is not a new message or notification."""
    from app.models import PROVIDER_TABLES
    from app.services.provider_journal import Journal, fingerprint, ingestion_candidate, proof_from_entry
    from app.services.provider_imap import ProviderBlocked, select_verified, verify_remote, verified_local
    from app.services.storage import resolve_eml
    from hmac import compare_digest
    maximum = get_settings().max_message_bytes
    row = ingestion_candidate(Journal(db, PROVIDER_TABLES), mailbox_id=box.id,
        source_key=source_key, folder=folder, identity=fingerprint(box),
        validity=int(validity), uid=uid, size=len(raw), digest=hashlib.sha256(raw).hexdigest())
    if row is None:
        return False
    # Journal metadata alone is insufficient to suppress a real PEC.
    msg = db.get(Message, row['message_id'])
    if (msg is None or msg.mailbox_id != box.id or msg.size_bytes != row['size']
            or msg.eml_sha256 != row['digest']):
        raise ProviderBlocked('RestoredLocalCopyInvalid')
    local = verified_local(resolve_eml(msg.raw_path).read_bytes(), row['size'], row['digest'], maximum)
    if not compare_digest(local, raw):
        raise ProviderBlocked('RestoredSourceChanged')
    select_verified(connection, folder, int(validity), readonly=True)
    proof = verify_remote(connection, int(validity), uid, local, row['digest'], maximum)
    if proof.received_at != proof_from_entry(row).received_at or proof.received_at != received_at:
        raise ProviderBlocked('RestoredSourceChanged')
    audit(db, 'message.provider_restored_uid_seen', mailbox_id=box.id, message_id=msg.id,
          details={'entry_id': row['id'], 'source_key': source_key, 'uid': uid, 'uidvalidity': validity})
    return True


def _ingest_batch(db: Session, connection, box: Mailbox, validity: str, uids: list[int]) -> int:
    count = 0
    for uid in uids:
        # Prevent any duplicated records or policy reapplication after retries.
        existing = db.scalar(select(Message.id).where(
            Message.mailbox_id == box.id, Message.uidvalidity == validity, Message.imap_uid == uid))
        if existing:
            box.next_uid = uid + 1
            db.commit()
            continue
        meta = _fetch_metadata(connection, uid)
        if meta is None:
            box.next_uid = uid + 1
            db.commit()
            continue
        size, received_at = meta
        if size > get_settings().max_message_bytes:
            # Fail closed: never silently discard a historical PEC or advance
            # the UID cursor beyond it. Admin must raise MAX_MESSAGE_BYTES.
            raise RuntimeError(f'Message UID {uid} exceeds configured MAX_MESSAGE_BYTES')
        raw = _fetch_eml(connection, uid, expected_size=size)
        if raw is None:
            box.next_uid = uid + 1
            db.commit()
            continue
        if len(raw) > get_settings().max_message_bytes:
            raise RuntimeError(f'Message UID {uid} exceeds configured MAX_MESSAGE_BYTES')
        if check_restored_ingestion(db, connection, box, 'primary', box.imap_folder, validity, uid, raw, received_at):
            box.next_uid = uid + 1
            db.commit()
            continue
        initial = is_initial_message(box, validity, uid)
        managed = should_auto_manage(box, validity, uid, received_at)
        parsed = parse_email(raw)
        # IMAP INTERNALDATE represents the provider's receipt, unlike a MIME
        # Date header, which can be misdated by the sender.
        parsed['received_at'] = received_at
        location = store_eml(box.id, validity, uid, raw)
        msg = Message(mailbox_id=box.id, direction='inbound', uidvalidity=validity,
                      imap_uid=uid, raw_path=location, size_bytes=len(raw),
                      workflow_state='managed' if managed else 'unmanaged',
                      eml_sha256=hashlib.sha256(raw).hexdigest(), **parsed)
        db.add(msg)
        db.flush()
        rule_applied=False
        is_receipt = correlate_inbound_receipt(db, msg, raw)
        if not initial and not is_receipt:
            rule_applied=apply_inbound_rules(db, msg)
        if not initial and not is_receipt:
            from app.services.reputation import apply_reputation
            if not rule_applied:apply_reputation(db,msg,raw)
            create_notifications(db, box, 'new_mail', message=msg, target_user_id=msg.assigned_to_user_id)
        details = {'uid': uid, 'uidvalidity': validity, 'historical': initial,
                   'initial_policy': box.initial_sync_policy if initial else None,
                   'classified_state': msg.workflow_state,
                   'server_received_at': received_at.isoformat()}
        audit(db, 'message.ingested', mailbox_id=box.id, message_id=msg.id, details=details)
        if managed:
            audit(db, 'message.initial_auto_managed', mailbox_id=box.id, message_id=msg.id,
                  details={'uid': uid, 'policy': box.initial_sync_policy,
                           'cutoff_date': (box.initial_sync_cutoff_date.isoformat()
                                           if box.initial_sync_cutoff_date else None)})
        if initial:
            box.initial_sync_imported_count += 1
            if managed:
                box.initial_sync_managed_count += 1
        box.next_uid = uid + 1
        # Message, metadata, counter, audit and cursor are committed together.
        db.commit()
        count += 1
    return count


class PrimaryMailboxUnavailable(RuntimeError):
    pass


def sync_primary_mailbox(db: Session, box: Mailbox):
    """Import without changing server flags; only one worker may process a box."""
    try:connection=imap_connect(box)
    except Exception as exc:raise PrimaryMailboxUnavailable(type(exc).__name__) from None
    processed = 0
    try:
        try:status,_=connection.select(box.imap_folder,readonly=True)
        except Exception as exc:raise PrimaryMailboxUnavailable(type(exc).__name__) from None
        if status!='OK':raise PrimaryMailboxUnavailable('SELECT')
        # A successful authenticated read-only SELECT proves the account recovered,
        # even if later parsing/storage or an extra folder fails.
        box.last_access_check_at=datetime.now(timezone.utc)
        box.consecutive_access_failures=0
        db.commit()
        validity = str(_imap_response_integer(connection, 'UIDVALIDITY'))
        if box.initial_sync_completed_at is None:
            if box.initial_snapshot_uidvalidity is None:
                # Persist this boundary BEFORE any UID FETCH so reboots cannot
                # redefine historical messages by including new arrivals.
                next_server_uid = _imap_response_integer(connection, 'UIDNEXT')
                if next_server_uid < 1:
                    raise RuntimeError('Invalid IMAP UIDNEXT')
                box.initial_snapshot_uidvalidity = validity
                box.initial_snapshot_max_uid = next_server_uid - 1
                box.uidvalidity = validity
                box.next_uid = 1
                audit(db, 'mailbox.initial_sync_snapshot', mailbox_id=box.id,
                      details={'uidvalidity': validity, 'max_uid': next_server_uid - 1,
                               'policy': box.initial_sync_policy,
                               'cutoff_date': (box.initial_sync_cutoff_date.isoformat()
                                               if box.initial_sync_cutoff_date else None)})
                db.commit()
            elif box.initial_snapshot_uidvalidity != validity:
                # Never silently apply a previous UID boundary to a new UID
                # generation. Requires explicit operator intervention.
                raise RuntimeError('UIDVALIDITY changed during initial import; manual recovery required')
        if validity != box.uidvalidity:
            # An IMAP UIDVALIDITY reset AFTER a completed initial import must
            # never restart the historical auto-management policy.
            box.uidvalidity, box.next_uid = validity, 1
            audit(db, 'mailbox.uidvalidity_changed', mailbox_id=box.id,
                  details={'uidvalidity': validity, 'initial_policy_not_reapplied': True})
            db.commit()

        if box.initial_sync_completed_at is None:
            pending = _search_uids(connection, box.next_uid, box.initial_snapshot_max_uid)
            processed += _ingest_batch(db, connection, box, validity, pending[:BATCH_SIZE])
            if len(pending) <= BATCH_SIZE:
                box.initial_sync_completed_at = datetime.now(timezone.utc)
                audit(db, 'mailbox.initial_sync_completed', mailbox_id=box.id,
                      details={'imported': box.initial_sync_imported_count,
                               'auto_managed': box.initial_sync_managed_count,
                               'snapshot_max_uid': box.initial_snapshot_max_uid,
                               'policy': box.initial_sync_policy})
                from app.services.admin_alerts import emit
                emit(db,'initial_sync_report',box.id,'Prima sincronizzazione completata','Initial synchronization completed',f'Casella: {box.name} ({box.email_address})\nCartella primaria: {box.imap_folder}\nImportati: {box.initial_sync_imported_count}\nGestiti automaticamente: {box.initial_sync_managed_count}',f'Mailbox: {box.name} ({box.email_address})\nPrimary folder: {box.imap_folder}\nImported: {box.initial_sync_imported_count}\nAutomatically handled: {box.initial_sync_managed_count}')
                db.commit()
            else:
                box.last_sync_at = None  # Continue backlog on next worker pass.
                box.last_error = None
                db.commit()
                return processed

        # All newly arrived messages are unmanaged, even if a first sync is
        # completed within this same polling iteration.
        pending = _search_uids(connection, box.next_uid, None)
        processed += _ingest_batch(db, connection, box, validity, pending[:BATCH_SIZE])
        box.last_sync_at = (datetime.now(timezone.utc) if len(pending) <= BATCH_SIZE else None)
        box.last_error = None
        db.commit()
        return processed
    finally:
        try:
            connection.logout()
        except Exception:
            pass


def sync_mailbox(db: Session, box: Mailbox):
    """Keep legacy primary cursor untouched; process opt-in folders separately."""
    from app.services.imap_extra import sync_additional_folders, sync_external_archive
    db.refresh(box)
    if not box.active:return 0
    primary = sync_primary_mailbox(db, box)
    db.refresh(box)
    if not box.active:return primary
    additional, all_complete, failed = sync_additional_folders(db, box)
    if failed:
        box.last_error = 'IMAPFolderError'  # Provider response stays outside persistent logs.
        box.last_sync_at = datetime.now(timezone.utc)  # Rate-limit failed folders.
        db.commit()
    elif not all_complete:
        box.last_sync_at = None  # Resume pending historical import batches.
        db.commit()
    elif box.last_error == 'IMAPFolderError':
        box.last_error = None
        db.commit()
    db.refresh(box)
    archive_count = sync_external_archive(db, box) if box.active else 0
    return primary + additional + archive_count
