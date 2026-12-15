"""Opt-in Sent/archive ingestion, independent UID cursors and read-only operations.

No legacy INBOX UID state is modified here. Folder rename/UIDVALIDITY drift is
fail-closed; an admin must review the namespace before re-enabling it.
"""
import hashlib
import logging
from datetime import datetime, timezone
from sqlalchemy import select
from app.config import get_settings
from app.models import (MailboxFolder, MailboxArchive, MailboxArchiveFolder, Message,
                        MessageImapLocation, MessageArchiveLocation, MessageLabel)
from app.services.auditing import audit
from app.services.connections import imap_connect, imap_connect_archive
from app.services.imap_sync import BATCH_SIZE, _fetch_eml, _fetch_metadata, _imap_response_integer, _search_uids, check_restored_ingestion
from app.services.initial_import import is_initial_message, should_auto_manage
from app.services.mime import parse_email
from app.services.receipts import correlate_inbound_receipt, reconcile_for_outbound
from app.services.rules import apply_inbound_rules
from app.services.notifications import create_notifications
from app.services.storage import store_eml
from app.services.folder_mapping import reconcile_folder_labels

log = logging.getLogger('xtrapec.imap.folders')


def _import_folder_batch(db, connection, box, folder, validity, uids, *, archive=False):
    location_model = MessageArchiveLocation if archive else MessageImapLocation
    count = 0
    for uid in uids:
        location = db.scalar(select(location_model.id).where(
            location_model.folder_id == folder.id,
            location_model.uidvalidity == validity,
            location_model.imap_uid == uid))
        if location:
            folder.next_uid = uid + 1
            db.commit()
            continue
        metadata = _fetch_metadata(connection, uid)
        if metadata is None:
            folder.next_uid = uid + 1
            db.commit()
            continue  # expunged during poll
        size, received_at = metadata
        if size > get_settings().max_message_bytes:
            raise RuntimeError('IMAP folder message exceeds MAX_MESSAGE_BYTES')
        raw = _fetch_eml(connection, uid, expected_size=size)
        if raw is None:
            folder.next_uid = uid + 1
            db.commit()
            continue
        if len(raw) > get_settings().max_message_bytes:
            raise RuntimeError('IMAP folder message exceeds MAX_MESSAGE_BYTES')
        if not archive and check_restored_ingestion(db, connection, box, folder.id, folder.remote_name, validity, uid, raw, received_at):
            folder.next_uid = uid + 1
            db.commit()
            continue
        digest = hashlib.sha256(raw).hexdigest()
        # Deduplicate only byte-identical EMLs for the same mailbox: Message-ID
        # alone is not reliable as a uniqueness constraint across providers.
        is_sent = folder.kind == 'sent'
        direction = 'outbound' if is_sent else 'inbound'
        query = select(Message).where(Message.mailbox_id == box.id,
                                      Message.eml_sha256 == digest)
        # For Sent, never turn an inbound message into sent by matching a hash.
        # For an incoming duplicate of an already imported Sent, keep its
        # original direction instead of creating a second record.
        if is_sent:
            query = query.where(Message.direction == 'outbound')
        match = db.scalar(query.limit(1))
        parsed = None
        if match is None and is_sent:
            # A provider may reserialize an EML after XtraPEC's SMTP send,
            # changing its bytes while preserving Message-ID. Link only an
            # explicitly app-authored outbound record with matching sender,
            # recipients and subject. Never guess authors for legacy mail.
            parsed = parse_email(raw)
            internet_id = (parsed.get('internet_message_id') or '').strip()
            if internet_id and parsed.get('recipients'):
                from app.services.pec_crypto import blind,normalize_id
                candidates = db.scalars(select(Message).where(
                    Message.mailbox_id == box.id, Message.direction == 'outbound',
                    Message.internet_blind == blind('rfc',normalize_id(internet_id)),
                    Message.created_by_id.is_not(None)).limit(10)).all()
                recipients = {str(x).strip().casefold() for x in parsed['recipients']}
                for candidate in candidates:
                    if (candidate.internet_message_id==internet_id and (candidate.sender or '').strip().casefold() == (parsed.get('sender') or '').strip().casefold()
                        and (candidate.subject or '').strip() == (parsed.get('subject') or '').strip()
                        and {str(x).strip().casefold() for x in (candidate.recipients or [])} == recipients):
                        match = candidate
                        break
        if match is None:
            parsed = parsed or parse_email(raw)
            parsed['received_at'] = received_at
            initial = is_initial_message(folder, validity, uid)
            managed = should_auto_manage(folder, validity, uid, received_at) if not is_sent else False
            # Separate opaque folder ID avoids UID collisions and path traversal.
            path = store_eml(box.id, f'{folder.id}-{validity}', uid, raw)
            match = Message(mailbox_id=box.id, direction='outbound' if is_sent else 'inbound',
                            raw_path=path, size_bytes=len(raw), eml_sha256=digest,
                            workflow_state='not_applicable' if is_sent else ('managed' if managed else 'unmanaged'),
                            delivery_status='imported' if is_sent else None, **parsed)
            db.add(match)
            db.flush()
            if not is_sent:
                rule_applied=False
                is_receipt = correlate_inbound_receipt(db, match, raw)
                if not initial and not archive and not is_receipt:
                    rule_applied=apply_inbound_rules(db, match)
                if not initial and not is_receipt and not archive:
                    from app.services.reputation import apply_reputation
                    if not rule_applied:apply_reputation(db,match,raw)
                    create_notifications(db, box, 'new_mail', message=match,
                                         target_user_id=match.assigned_to_user_id)
            audit(db, 'message.folder_ingested', mailbox_id=box.id, message_id=match.id,
                  details={'folder_id': folder.id, 'kind': folder.kind,
                           'source': 'external_archive' if archive else 'primary', 'historical': initial})
            count += 1
        else:
            audit(db, 'message.folder_duplicate_linked', mailbox_id=box.id, message_id=match.id,
                  details={'folder_id': folder.id, 'source': 'external_archive' if archive else 'primary'})
        if is_sent:
            reconcile_for_outbound(db, match)
        if folder.label_id and not db.scalar(select(MessageLabel.id).where(
                MessageLabel.message_id == match.id, MessageLabel.label_id == folder.label_id)):
            db.add(MessageLabel(message_id=match.id, label_id=folder.label_id))
        db.add(location_model(message_id=match.id, folder_id=folder.id,
                              uidvalidity=validity, imap_uid=uid))
        folder.next_uid = uid + 1
        folder.imported_count += 1
        db.commit()
    return count


