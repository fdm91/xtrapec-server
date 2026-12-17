"""Synthetic backups only. Real remote providers and PG clone remain integration gates."""
import hashlib, json, base64, tempfile, os
from pathlib import Path
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from sqlalchemy import create_engine, select, text, event, func
from sqlalchemy.orm import Session,sessionmaker
from cryptography.exceptions import InvalidTag
from app.config import get_settings
from app.database import Base
from app.models import User, Message, Mailbox, MailboxGrant, BackupJob, BackupPlan, BackupRemote, SystemMailSettings, Notification, EmailOutbox, AuditEvent, Session as LoginSession
from app.services import backup_jobs as jobs, backup_targets as targets
from app.services.backup_format import GROUPS, CONFIG_GROUPS, create_archive, extract_verified, digest, safe_relative, recovery_key
from app.services.backup_restore import restore_into
from app.services.backup_remote_config import parse_remote,encode,decode
from app.services.auditing import audit
from app.routes.notifications import list_notifications
from app.routes import backups
from test_completion_030b23 import data,request
from fastapi import HTTPException


def new_db(path):
    e=create_engine('sqlite:///'+str(path))
    @event.listens_for(e,'connect')
    def fk(conn,_):conn.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(e)
    with e.begin() as c:c.exec_driver_sql('CREATE TABLE alembic_version (version_num varchar(32) NOT NULL)');c.exec_driver_sql("INSERT INTO alembic_version VALUES ('040_discussion_reads')")
    return e


@pytest.fixture
def env(tmp_path,monkeypatch):
    cfg=get_settings();key=tmp_path/'key';key.write_bytes(base64.urlsafe_b64encode(b'z'*32));spool=tmp_path/'spool';spool.mkdir();mail=tmp_path/'mail';mail.mkdir();remote=tmp_path/'remote';remote.mkdir();rc=tmp_path/'rclone.conf'
    for name,value in {'backup_enabled':True,'backup_key_file':str(key),'backup_root':str(spool),'storage_root':str(mail),'backup_mount_root':str(remote),'backup_rclone_config':str(rc),'backup_max_bytes':50*1024*1024,'backup_min_free_bytes':1024*1024,'app_encryption_key':base64.urlsafe_b64encode(b'a'*32).decode()}.items():monkeypatch.setattr(cfg,name,value)
    engine=new_db(tmp_path/'source.sqlite');factory=sessionmaker(engine,expire_on_commit=False);monkeypatch.setattr(jobs,'engine',engine);monkeypatch.setattr(jobs,'SessionLocal',factory)
    import app.database as database
    monkeypatch.setattr(database,'SessionLocal',factory)
    with factory() as db:
        admin,user,box=data(db);box.next_uid=123;box.uidvalidity='9';raw=b'From: sender@example.test\r\nSubject: secret synthetic message\r\n\r\nBody\r\n';relative=f'{box.id}/9/122.eml';path=mail/relative;path.parent.mkdir(parents=True);__import__('app.services.storage',fromlist=['write_encrypted']).write_encrypted(mail,relative,raw)
        msg=Message(mailbox_id=box.id,uidvalidity='9',imap_uid=122,subject='secret synthetic message',raw_path=relative,eml_sha256=hashlib.sha256(raw).hexdigest(),size_bytes=len(raw),direction='outbound',delivery_status='sending')
        db.add(msg);db.flush();audit(db,'message.read',admin,mailbox_id=box.id,message_id=msg.id);db.commit()
        ids=(admin.id,user.id,box.id,msg.id);yield SimpleNamespace(engine=engine,db=db,factory=factory,tmp=tmp_path,spool=spool,mail=mail,remote=remote,rc=rc,ids=ids,relative=relative,raw=raw)
    engine.dispose()


def make_archive(env,groups):
    path=env.tmp/('archive-'+str(len(groups))+'-'+os.urandom(3).hex()+'.xpb');manifest=create_archive(env.engine,env.mail,path,groups,env.spool);return path,manifest


