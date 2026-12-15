"""Synthetic independent recovery-copy proof; no actual PEC or recovery keys."""
from uuid import uuid4
from hashlib import sha256
from pathlib import Path
import pytest
from app.services.provider_imap import ProviderBlocked
from app.services.provider_recovery import ensure_recovery,read_recovery

RAW=b'From: test@example.invalid\r\n\r\nPEC\r\n'
KEY=b'K'*32
MAX=1024*1024

@pytest.fixture
def setup(tmp_path):
    backup=tmp_path/'backup';backup.mkdir()
    storage=tmp_path/'mail';storage.mkdir()
    id=str(uuid4());meta={'capsule_id':id,'mailbox_id':str(uuid4()),'message_id':str(uuid4()),'provider_fingerprint':'a'*64,'folder':'INBOX','validity':10,'uid':1,'size':len(RAW),'digest':sha256(RAW).hexdigest(),'received_at':'2026-12-01T12:00:00+00:00','flags':['\\Seen']}
    return backup,storage,id,meta


def save(setup,key=KEY,raw=RAW,reserve=0):
    backup,storage,id,meta=setup
    return ensure_recovery(backup,storage,key,id,meta,raw,MAX,reserve)


def test_immutable_authenticated_copy(setup):
    path=save(setup);before=path.read_bytes()
    assert RAW not in before and path.stat().st_mode&0o777==0o600
    assert save(setup)==path and path.read_bytes()==before
    backup,storage,id,meta=setup
    assert read_recovery(backup,storage,KEY,id,MAX)==(meta,RAW)
    meta['uid']=2
    with pytest.raises(ProviderBlocked):save(setup)
    assert path.read_bytes()==before


@pytest.mark.parametrize('bad',['corrupt','wrong_key','symlink','wrong_mode','wrong_digest','missing_root','same_root','nested_root','no_space','bad_id'])
def test_fail_closed_recovery(setup,bad):
    backup,storage,id,meta=setup
    if bad in ('corrupt','wrong_key','symlink','wrong_mode'):
        path=save(setup)
        if bad=='corrupt':
            data=bytearray(path.read_bytes());data[-1]^=1;path.write_bytes(data)
        if bad=='symlink':
            other=path.with_suffix('.other');path.rename(other);path.symlink_to(other)
        if bad=='wrong_mode':path.chmod(0o644)
    if bad=='wrong_digest':meta['digest']='0'*64
    if bad=='missing_root':backup.rmdir()
    if bad=='same_root':backup=storage
    if bad=='nested_root':backup=storage/'backup';backup.mkdir()
    if bad=='bad_id':id='../unsafe'
    with pytest.raises(ProviderBlocked):save((backup,storage,id,meta),key=b'X'*32 if bad=='wrong_key' else KEY,reserve=10**30 if bad=='no_space' else 0)