def sync_folder(db, connection, box, folder, *, archive=False):
    if not archive and folder.remote_name.casefold() == box.imap_folder.casefold():
        raise ValueError('Cartella aggiuntiva coincide con la INBOX primaria')
    status, _ = connection.select(folder.remote_name, readonly=True)
    if status != 'OK':
        raise RuntimeError('IMAP folder readonly SELECT failed')
    validity = str(_imap_response_integer(connection, 'UIDVALIDITY'))
    if folder.uidvalidity is not None and validity != folder.uidvalidity:
        # Changing the cursor blindly can reinterpret old UID values.
        raise RuntimeError('Folder UIDVALIDITY changed: administrator review required')
    repaired = reconcile_folder_labels(db, folder, archive=archive)
    if repaired['renamed'] or repaired['linked']:
        db.commit()
    if folder.initial_sync_completed_at is None:
        if folder.initial_snapshot_uidvalidity is None:
            uidnext = _imap_response_integer(connection, 'UIDNEXT')
            if uidnext < 1:
                raise RuntimeError('Invalid folder UIDNEXT')
            folder.uidvalidity = validity
            folder.initial_snapshot_uidvalidity = validity
            folder.initial_snapshot_max_uid = uidnext - 1
            folder.next_uid = 1
            audit(db, 'mailbox.folder_snapshot', mailbox_id=box.id,
                  details={'folder_id': folder.id, 'initial_max_uid': uidnext-1,
                           'policy': folder.initial_sync_policy})
            db.commit()  # Persist boundary before first fetch.
        elif validity != folder.initial_snapshot_uidvalidity:
            raise RuntimeError('Folder UIDVALIDITY changed during initial import')
        uids = _search_uids(connection, folder.next_uid, folder.initial_snapshot_max_uid)
        processed = _import_folder_batch(db, connection, box, folder, validity, uids[:BATCH_SIZE], archive=archive)
        if len(uids) > BATCH_SIZE:
            folder.last_sync_at = None
            db.commit()
            return processed, False
        folder.initial_sync_completed_at = datetime.now(timezone.utc)
        audit(db, 'mailbox.folder_initial_completed', mailbox_id=box.id,
              details={'folder_id': folder.id, 'imported': folder.imported_count})
        db.commit()
    else:
        processed = 0
    pending = _search_uids(connection, folder.next_uid, None)
    processed += _import_folder_batch(db, connection, box, folder, validity, pending[:BATCH_SIZE], archive=archive)
    completed = len(pending) <= BATCH_SIZE
    folder.last_sync_at = datetime.now(timezone.utc) if completed else None
    folder.last_error = None
    db.commit()
    return processed, completed


