"""Admin opt-in extra IMAP folders, read-only and independent from INBOX."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import only_admin, need_mailbox
from app.models import MailboxFolder, User
from app.schemas import FolderIn, FolderToggle
from app.services.auditing import audit
from app.services.connections import imap_connect
from app.services.imap_sync import _imap_response_integer
from app.services.imap_discovery import discover_folders
from app.services.folder_mapping import configure_folders, reconcile_folder_labels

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


@router.post('/{box_id}/folders/{folder_id}/labels/reconcile')
def reconcile_mapped_folder_labels(box_id: str, folder_id: str, request: Request,
                                   admin: User = Depends(only_admin), db: Session = Depends(get_db)):
    """Repair only auto-generated names and missing associations; never re-fetch EML."""
    need_mailbox(db, admin, box_id, 'manage')
    folder = db.get(MailboxFolder, folder_id)
    if not folder or folder.mailbox_id != box_id:
        raise HTTPException(404, 'Cartella non trovata')
    result = reconcile_folder_labels(db, folder, archive=False)
    audit(db, 'mailbox.folder_labels_reconciled', admin, request=request,
          mailbox_id=box_id, details={'folder_id': folder_id, **result})
    db.commit()
    return result
