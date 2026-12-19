"""Admin opt-in extra IMAP folders, read-only and independent from INBOX."""
import hashlib
import json
from pydantic import BaseModel, Field
from typing import Literal
from cryptography.fernet import InvalidToken
from app.security import fernet
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin, need_mailbox
from app.models import MailboxFolder, User, Message, MessageImapLocation, MessageArchiveLocation
from app.schemas import FolderIn, FolderToggle
from app.models import (AuditEvent, PecReceipt, MessageAssignee, MessageGroupAssignee,
                        MessageReplyLease, Draft, OperatorAcknowledgement, BulkRecipient)
from app.services.auditing import audit, audit_many
from app.services.connections import imap_connect
from app.services.imap_sync import _imap_response_integer
from app.services.imap_discovery import discover_folders, folder_label
from app.services.receipts import normalize_id
from app.services.pec_crypto import blind
from app.services.folder_mapping import configure_folders, reconcile_folder_labels

from app.services.worker_guard import try_mailbox_transaction_lock


def lock_mapping_transaction(db, box_id):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')


router = APIRouter(prefix='/mailboxes', tags=['IMAP Folders'])


def folder_out(folder):
    return {k: getattr(folder, k) for k in (
        'id', 'mailbox_id', 'remote_name', 'kind', 'enabled', 'initial_sync_policy',
        'initial_sync_cutoff_date', 'initial_snapshot_max_uid', 'initial_sync_completed_at',
        'imported_count', 'last_sync_at', 'last_error', 'label_id')}