def test_selected_configuration_no_mail_and_tamper(env):
    archive,m=make_archive(env,['identities','permissions']);assert set(m['tables'])==set(GROUPS['identities']+GROUPS['permissions']);assert not m['files']
    assert b'secret synthetic message' not in archive.read_bytes()
    with tempfile.TemporaryDirectory(dir=env.spool) as t:
        verified,payload=extract_verified(archive,Path(t));assert verified==m;assert not (payload/'tables/messages.jsonl').exists()
    raw=bytearray(archive.read_bytes());raw[-3]^=1;archive.write_bytes(raw)
    with tempfile.TemporaryDirectory(dir=env.spool) as t:
        with pytest.raises(InvalidTag):extract_verified(archive,Path(t))


def test_full_restore_and_no_replay(env):
    archive,m=make_archive(env,list(GROUPS));assert m['files'][env.relative]['sha256']==hashlib.sha256(env.raw).hexdigest()
    dst=new_db(env.tmp/'recovery.sqlite');root=env.tmp/'recovery_mail'
    report=restore_into(dst,archive,root,env.spool);assert report['status']=='restored_isolated';assert __import__('app.services.storage',fromlist=['StoredFile']).StoredFile(root,env.relative).read_bytes()==env.raw
    with Session(dst) as db:
        assert db.get(Mailbox,env.ids[2]).next_uid==123;assert not db.get(Mailbox,env.ids[2]).active
        assert db.get(Message,env.ids[3]).delivery_status=='unknown';assert db.scalar(select(func.count()).select_from(MailboxGrant))==1
        assert db.scalar(select(func.count()).select_from(AuditEvent))==1
        assert db.scalar(select(func.count()).select_from(LoginSession))==0
    dst.dispose()


def test_config_restore_preserves_existing_cursor(env):
    archive,_=make_archive(env,list(CONFIG_GROUPS));dst=new_db(env.tmp/'config.sqlite');root=env.tmp/'config_mail'
    restore_into(dst,archive,root,env.spool)
    with Session(dst) as db:
        box=db.get(Mailbox,env.ids[2]);assert box.next_uid==1;box.next_uid=999;db.commit()
    restore_into(dst,archive,root,env.spool,['mailboxes'])
    with Session(dst) as db:assert db.get(Mailbox,env.ids[2]).next_uid==999
    dst.dispose()


def test_missing_dependencies_or_eml_rolls_back(env):
    archive,_=make_archive(env,['messages']);dst=new_db(env.tmp/'incompatible.sqlite');root=env.tmp/'incompatible_mail'
    with pytest.raises(Exception):restore_into(dst,archive,root,env.spool)
    with Session(dst) as db:assert db.scalar(select(func.count()).select_from(Message))==0
    dst.dispose()
    (env.mail/env.relative).write_bytes(b'tampered')
    with pytest.raises(ValueError,match='BackupFileMismatch'):make_archive(env,['eml'])


def test_plan_policy_and_schedule(env):
    with pytest.raises(ValueError):jobs.PlanIn(name='x',groups=['messages'],destination='local')
    with pytest.raises(ValueError):jobs.PlanIn(name='x',groups=['admin'],retention_days=8)
    with pytest.raises(ValueError):jobs.PlanIn(name='x',groups=['admin'],destination='download',scheduled=True)
    with pytest.raises(ValueError):jobs.PlanIn(name='x',groups=['admin'],timezone='Not/Zone')
    plan=BackupPlan(name='cfg',settings=jobs.PlanIn(name='cfg',groups=['admin'],scheduled=True,hour='03:00').model_dump());now=datetime(2026,10,25,5,tzinfo=timezone.utc)
    assert jobs.due(plan,now);plan.last_scheduled_date='2026-10-25';assert not jobs.due(plan,now)
    assert jobs.PlanIn(name='remote',groups=['messages'],destination='s3',remote='s3',path='bucket/dedicated',retention_days=None).retention_days is None
    for name in ('../bad','/etc','a/../b','a//b','.'):
        with pytest.raises(ValueError):safe_relative(name)


