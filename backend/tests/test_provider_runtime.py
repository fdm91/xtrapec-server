"""Synthetic runtime policy, selection and worker coordinator tests. No real IMAP."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4
import os
import pytest
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine, select
from sqlalchemy.orm import declarative_base, Session
from app.services.provider_imap import ProviderBlocked
from app.services.provider_journal import define_tables, fingerprint
from app.services.provider_runtime import (ProviderRuntime, backup_evidence_valid,
    cutoff, source_is_complete, vault_root)
from app.services.provider_recovery import ensure_recovery, read_recovery
from test_provider_journal import RAW, DIGEST, STAMP, ADMIN, SESSION
from test_provider_imap import Provider, writes

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
B = str(uuid4()); B2 = str(uuid4()); M = str(uuid4()); M2 = str(uuid4()); F = str(uuid4()); F2 = str(uuid4())


def test_cutoff_zero_and_older_than_days():
    assert cutoff(0, NOW) is None
    assert cutoff(7, NOW) == NOW - timedelta(days=7)


@pytest.mark.parametrize('bad', ['missing','no_mount','same_device','permissions','marker_missing','marker_wrong','nested'])
def test_vault_fail_closed(tmp_path, monkeypatch, bad):
    storage = tmp_path / 'mail'; storage.mkdir()
    root = tmp_path / 'vault'; root.mkdir(mode=0o700)
    marker = root / '.xtrapec-provider-vault'
    marker.write_bytes(b'XTRAPEC-PROVIDER-VAULT-1\n'); marker.chmod(0o600)
    original_stat = Path.stat
    def fake_stat(self, *a, **k):
        st = original_stat(self, *a, **k)
        if self == root and bad != 'same_device':
            v = list(st); v[2] += 1
            return os.stat_result(v)
        return st
    monkeypatch.setattr(Path, 'stat', fake_stat)
    monkeypatch.setattr(os.path, 'ismount', lambda p: bad != 'no_mount')
    if bad == 'missing': root = tmp_path / 'missing'
    if bad == 'permissions': root.chmod(0o755)
    if bad == 'marker_missing': marker.unlink()
    if bad == 'marker_wrong': marker.write_bytes(b'X'*24)
    if bad == 'nested': root = storage / 'vault'; root.mkdir()
    with pytest.raises(ProviderBlocked):
        vault_root(SimpleNamespace(provider_recovery_root=str(root), storage_root=str(storage)))


def test_vault_verified_marker_and_mount(tmp_path, monkeypatch):
    storage=tmp_path/'mail'; storage.mkdir()
    root=tmp_path/'vault'; root.mkdir(mode=0o700)
    marker=root/'.xtrapec-provider-vault';marker.write_bytes(b'XTRAPEC-PROVIDER-VAULT-1\n');marker.chmod(0o600)
    original_stat=Path.stat
    def fake_stat(self,*a,**k):
        st=original_stat(self,*a,**k)
        if self==root:
            vals=list(st); vals[2]+=1;return os.stat_result(vals)
        return st
    monkeypatch.setattr(Path,'stat',fake_stat)
    monkeypatch.setattr(os.path,'ismount',lambda p: True)
    assert vault_root(SimpleNamespace(provider_recovery_root=str(root),storage_root=str(storage)))==root


@pytest.mark.parametrize('bad',['ok','stale_restore','stale_snapshot','partial','old_schema','sha','not_ready','wrong_source','not_isolated','wrong_type'])
def test_backup_evidence(bad):
    groups={'mailboxes','messages','eml','audit'};schema='041_admin_controls'
    source=SimpleNamespace(id='source',operation='stage',status='ready',sha256='a'*64,
        manifest={'schema':schema,'groups':list(groups),'created_at':(NOW-timedelta(hours=2)).isoformat()})
    job=SimpleNamespace(operation='restore',status='ready',source_id='source',sha256='a'*64,finished_at=NOW-timedelta(hours=1),
        manifest={'status':'restored_isolated','groups':list(groups)})
    if bad=='stale_restore':job.finished_at=NOW-timedelta(days=2)
    if bad=='stale_snapshot':source.manifest['created_at']=(NOW-timedelta(days=2)).isoformat()
    if bad=='partial':job.manifest['groups']=['mailboxes']
    if bad=='old_schema':source.manifest['schema']='037_mobile_push'
    if bad=='sha':source.sha256='b'*64
    if bad=='not_ready':source.status='expired'
    if bad=='wrong_source':job.source_id='other'
    if bad=='not_isolated':job.manifest['status']='ready'
    if bad=='wrong_type':source.operation='backup'
    assert backup_evidence_valid(job,source,groups,NOW,schema)==(bad=='ok')


@pytest.fixture
def runtime(tmp_path, monkeypatch):
    monkeypatch.setattr('app.services.host_storage.retention_block', lambda cfg: None)
    Base=declarative_base()
    class Box(Base):
        __tablename__='mailboxes'
        id=Column(String(36),primary_key=True)
        active=Column(Boolean,nullable=False)
        email_address=Column(String); imap_host=Column(String); imap_port=Column(Integer)
        imap_security=Column(String); imap_username=Column(String); imap_folder=Column(String)
        uidvalidity=Column(String); next_uid=Column(Integer)
        initial_sync_completed_at=Column(DateTime(timezone=True)); last_sync_at=Column(DateTime(timezone=True)); last_error=Column(String)
    class Folder(Base):
        __tablename__='mailbox_folders'
        id=Column(String(36),primary_key=True); mailbox_id=Column(String(36)); enabled=Column(Boolean)
        remote_name=Column(String);uidvalidity=Column(String);next_uid=Column(Integer)
        initial_sync_completed_at=Column(DateTime(timezone=True));last_sync_at=Column(DateTime(timezone=True));last_error=Column(String)
    class Msg(Base):
        __tablename__='messages'
        id=Column(String(36),primary_key=True);mailbox_id=Column(String(36))
        uidvalidity=Column(String);imap_uid=Column(Integer);raw_path=Column(String);size_bytes=Column(Integer);eml_sha256=Column(String);received_at=Column(DateTime(timezone=True))
    class Loc(Base):
        __tablename__='message_imap_locations'
        id=Column(String(36),primary_key=True);message_id=Column(String(36));folder_id=Column(String(36));uidvalidity=Column(String);imap_uid=Column(Integer)
    tables=define_tables(Base.metadata)
    models=SimpleNamespace(Mailbox=Box,MailboxFolder=Folder,Message=Msg,MessageImapLocation=Loc,PROVIDER_TABLES=tables)
    engine=create_engine('sqlite+pysqlite:///'+str(tmp_path/'runtime.sqlite'));Base.metadata.create_all(engine)
    vault=tmp_path/'vault';vault.mkdir();storage=tmp_path/'mail';storage.mkdir()
    cfg=SimpleNamespace(provider_retention_enabled=True, max_message_bytes=1048576,storage_root=str(storage),backup_min_free_bytes=0)
    provider=Provider();provider.messages[7]=RAW
    events=[]
    class Runtime(ProviderRuntime):
        # Explicit test doubles only for PG lock, readiness, identity and actual
        # encrypted storage/connection. All journal, SQL selection and IMAP
        # primitive behavior is exercised on this isolated synthetic database.
        def postgres(self):return True
        def recovery(self,*,write=False,deletion=False):
            if write and not self.cfg.provider_retention_enabled:raise ProviderBlocked('ProviderRetentionDisabled')
            return vault,b'K'*32
        def _actor(self, actor_id,session_id=None):
            if actor_id!=ADMIN:raise ProviderBlocked('ProviderAuthorizationRequired')
            return actor_id
        def load(self,row):return RAW
        def event(self,row):events.append(row['state'])
        def connect(self,box):return provider
    with Session(engine) as db:
        box=Box(id=B,active=True,email_address='test@example.invalid',imap_host='example.invalid',imap_port=993,
            imap_security='ssl',imap_username='test',imap_folder='INBOX',uidvalidity='99',next_uid=10,initial_sync_completed_at=NOW,last_sync_at=NOW)
        other=Box(id=B2,active=True,email_address='other@example.invalid',imap_host='example.invalid',imap_port=993,
            imap_security='ssl',imap_username='other',imap_folder='INBOX',uidvalidity='99',next_uid=10,initial_sync_completed_at=NOW,last_sync_at=NOW)
        db.add_all([box,other,Msg(id=M,mailbox_id=B,uidvalidity='99',imap_uid=7,raw_path='fixture',size_bytes=len(RAW),eml_sha256=DIGEST,received_at=STAMP),
            Msg(id=M2,mailbox_id=B2,uidvalidity='99',imap_uid=7,raw_path='fixture',size_bytes=len(RAW),eml_sha256=DIGEST,received_at=STAMP),
            Folder(id=F,mailbox_id=B,enabled=True,remote_name='Sent',uidvalidity='99',next_uid=20,initial_sync_completed_at=NOW,last_sync_at=NOW),
            Folder(id=F2,mailbox_id=B,enabled=False,remote_name='Archive',uidvalidity='99',next_uid=20,initial_sync_completed_at=NOW,last_sync_at=NOW),
            Loc(id=str(uuid4()),message_id=M,folder_id=F,uidvalidity='99',imap_uid=15),Loc(id=str(uuid4()),message_id=M,folder_id=F2,uidvalidity='99',imap_uid=16)])
        db.commit()
        r=Runtime(db,models=models,cfg=cfg)
        # Real operation clock ensures recent journal.updated_at, while age
        # checks are separately tested against a fixed date.
        yield r,box,provider,events,models
    engine.dispose()


def enable(r, box, days=0):
    p=r.journal.configure(box.id,enabled=True,days=days,identity=fingerprint(box),actor_id=ADMIN,expected_generation=0)
    r.db.commit();return p


def test_runtime_candidates_only_local_synchronized_primary_and_enabled_mapped(runtime):
    r,box,p,events,models=runtime
    candidates=r.candidates(box,0)
    assert [(x['source_key'],x['uid']) for x in candidates]==[('primary',7),(F,15)]
    assert all(x['message_id']==M for x in candidates)
    assert r.candidates(box,0,limit=1)==candidates[:1]
    assert r.candidates(box,0,message_id=M2)==[]


def test_runtime_unfinished_or_errored_not_eligible(runtime):
    r,box,p,events,models=runtime
    box.initial_sync_completed_at=None
    f=r.db.get(models.MailboxFolder,F);f.last_error='broken';r.db.commit()
    assert r.candidates(box,0)==[]
    box.initial_sync_completed_at=NOW;box.last_sync_at=None;r.db.commit()
    assert r.candidates(box,0)==[]


def test_runtime_policy_default_off_and_master_gate(runtime):
    r,box,p,events,models=runtime
    assert r.tick(B) is None and writes(p)==[]
    enable(r,box);r.cfg.provider_retention_enabled=False
    assert r.tick(B) is None and writes(p)==[]
    plain=ProviderRuntime(r.db,models=models,cfg=r.cfg)
    assert plain.tick(B) is None and writes(p)==[]


def test_runtime_single_delete_and_restore_no_original_mutation(runtime):
    r,box,p,events,models=runtime;enable(r,box)
    result=r.tick(B)
    assert result['state']=='deleted' and 7 not in p.messages and 8 in p.messages
    assert r.db.get(models.Message,M).imap_uid==7
    assert events==['delete_queued','delete_attempted','deleted']
    queued=r.journal.transition(result,'restore_queued',actor_id=ADMIN,session_id=SESSION);r.db.commit()
    result=r.tick(B)
    assert result['state']=='restored' and p.messages[12]==RAW
    assert r.journal.restored(B,'primary',99,12)['message_id']==M
    assert r.db.get(models.Message,M).imap_uid==7
    assert all(x['source_key']!='primary' for x in r.candidates(box,0))


def test_runtime_uncertain_append_reconciled_before_ingestion(runtime):
    r,box,p,events,models=runtime;enable(r,box)
    result=r.tick(B)
    r.journal.transition(result,'restore_queued',actor_id=ADMIN,session_id=SESSION);r.db.commit()
    p.append_fail=True
    result=r.tick(B);assert result['state']=='append_uncertain'
    previous=writes(p)[:];assert r.tick(B) is None
    original=p.uid
    def uid(cmd,*args):
        if cmd=='SEARCH' and len(args)==7:return 'OK',[b'12']
        return original(cmd,*args)
    p.uid=uid
    assert r.tick(B,before_sync=True)['state']=='restored'
    assert writes(p)==previous


def test_runtime_identity_change_blocks_old_queue(runtime):
    r,box,p,events,models=runtime;policy=enable(r,box)
    row=r.queue_delete(box,policy,r.candidates(box,0,limit=1)[0],ADMIN)
    box.imap_host='changed.example.invalid';r.db.commit()
    result=r.tick(B)
    assert result['state']=='delete_blocked' and writes(p)==[]


def test_runtime_uidvalidity_change_blocks_new_deletion(runtime):
    r,box,p,events,models=runtime;enable(r,box)
    assert r.tick(B)['state']=='deleted'
    box.uidvalidity='100';msg=r.db.get(models.Message,M);msg.uidvalidity='100';r.db.commit()
    assert all(x['source_key']!='primary' for x in r.candidates(box,0))


def test_runtime_revoked_manual_request_never_writes(runtime):
    r,box,p,events,models=runtime;policy=enable(r,box)
    row=r.queue_delete(box,policy,r.candidates(box,0,limit=1)[0],str(uuid4()),SESSION)
    assert r.tick(B)['state']=='delete_blocked' and writes(p)==[]


def test_runtime_restored_uid_conflict_not_linked(runtime):
    r,box,p,events,models=runtime;enable(r,box)
    row=r.tick(B)
    r.db.add(models.Message(id=str(uuid4()),mailbox_id=B,uidvalidity='99',imap_uid=12,raw_path='other',size_bytes=len(RAW),eml_sha256=DIGEST,received_at=NOW));r.db.commit()
    with pytest.raises(ProviderBlocked,match='RestoredSourceChanged'):r.link(row,12)


def test_full_disk_at_final_write_never_marks_deleted(runtime, monkeypatch):
    r, box, provider, events, models = runtime
    enable(r, box)
    monkeypatch.setattr('app.services.host_storage.retention_block', lambda cfg: 'HostStorageFull')
    r.tick(B)
    assert 'delete_attempted' in events
    assert writes(provider) == []
    assert provider.messages[7] == RAW
