"""Optional paid/external PEC archive: distinct TLS IMAP login and UID cursors.

Exactly one archive account per mailbox; no SMTP and no automatic folder
creation without a deliberate admin mapping. Never reveal encrypted secrets.
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin, need_mailbox
from app.models import MailboxArchive, MailboxArchiveFolder, User
from app.schemas import MailboxArchiveIn, MailboxArchiveUpdate, FolderMappingIn
from app.security import encrypt_secret
from app.services.connections import imap_connect_archive
from app.services.imap_discovery import discover_folders
from app.services.folder_mapping import configure_folders
from app.services.auditing import audit

from app.services.worker_guard import try_mailbox_transaction_lock


router = APIRouter(prefix='/mailboxes', tags=['IMAP Archive'])


def _safe(db, row):
    if not row:
        return {'configured': False, 'enabled': False, 'folders': []}
    folders = db.scalars(select(MailboxArchiveFolder).where(
        MailboxArchiveFolder.mailbox_id == row.mailbox_id).order_by(MailboxArchiveFolder.remote_name)).all()
    return {'configured': True, 'enabled': row.enabled, 'imap_host': row.imap_host,
            'imap_port': row.imap_port, 'imap_security': row.imap_security,
            'imap_username': row.imap_username, 'last_sync_at': row.last_sync_at,
            'last_error': row.last_error,
            'folders': [{'id': f.id, 'remote_name': f.remote_name, 'kind': f.kind,
                         'enabled': f.enabled, 'label_id': f.label_id,
                         'imported_count': f.imported_count, 'last_error': f.last_error,
                         'last_sync_at': f.last_sync_at} for f in folders]}


@router.get('/{box_id}/archive')
def archive_settings(box_id: str, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    need_mailbox(db, admin, box_id, 'manage')
    return _safe(db, db.get(MailboxArchive, box_id))


@router.put('/{box_id}/archive')
def configure_archive(box_id: str, payload: MailboxArchiveIn, request: Request,
                      admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    need_mailbox(db, admin, box_id, 'manage')
    row = db.get(MailboxArchive, box_id)
    if row is not None:
        # Never reuse an archive UID cursor against changed remote account.
        if any((payload.imap_host != row.imap_host,
                payload.imap_port != row.imap_port,
                payload.imap_security != row.imap_security,
                payload.imap_username != row.imap_username)) and db.scalar(
                    select(MailboxArchiveFolder.id).where(
                        MailboxArchiveFolder.mailbox_id == box_id,
                        MailboxArchiveFolder.initial_snapshot_uidvalidity.is_not(None)).limit(1)):
            raise HTTPException(409, 'Archivio con storico: cambio account richiede una migrazione assistita')
        if row.enabled:
            raise HTTPException(409, 'Disabilitare la sincronizzazione archivio prima della riconfigurazione')
    else:
        row = MailboxArchive(mailbox_id=box_id)
        db.add(row)
    row.imap_host = payload.imap_host
    row.imap_port = payload.imap_port
    row.imap_security = payload.imap_security
    row.imap_username = payload.imap_username
    row.imap_password_encrypted = encrypt_secret(payload.imap_password)
    row.enabled = payload.enabled
    db.flush()
    if payload.folder_mappings:
        configure_folders(db, box_id, payload.folder_mappings, archive=True)
    if row.enabled and not db.scalar(select(MailboxArchiveFolder.id).where(
            MailboxArchiveFolder.mailbox_id == box_id, MailboxArchiveFolder.enabled.is_(True)).limit(1)):
        db.rollback()
        raise HTTPException(422, 'Selezionare almeno una cartella archivio da sincronizzare')
    audit(db, 'mailbox.external_archive_configured', admin, request=request, mailbox_id=box_id,
          details={'enabled': row.enabled, 'mapped_folder_count': len(payload.folder_mappings)})
    db.commit()
    return _safe(db, row)


@router.patch('/{box_id}/archive')
def update_archive(box_id: str, payload: MailboxArchiveUpdate, request: Request,
                   admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    need_mailbox(db, admin, box_id, 'manage')
    row = db.get(MailboxArchive, box_id)
    if row is None:
        raise HTTPException(404, 'Archivio non configurato')
    changes = payload.model_dump(exclude_unset=True)
    identity = ('imap_host', 'imap_port', 'imap_security', 'imap_username')
    if any(k in changes and changes[k] != getattr(row, k) for k in identity):
        if row.enabled or db.scalar(select(MailboxArchiveFolder.id).where(
                MailboxArchiveFolder.mailbox_id == box_id,
                MailboxArchiveFolder.initial_snapshot_uidvalidity.is_not(None)).limit(1)):
            raise HTTPException(409, 'Identita archivio non modificabile con sincronizzazione o storico')
    if changes.get('enabled') and not db.scalar(select(MailboxArchiveFolder.id).where(
                MailboxArchiveFolder.mailbox_id == box_id, MailboxArchiveFolder.enabled.is_(True)).limit(1)):
        raise HTTPException(422, 'Selezionare una cartella archivio prima di abilitarlo')
    for k, value in changes.items():
        if value is not None:
            if k == 'imap_password':
                row.imap_password_encrypted = encrypt_secret(value)
            else:
                setattr(row, k, value)
    audit(db, 'mailbox.external_archive_updated', admin, request=request, mailbox_id=box_id,
          details={'changed_fields': list(changes), 'enabled': row.enabled})
    db.commit()
    return _safe(db, row)


@router.get('/{box_id}/archive/discover')
def discover_archive(box_id: str, admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    need_mailbox(db, admin, box_id, 'manage')
    row = db.get(MailboxArchive, box_id)
    if row is None:
        raise HTTPException(404, 'Archivio non configurato')
    conn = None
    try:
        conn = imap_connect_archive(row)
        return discover_folders(conn)
    except Exception:
        raise HTTPException(502, 'Elenco cartelle archivio non disponibile') from None
    finally:
        if conn:
            try: conn.logout()
            except Exception: pass


@router.post('/{box_id}/archive/folders', status_code=201)
def add_archive_folder(box_id: str, payload: FolderMappingIn, request: Request,
                       admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    need_mailbox(db, admin, box_id, 'manage')
    if db.get(MailboxArchive, box_id) is None:
        raise HTTPException(404, 'Configurare prima archivio PEC')
    if db.scalar(select(MailboxArchiveFolder.id).where(
            MailboxArchiveFolder.mailbox_id == box_id,
            MailboxArchiveFolder.remote_name == payload.remote_name).limit(1)):
        raise HTTPException(409, 'Cartella archivio gia configurata')
    folder = configure_folders(db, box_id, [payload], archive=True)[0]
    audit(db, 'mailbox.external_archive_folder_added', admin, request=request,
          mailbox_id=box_id, details={'folder_id': folder.id, 'kind': folder.kind})
    db.commit()
    return _safe(db, db.get(MailboxArchive, box_id))