def test_local_job_stage_and_expiry(env):
    plan=BackupPlan(name='config',settings=jobs.prepare_settings(jobs.PlanIn(name='config',groups=['appearance','identities'])));env.db.add(plan);env.db.flush();row=jobs.queue(env.db,plan);env.db.commit();jobs.process_job(env.db,row)
    assert row.status=='ready' and targets.local_file(row.id).is_file();assert row.sha256==digest(targets.local_file(row.id))
    staged=BackupJob(plan_id=plan.id,settings=row.settings,operation='stage',source_id=row.id,status='pending');env.db.add(staged);env.db.commit();jobs.process_job(env.db,staged);assert staged.status=='ready' and staged.manifest['groups']==['identities','appearance']
    now=datetime.now(timezone.utc);row.finished_at=now-timedelta(days=8);staged.finished_at=now-timedelta(days=2);env.db.commit();jobs.cleanup(env.db,now)
    assert row.status=='expired' and staged.status=='expired' and not targets.local_file(row.id).exists() and not targets.local_file(staged.id).exists()


def test_mount_marker_and_readback(env):
    p=env.remote/'dedicated';p.mkdir();plan={'destination':'mount','remote':'site-one','path':'dedicated'}
    with pytest.raises(ValueError):targets.mount_target(plan)
    (env.remote/'.xtrapec-backup-target').write_text('site-one');assert targets.mount_target(plan)==p;targets.test_target(plan);assert not list(p.iterdir())


@pytest.mark.parametrize('kind,options',[('s3',{'type':'s3','provider':'Other','endpoint':'https://s3.test'}),('gdrive',{'type':'drive','root_folder_id':'folder'}),('sharepoint',{'type':'onedrive','drive_type':'documentLibrary','drive_id':'library','root_folder_id':'folder'}),('sftp',{'type':'sftp','host':'sftp.test','known_hosts_file':'{hostfile}','shell_type':'none'})])
def test_remote_adapter_copy_readback_and_scoped_delete(env,kind,options,monkeypatch):
    host=env.tmp/'known_hosts';host.write_text('synthetic');options={k:v.replace('{hostfile}',str(host)) for k,v in options.items()}
    import configparser,shutil,uuid
    parser=configparser.RawConfigParser();parser['target']=options
    with env.rc.open('w') as f:parser.write(f)
    storage={};calls=[]
    def fake(plan,*args,**kwargs):
        calls.append(args)
        if args[0]=='copyto':
            if args[1].startswith('target:'):Path(args[2]).write_bytes(storage[args[1]])
            else:storage[args[2]]=Path(args[1]).read_bytes()
        elif args[0]=='deletefile':del storage[args[1]]
    monkeypatch.setattr(targets,'rclone',fake);plan={'destination':kind,'remote':'target','path':'dedicated'};targets.test_target(plan)
    assert not storage and calls[-1][0]=='deletefile' and calls[-1][1].startswith('target:dedicated/xtrapec-')


def test_remote_credentials_encrypted_and_strict(env):
    alias,kind,opts=parse_remote({'alias':'cloud','kind':'s3','fields':{'provider':'Other','region':'eu','endpoint':'https://s3.test','access_key_id':'id','secret_access_key':'synthetic-secret'}})
    encoded=encode(opts);assert 'synthetic-secret' not in encoded and decode(encoded)==opts
    env.db.add(BackupRemote(alias=alias,kind=kind,encrypted_options=encoded));env.db.commit();assert targets.remote_specs()['cloud']=='s3'
    with pytest.raises(ValueError):parse_remote({'alias':'x','kind':'s3','fields':{'provider':'Other','region':'eu','endpoint':'http://s3.test','access_key_id':'id','secret_access_key':'secret'}})
    with pytest.raises(ValueError):parse_remote({'alias':'x','kind':'gdrive','fields':{'token':'{}','root_folder_id':'x'}})