def sync_additional_folders(db, box):
    folders = db.scalars(select(MailboxFolder).where(
        MailboxFolder.mailbox_id == box.id, MailboxFolder.enabled.is_(True))
        .order_by(MailboxFolder.remote_name)).all()
    if not folders:
        return 0, True, False
    conn = imap_connect(box)
    processed = 0
    complete = True
    failed = False
    try:
        for folder in folders:
            try:
                imported, done = sync_folder(db, conn, box, folder)
                processed += imported
                complete = complete and done
            except Exception as exc:
                db.rollback()
                folder = db.get(MailboxFolder, folder.id)
                first_failure = not bool(folder.last_error)
                folder.last_error = type(exc).__name__[:100]
                folder.last_sync_at = datetime.now(timezone.utc)
                if first_failure:
                    create_notifications(db, box, 'sync_error')
                db.commit()
                failed = True
                # Do not let one broken archive interrupt all other folders,
                # but never mark the mailbox healthy while a folder is failing.
                log.warning('IMAP folder failed for mailbox %s, folder %s: %s',
                            box.id, folder.id, type(exc).__name__)
                complete = False
        return processed, complete, failed
    finally:
        try:
            conn.logout()
        except Exception:
            pass


def sync_external_archive(db, box):
    """Optional archive IMAP account with its own credentials and cursor tables.

    Bound work per tick. One bad external account cannot block main INBOX/Sent.
    Imported archive history never generates new-mail notifications.
    """
    archive = db.get(MailboxArchive, box.id)
    if not archive or not archive.enabled:
        return 0
    folders = db.scalars(select(MailboxArchiveFolder).where(
        MailboxArchiveFolder.mailbox_id == box.id, MailboxArchiveFolder.enabled.is_(True))
        .order_by(MailboxArchiveFolder.last_sync_at.asc().nullsfirst(),
                  MailboxArchiveFolder.remote_name).limit(10)).all()
    if not folders:
        return 0
    conn = None
    processed = 0
    try:
        conn = imap_connect_archive(archive)
        for folder in folders:
            try:
                imported, _ = sync_folder(db, conn, box, folder, archive=True)
                processed += imported
            except Exception as exc:
                db.rollback()
                item = db.get(MailboxArchiveFolder, folder.id)
                item.last_error = type(exc).__name__[:100]
                item.last_sync_at = datetime.now(timezone.utc)
                db.commit()
                log.warning('External archive folder failed mailbox=%s folder=%s error=%s',
                            box.id, folder.id, type(exc).__name__)
        archive.last_error = None
        archive.last_sync_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        db.rollback()
        archive = db.get(MailboxArchive, box.id)
        archive.last_error = type(exc).__name__[:100]
        archive.last_sync_at = datetime.now(timezone.utc)
        db.commit()
        log.warning('External archive connection failed mailbox=%s error=%s', box.id, type(exc).__name__)
    finally:
        if conn:
            try:
                conn.logout()
            except Exception:
                pass
    return processed
