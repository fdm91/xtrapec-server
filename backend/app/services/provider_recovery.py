"""Per-location immutable encrypted recovery capsule for IMAP retention.

This is a second, read-back-verified copy, not a substitute for off-site DR.
Use the configured backup key and a disjoint administrator-owned backup root.
No automatic cleanup, overwrites, plaintext temporary files, or secret logging.
"""
from hashlib import sha256
from hmac import compare_digest
from pathlib import Path
from uuid import UUID
import json
import os
import shutil
import stat
import struct
import tempfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag
from app.services.provider_imap import ProviderBlocked, verified_local

MAGIC = b'XTRAPEC-IMAP-RECOVERY-1\n'
MAX_METADATA = 16384


def _uuid(value):
    try:
        parsed = str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise ProviderBlocked('RecoveryIdentityInvalid') from None
    if value != parsed:
        raise ProviderBlocked('RecoveryIdentityInvalid')
    return parsed


def _root(backup_root, storage_root):
    backup = Path(backup_root)
    storage = Path(storage_root)
    if not backup.is_absolute() or not storage.is_absolute() or backup.is_symlink() or storage.is_symlink() or not backup.is_dir() or not storage.is_dir():
        raise ProviderBlocked('RecoveryStorageUnavailable')
    backup, storage = backup.resolve(strict=True), storage.resolve(strict=True)
    if backup == storage or backup.is_relative_to(storage) or storage.is_relative_to(backup):
        raise ProviderBlocked('RecoveryStorageNotIndependent')
    return backup


def _private_dir(parent, name):
    path = parent / name
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        pass
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise ProviderBlocked('RecoveryStorageUnsafe')
    return path


def _path(backup_root, storage_root, capsule_id):
    capsule_id = _uuid(capsule_id)
    root = _root(backup_root, storage_root)
    directory = _private_dir(_private_dir(root, 'provider-retention'), capsule_id[:2])
    return directory / (capsule_id + '.xpr')


def _key(value):
    if type(value) is not bytes or len(value) != 32:
        raise ProviderBlocked('RecoveryKeyInvalid')
    return AESGCM(value)


def _metadata(metadata, capsule_id, raw, maximum):
    # Strictly bind to the expected committed message and source location.
    if not isinstance(metadata, dict) or set(metadata) != {'capsule_id','mailbox_id','message_id','provider_fingerprint','folder','validity','uid','size','digest','received_at','flags'}:
        raise ProviderBlocked('RecoveryMetadataInvalid')
    if metadata['capsule_id'] != capsule_id:
        raise ProviderBlocked('RecoveryIdentityInvalid')
    _uuid(metadata['mailbox_id']); _uuid(metadata['message_id'])
    import re
    from datetime import datetime
    from app.services.provider_imap import quote_name, uid_number, _append_flags
    if not isinstance(metadata['provider_fingerprint'], str) or not re.fullmatch(r'[0-9a-f]{64}',metadata['provider_fingerprint']):
        raise ProviderBlocked('RecoveryIdentityInvalid')
    quote_name(metadata['folder']); uid_number(metadata['validity']); uid_number(metadata['uid'])
    try:
        at = datetime.fromisoformat(metadata['received_at'])
        if at.tzinfo is None or not isinstance(metadata['flags'], list) or len(metadata['flags']) > 64:
            raise ValueError()
        _append_flags(metadata['flags'])
    except (TypeError, ValueError, OverflowError):
        raise ProviderBlocked('RecoveryMetadataInvalid') from None
    verified_local(raw, metadata['size'], metadata['digest'], maximum)
    data = json.dumps(metadata,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
    if not 0 < len(data) <= MAX_METADATA:
        raise ProviderBlocked('RecoveryMetadataInvalid')
    return data


def _read(path, key, capsule_id, maximum):
    try:
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), 'rb') as stream:
            st = os.fstat(stream.fileno())
            bound = len(MAGIC) + 12 + 16 + 4 + MAX_METADATA + maximum
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or stat.S_IMODE(st.st_mode) != 0o600 or not len(MAGIC)+32 < st.st_size <= bound:
                raise ProviderBlocked('RecoveryCopyInvalid')
            blob = stream.read(bound+1)
        if len(blob)>bound or not blob.startswith(MAGIC):
            raise ProviderBlocked('RecoveryCopyInvalid')
        start = len(MAGIC)
        content = _key(key).decrypt(blob[start:start+12],blob[start+12:],MAGIC+capsule_id.encode('ascii'))
        if len(content)<4:
            raise ProviderBlocked('RecoveryCopyInvalid')
        size = struct.unpack('>I',content[:4])[0]
        if not 0<size<=MAX_METADATA or len(content)<=4+size:
            raise ProviderBlocked('RecoveryCopyInvalid')
        data,raw = content[4:4+size],content[4+size:]
        metadata = json.loads(data)
        if _metadata(metadata,capsule_id,raw,maximum) != data:
            raise ProviderBlocked('RecoveryCopyInvalid')
        return metadata,raw
    except (OSError, InvalidTag, ValueError, TypeError, struct.error):
        raise ProviderBlocked('RecoveryCopyInvalid') from None


def read_recovery(backup_root, storage_root, key, capsule_id, maximum):
    """Authenticate the entire encrypted capsule; return metadata and EML bytes."""
    return _read(_path(backup_root,storage_root,capsule_id),key,capsule_id,maximum)


def _persist(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ProviderBlocked('RecoveryCopyInvalid')
        os.fsync(fd)
    finally:os.close(fd)
    for directory in (path.parent,path.parent.parent,path.parent.parent.parent):
        dfd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(dfd)
        finally:os.close(dfd)


def ensure_recovery(backup_root, storage_root, key, capsule_id, metadata, raw, maximum, reserve_bytes):
    """Persist once and authenticate a full readback before remote mutation.

    Directory and file metadata are fsynced. A concurrent or previous capsule
    is accepted only if its authenticated metadata and exact bytes match.
    Existing capsules are never replaced, including after a crash.
    """
    capsule_id = _uuid(capsule_id)
    data = _metadata(metadata,capsule_id,raw,maximum)
    path = _path(backup_root,storage_root,capsule_id)
    if path.exists() or path.is_symlink():
        saved,copy = _read(path,key,capsule_id,maximum)
        if saved!=metadata or not compare_digest(copy,raw):
            raise ProviderBlocked('RecoveryCopyMismatch')
        _persist(path)
        return path
    if type(reserve_bytes) is not int or reserve_bytes<0 or shutil.disk_usage(path.parent).free < len(raw)+MAX_METADATA+reserve_bytes+128:
        raise ProviderBlocked('RecoveryDiskSpaceLow')
    nonce = os.urandom(12)
    blob = MAGIC+nonce+_key(key).encrypt(nonce,struct.pack('>I',len(data))+data+raw,MAGIC+capsule_id.encode('ascii'))
    fd,temp=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as out:
            out.write(blob);out.flush();os.fsync(out.fileno())
        try:
            os.link(temp,path,follow_symlinks=False)
        except FileExistsError:
            pass
        saved,copy = _read(path,key,capsule_id,maximum)
        if saved!=metadata or not compare_digest(copy,raw):
            raise ProviderBlocked('RecoveryCopyMismatch')
        # Persist creation of both shard and vault directories as well as file.
        _persist(path)
        return path
    finally:
        os.unlink(temp)
