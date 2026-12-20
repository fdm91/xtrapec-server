"""Encrypted EML and draft attachment storage; no plaintext runtime fallback."""
import os
import io
import hashlib
import hmac
import tempfile
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from cryptography.exceptions import InvalidTag
from app.config import get_settings
from app.services.pec_crypto import seal_bytes,open_bytes,BINARY_PREFIX,blind

OVERHEAD=32
MARKER='.xtrapec-encrypted-v1'
# Runtime requires the exact current revision. The offline converter can also
# verify older, explicitly supported encrypted schemas; never accept unknown heads.
ARCHIVE_SCHEMA='042_mail_safety'
OFFLINE_ARCHIVE_SCHEMAS=('032_pec_encryption','033_signature_audience',
                         '034_password_change_required','035_rule_runs',
                         '036_rule_run_reports','037_mobile_push','038_provider_retention','039_message_features','040_discussion_reads','041_admin_controls',ARCHIVE_SCHEMA)


def safe_path(root,relative):
    if not isinstance(relative,str) or not relative or '\\' in relative or '\x00' in relative:
        raise ValueError('Invalid archive path')
    p=PurePosixPath(relative)
    if p.is_absolute() or str(p)!=relative or '..' in p.parts or not p.parts:raise ValueError('Invalid archive path')
    root=Path(root).resolve();path=root
    for part in p.parts:
        path=path/part
        if path.is_symlink():raise ValueError('Invalid archive path')
    if not path.resolve().is_relative_to(root):raise ValueError('Invalid archive path')
    return path


def atomic_write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,temp=tempfile.mkstemp(dir=path.parent,prefix='.pending-')
    try:
        with os.fdopen(fd,'wb') as handle:
            handle.write(content);handle.flush();os.fsync(handle.fileno())
        os.replace(temp,path)
        dfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
    finally:
        if os.path.exists(temp):os.unlink(temp)


def write_encrypted(root,relative,content):
    path=safe_path(root,relative)
    atomic_write(path,seal_bytes(content,'file/'+relative))
    return path


def decode_file(raw,relative):
    try:return open_bytes(raw,'file/'+relative)
    except (InvalidTag,ValueError,TypeError) as exc:raise ValueError('PEC archive authentication failed') from exc


class StoredFile:
    # The returned object deliberately cannot be passed to FileResponse, which
    # would return ciphertext. Only authenticated plaintext reads are provided.
    def __init__(self,root,relative):
        self.path=safe_path(root,relative);self.relative=relative
        if not self.path.is_file():raise FileNotFoundError('File EML non disponibile')
    def is_file(self):return self.path.is_file()
    def stat(self):
        size=self.path.stat().st_size
        if size<OVERHEAD:raise ValueError('PEC archive authentication failed')
        return SimpleNamespace(st_size=size-OVERHEAD)
    def read_bytes(self):
        max_size=get_settings().max_message_bytes if hasattr(get_settings(),'max_message_bytes') else 150000000
        if self.stat().st_size>max_size:raise ValueError('PEC archive too large')
        with os.fdopen(os.open(self.path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as inp:raw=inp.read(max_size+OVERHEAD+1)
        if len(raw)>max_size+OVERHEAD:raise ValueError('PEC archive too large')
        return decode_file(raw,self.relative)
    def open(self,mode='rb'):
        if mode!='rb':raise ValueError('Read-only decrypted archive')
        return io.BytesIO(self.read_bytes())
    def unlink(self,missing_ok=False):self.path.unlink(missing_ok=missing_ok)


def store_eml(mailbox_id,uidvalidity,uid,content):
    relative=f'{mailbox_id}/{uidvalidity}/{uid}.eml'
    write_encrypted(get_settings().storage_root,relative,content)
    return relative


def resolve_eml(relative):
    if not relative:raise FileNotFoundError('Messaggio senza file EML')
    return StoredFile(get_settings().storage_root,relative)


def store_draft_file(draft_id,attachment_id,content):
    import uuid
    uuid.UUID(draft_id);uuid.UUID(attachment_id)
    relative=f'drafts/{draft_id}/{attachment_id}'
    write_encrypted(get_settings().storage_root,relative,content)
    return relative


def mark_archive_ready(root):
    atomic_write(Path(root)/MARKER,blind('archive-marker','version-1').encode())


def require_archive_ready(db):
    from sqlalchemy import select,text
    from app.models import Message,DraftAttachment
    if db.bind.dialect.name!='postgresql':return
    if db.scalar(text('SELECT version_num FROM alembic_version')) != ARCHIVE_SCHEMA:raise RuntimeError('PEC encryption migration required')
    root=Path(get_settings().storage_root);marker=root/MARKER
    if marker.is_file() and not marker.is_symlink() and hmac.compare_digest(marker.read_bytes(),blind('archive-marker','version-1').encode()):return
    if marker.exists() or db.scalar(select(Message.id).where(Message.raw_path.is_not(None)).limit(1)) or db.scalar(select(DraftAttachment.id).limit(1)) or (root.exists() and any(root.iterdir())):
        raise RuntimeError('Run offline PEC archive encryption and verification before startup')
    mark_archive_ready(root)