@router.get('/{box_id}/folders')
def folders(box_id: str, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    need_mailbox(db, admin, box_id, 'manage')
    return [folder_out(x) for x in db.scalars(select(MailboxFolder).where(
        MailboxFolder.mailbox_id == box_id).order_by(MailboxFolder.remote_name))]


@router.post('/{box_id}/folders', status_code=201)
def add_folder(box_id: str, payload: FolderIn, request: Request,
               admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    lock_mapping_transaction(db, box_id)
    box = need_mailbox(db, admin, box_id, 'manage')
    if payload.remote_name.casefold() == box.imap_folder.casefold():
        raise HTTPException(409, 'Cartella primaria non duplicabile')
    current = db.scalar(select(MailboxFolder).where(
        MailboxFolder.mailbox_id == box_id, MailboxFolder.remote_name == payload.remote_name))
    if current:
        raise HTTPException(409, 'Cartella gia configurata')
    if payload.kind == 'archive':
        # Legacy beta.9 API: a same-server archive *folder* is incoming, not
        # the optional independent Archive PEC account.
        payload.kind = 'inbound'
    created = configure_folders(db, box_id, [payload], policy=payload.initial_sync_policy)
    folder = created[0]
    folder.enabled = payload.enabled
    folder.initial_sync_cutoff_date = payload.initial_sync_cutoff_date
    audit(db, 'mailbox.folder_added', admin, request=request, mailbox_id=box_id,
          details={'folder_id': folder.id, 'kind': folder.kind,
                   'policy': folder.initial_sync_policy, 'enabled': folder.enabled})
    db.commit()
    return folder_out(folder)


@router.patch('/{box_id}/folders/{folder_id}')
def toggle_folder(box_id: str, folder_id: str, payload: FolderToggle, request: Request,
                  admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    lock_mapping_transaction(db, box_id)
    need_mailbox(db, admin, box_id, 'manage')
    folder = db.get(MailboxFolder, folder_id)
    if not folder or folder.mailbox_id != box_id:
        raise HTTPException(404, 'Cartella non trovata')
    if folder.last_error and payload.enabled:
        raise HTTPException(409, 'Cartella con errore: verificare UIDVALIDITY e configurazione prima di riabilitare')
    folder.enabled = payload.enabled
    audit(db, 'mailbox.folder_enabled' if payload.enabled else 'mailbox.folder_disabled',
          admin, request=request, mailbox_id=box_id, details={'folder_id': folder.id})
    db.commit()
    return folder_out(folder)


@router.post('/{box_id}/folders/{folder_id}/revalidate')
def revalidate_folder(box_id: str, folder_id: str, request: Request,
                      admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    """Check read-only namespace/UID generation without resetting any saved cursor."""
    lock_mapping_transaction(db, box_id)
    box = need_mailbox(db, admin, box_id, 'manage')
    folder = db.get(MailboxFolder, folder_id)
    if not folder or folder.mailbox_id != box_id:
        raise HTTPException(404, 'Cartella non trovata')
    if folder.enabled:
        raise HTTPException(409, 'Disabilitare la cartella prima della revisione')
    conn = None
    try:
        conn = imap_connect(box)
        status, _ = conn.select(folder.remote_name, readonly=True)
        if status != 'OK':
            raise RuntimeError('SELECT failed')
        uidvalidity = str(_imap_response_integer(conn, 'UIDVALIDITY'))
        if folder.uidvalidity is not None and uidvalidity != folder.uidvalidity:
            raise HTTPException(409, 'UIDVALIDITY cambiata: mantenere disabilitata e pianificare recupero assistito')
        folder.last_error = None
        audit(db, 'mailbox.folder_revalidated', admin, request=request,
              mailbox_id=box_id, details={'folder_id': folder.id})
        db.commit()
        return folder_out(folder)
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise HTTPException(502, 'Verifica IMAP non riuscita; cartella invariata') from None
    finally:
        if conn:
            try:
                conn.logout()
            except Exception:
                pass


@router.get('/{box_id}/discover')
def discover_current(box_id: str, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    box = need_mailbox(db, admin, box_id, 'manage')
    conn = None
    try:
        conn = imap_connect(box)
        return discover_folders(conn)
    except Exception:
        raise HTTPException(502, 'Elenco cartelle IMAP non disponibile: controllare connessione e credenziali') from None
    finally:
        if conn:
            try: conn.logout()
            except Exception: pass


class MappingApply(BaseModel):
    target: Literal['sent', 'inbound']
    confirmation: str = Field(min_length=1, max_length=4096)


def correction_plan(db, box, folder, target, *, lock=False):
    # Bounded synchronous operation; never partially correct a large folder.
    loc = MessageImapLocation
    ids = select(loc.message_id).where(loc.folder_id == folder.id)
    query = select(Message).where(Message.mailbox_id == box.id, Message.id.in_(ids)).order_by(Message.id).limit(5001)
    if lock:
        query = query.with_for_update()
    rows = db.scalars(query.execution_options(populate_existing=True)).all()
    direction = 'outbound' if target == 'sent' else 'inbound'
    blocked = []
    changes = []
    state = []
    # Bound parameter counts and memory on both supported database engines.
    # Keep the original row locks and deterministic snapshot ordering.
    for offset in range(0, min(len(rows), 5000), 400):
        batch = rows[offset:min(offset + 400, 5000)]
        batch_ids = [msg.id for msg in batch]
        locations_by_id = {mid: [] for mid in batch_ids}
        for mid, fid, validity, uid in db.execute(select(
                loc.message_id, loc.folder_id, loc.uidvalidity, loc.imap_uid
        ).where(loc.message_id.in_(batch_ids)).order_by(loc.id)):
            locations_by_id[mid].append((fid, validity, uid))
        candidates = []
        conflicts = set()
        for msg in batch:
            locations = locations_by_id[msg.id]
            conflict = (len(locations) != 1 or locations[0][0] != folder.id or
                        locations[0][1] != folder.uidvalidity or msg.imap_uid is not None or
                        msg.created_by_id is not None or msg.assigned_to_user_id is not None or
                        msg.replied_at is not None or msg.source_kind != 'native' or
                        not msg.raw_path or not msg.eml_sha256)
            if msg.direction != direction:
                expected = ('unmanaged', None) if msg.direction == 'inbound' else ('not_applicable', 'imported')
                conflict = conflict or msg.direction not in {'inbound', 'outbound'} or (msg.workflow_state, msg.delivery_status) != expected
                if not conflict:
                    candidates.append(msg)
            if conflict:
                conflicts.add(msg.id)
        if candidates:
            candidate_ids = [msg.id for msg in candidates]
            checks = [MessageArchiveLocation.message_id, MessageAssignee.message_id,
                      MessageGroupAssignee.message_id, MessageReplyLease.message_id,
                      OperatorAcknowledgement.message_id, BulkRecipient.message_id,
                      Draft.reply_message_id, Draft.forward_message_id,
                      PecReceipt.receipt_message_id, PecReceipt.outbound_message_id]
            for column in checks:
                conflicts.update(db.scalars(select(column).where(column.in_(candidate_ids)).distinct()))
            conflicts.update(db.scalars(select(AuditEvent.message_id).where(
                AuditEvent.message_id.in_(candidate_ids),
                ~AuditEvent.action.in_(['message.folder_ingested', 'message.folder_duplicate_linked', 'message.mapping_corrected', 'message.read'])
            ).distinct()))
            hashes = {msg.eml_sha256 for msg in candidates}
            duplicates = set(db.scalars(select(Message.eml_sha256).where(
                Message.mailbox_id == box.id, Message.eml_sha256.in_(hashes)
            ).group_by(Message.eml_sha256).having(func.count(Message.id) > 1)))
            refs_by_id = {msg.id: {blind('rfc', ref) for ref in
                {normalize_id(msg.internet_message_id), normalize_id(msg.rfc_message_id)} - {''}}
                for msg in candidates}
            refs = set().union(*refs_by_id.values())
            outstanding = set()
            if refs:
                outstanding.update(db.scalars(select(PecReceipt.reference_blind).join(
                    Message, Message.id == PecReceipt.receipt_message_id).where(
                    Message.mailbox_id == box.id, PecReceipt.outbound_message_id.is_(None),
                    PecReceipt.reference_blind.in_(refs)).distinct()))
            for msg in candidates:
                if msg.eml_sha256 in duplicates or refs_by_id[msg.id] & outstanding:
                    conflicts.add(msg.id)
        for msg in batch:
            conflict = msg.id in conflicts
            if msg.direction != direction:
                (blocked if conflict else changes).append(msg.id if conflict else msg)
            state.append([msg.id, msg.direction, msg.workflow_state, msg.delivery_status,
                          msg.eml_sha256, [list(x) for x in locations_by_id[msg.id]], conflict])
    reason = None
    if len(rows) > 5000:
        reason = 'batch_limit'
    elif blocked:
        reason = 'message_conflict'
    elif folder.remote_name.casefold() == box.imap_folder.casefold() or folder.kind not in {'sent', 'inbound'}:
        reason = 'invalid_folder'
    elif not folder.uidvalidity or folder.last_error or (folder.initial_snapshot_uidvalidity and folder.initial_snapshot_uidvalidity != folder.uidvalidity):
        reason = 'unverified_folder'
    snapshot = [box.id, box.imap_host, box.imap_port, box.imap_security, box.imap_username,
                box.imap_password_encrypted, box.imap_folder, folder.id, folder.remote_name,
                folder.kind, folder.enabled, folder.uidvalidity, folder.next_uid, folder.label_id,
                folder.initial_snapshot_uidvalidity, folder.initial_snapshot_max_uid, target, reason, state]
    digest = hashlib.sha256(json.dumps(snapshot, separators=(',', ':'), default=str).encode()).hexdigest()
    return changes, blocked, reason, digest


@router.get('/{box_id}/folders/{folder_id}/mapping-preview')
def mapping_preview(box_id: str, folder_id: str, target: str,
                    admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    """Advisory local snapshot only; never authorizes or applies a correction."""
    lock_mapping_transaction(db, box_id)
    box = need_mailbox(db, admin, box_id, 'manage')
    folder = db.get(MailboxFolder, folder_id)
    if not folder or folder.mailbox_id != box_id:
        raise HTTPException(404, 'Cartella non trovata')
    if target not in {'sent', 'inbound'}:
        raise HTTPException(422, 'Mappatura IMAP non valida')
    loc = MessageImapLocation
    ids = select(loc.message_id).where(loc.folder_id == folder.id)
    shared = or_(Message.imap_uid.is_not(None), Message.created_by_id.is_not(None),
                 Message.id.in_(select(loc.message_id).where(loc.folder_id != folder.id)),
                 Message.id.in_(select(MessageArchiveLocation.message_id)))
    direction = 'outbound' if target == 'sent' else 'inbound'
    scope = (Message.mailbox_id == box_id, Message.id.in_(ids))
    def count(*conditions):
        return db.scalar(select(func.count(Message.id)).where(*scope, *conditions))
    changes, blocked, reason, digest = correction_plan(db, box, folder, target)
    confirmation = None if reason else fernet().encrypt(json.dumps(['mapping-v1', admin.id, digest]).encode()).decode()
    return {
        'confirmation': confirmation, 'blocked_reason': reason, 'blocked_messages': len(blocked),
        'eligible_messages': len(changes),
        'folder_id': folder.id, 'remote_name': folder.remote_name,
        'current_kind': folder.kind, 'target_kind': target,
        'enabled': folder.enabled, 'uidvalidity': folder.uidvalidity,
        'next_uid': folder.next_uid, 'label_id': folder.label_id,
        'linked_messages': count(),
        'direction_mismatches': count(Message.direction != direction),
        'shared_or_local_messages': count(shared),
        'shared_or_local_mismatches': count(shared, Message.direction != direction),
        'advisory_only': True,
    }


@router.post('/{box_id}/folders/{folder_id}/mapping-apply')
def mapping_apply(box_id: str, folder_id: str, payload: MappingApply, request: Request,
                  admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    lock_mapping_transaction(db, box_id)
    conn = None
    try:
        box = need_mailbox(db, admin, box_id, 'manage')
        db.refresh(box)
        folder = db.get(MailboxFolder, folder_id, populate_existing=True)
        if not folder or folder.mailbox_id != box_id:
            raise HTTPException(404, 'Cartella non trovata')
        changes, blocked, reason, digest = correction_plan(db, box, folder, payload.target, lock=True)
        try:
            claims = json.loads(fernet().decrypt(payload.confirmation.encode(), ttl=600))
        except (InvalidToken, ValueError, UnicodeError):
            raise HTTPException(409, 'Anteprima non valida o scaduta') from None
        if reason or claims != ['mapping-v1', admin.id, digest]:
            raise HTTPException(409, 'Anteprima cambiata o conflitti presenti')
        try:
            conn = imap_connect(box)
            if not any(item['remote_name'] == folder.remote_name for item in discover_folders(conn)):
                raise HTTPException(409, 'Cartella remota non disponibile')
            status, _ = conn.select(folder.remote_name, readonly=True)
            if status != 'OK':
                raise RuntimeError('SELECT failed')
            validity = _imap_response_integer(conn, 'UIDVALIDITY')
            if validity <= 0 or str(validity) != folder.uidvalidity:
                raise HTTPException(409, 'UIDVALIDITY cambiata')
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(502, 'Verifica IMAP non riuscita') from None
        previous = folder.kind
        entries = []
        for msg in changes:
            old = msg.direction
            msg.direction = 'outbound' if payload.target == 'sent' else 'inbound'
            msg.workflow_state = 'not_applicable' if payload.target == 'sent' else 'unmanaged'
            msg.delivery_status = 'imported' if payload.target == 'sent' else None
            entries.append((msg.id, {'folder_id': folder.id, 'from': old, 'to': msg.direction}))
        if entries:
            audit_many(db, 'message.mapping_corrected', admin, request=request,
                       mailbox_id=box_id, entries=entries)
        folder.kind = payload.target
        # Preserve existing associations, but stop auto-labeling future sent mail.
        if previous != payload.target:
            folder.label_id = (None if payload.target == 'sent' else
                               folder_label(db, box_id, folder.remote_name))
        if previous != payload.target or changes:
            audit(db, 'mailbox.folder_mapping_corrected', admin, request=request, mailbox_id=box_id,
                  details={'folder_id': folder.id, 'from': previous, 'to': payload.target, 'changed': len(changes)})
        db.commit()
        return {'folder_id': folder_id, 'kind': payload.target, 'changed': len(changes)}
    except Exception:
        db.rollback()
        raise
    finally:
        if conn:
            try:
                conn.logout()
            except Exception:
                pass


@router.post('/{box_id}/folders/{folder_id}/labels/reconcile')
def reconcile_mapped_folder_labels(box_id: str, folder_id: str, request: Request,
                                   admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    """Repair only auto-generated names and missing associations; never re-fetch EML."""
    lock_mapping_transaction(db, box_id)
    need_mailbox(db, admin, box_id, 'manage')
    folder = db.get(MailboxFolder, folder_id)
    if not folder or folder.mailbox_id != box_id:
        raise HTTPException(404, 'Cartella non trovata')
    result = reconcile_folder_labels(db, folder, archive=False)
    audit(db, 'mailbox.folder_labels_reconciled', admin, request=request,
          mailbox_id=box_id, details={'folder_id': folder_id, **result})
    db.commit()
    return result