def test_failure_notifies_only_active_admin_and_email(env):
    env.db.add(SystemMailSettings(id=1,enabled=True,from_address='system@example.test',host='smtp.example.test'));env.db.commit()
    row=BackupJob(settings={'name':'broken','groups':['admin'],'destination':'local'},automatic=True,status='running');env.db.add(row);env.db.flush();jobs.finish(env.db,row,'failed','Synthetic')
    admin=env.db.get(User,env.ids[0]);user=env.db.get(User,env.ids[1]);assert list_notifications(admin,env.db)['total']==1;assert list_notifications(user,env.db)['total']==0
    assert env.db.scalar(select(EmailOutbox).where(EmailOutbox.kind=='backup_failure')).user_id==admin.id
    admin.role='operator';env.db.commit();assert list_notifications(admin,env.db)['total']==0


def test_recent_strong_auth_required(env):
    r=request();r.state.session=SimpleNamespace(created_at=datetime.now(timezone.utc)-timedelta(minutes=11),mfa_methods=['totp'])
    with pytest.raises(HTTPException) as err:backups.fresh(r)
    assert err.value.status_code==403
    r.state.session.created_at=datetime.now(timezone.utc);backups.fresh(r)


def test_beta29_portable_archive_readable_on_025(env,monkeypatch):
    from app.services import backup_format
    from app.models import StorageAlertState
    with env.engine.begin() as c:c.execute(text("UPDATE alembic_version SET version_num='023_backups'"))
    serialize=backup_format.serialize_snapshot
    def legacy_snapshot(connection,root,work,groups,max_bytes):
        import json
        manifest=serialize(connection,root,work,groups,max_bytes)
        # Reproduce legacy JSONL column sets, not just the manifest label.
        for name,record in manifest['tables'].items():
            file=work/'tables'/f'{name}.jsonl'
            rows=[json.loads(line) for line in file.read_text().splitlines()]
            for row in rows:
                for field in backup_format.legacy_defaults(name,'024_storage_monitor'):row.pop(field)
            file.write_text(''.join(json.dumps(row)+'\n' for row in rows))
            record.update(sha256=digest(file),size=file.stat().st_size)
        for name in ('mail_signatures','signature_bindings','signature_audiences','password_policy','pst_import_archives','pst_import_items','provider_retention_policies','provider_retention_locations','message_comments','message_comment_reads'):
            if name in manifest['tables']:
                (work/f'tables/{name}.jsonl').unlink();manifest['tables'].pop(name)
        backup_format.dump_json(work/'manifest.json',manifest)
        return manifest
    with monkeypatch.context() as patch:
        patch.setattr(backup_format,'SCHEMA','023_backups')
        patch.setattr(backup_format,'serialize_snapshot',legacy_snapshot)
        archive,m=make_archive(env,list(GROUPS))
    assert m['schema']=='023_backups' and 'storage_alert_state' not in m['tables']
    dst=new_db(env.tmp/'legacy_recovery.sqlite');root=env.tmp/'legacy_recovery_mail'
    with Session(dst) as db:
        db.add(StorageAlertState(filesystem_key='host',severity='critical',sample_at=datetime.now(timezone.utc)));db.commit()
    report=restore_into(dst,archive,root,env.spool)
    assert report['status']=='restored_isolated' and __import__('app.services.storage',fromlist=['StoredFile']).StoredFile(root,env.relative).read_bytes()==env.raw
    with Session(dst) as db:
        assert db.get(Mailbox,env.ids[2]).next_uid==123
        assert db.scalar(select(func.count()).select_from(StorageAlertState))==0
    dst.dispose()
