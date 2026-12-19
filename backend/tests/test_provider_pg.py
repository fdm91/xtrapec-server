"""Real PostgreSQL/TLS journal, independent clone and mailbox-lock test.

Only the disposable private native candidate lab may supply these URLs.
No IMAP connection, live account, or production database is used.
"""
import base64
import os
from datetime import datetime, timezone
from uuid import uuid4
import pytest
from sqlalchemy import create_engine, select, text, delete
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.config import get_settings
from app.models import (InstallationMode, Mailbox, Message, MailboxFolder, MessageImapLocation,
                        MessageLabel, MailboxGrant, PecReceipt, AuditEvent)
from app.routes import imap_folders as mapping
from app.schemas import FolderMappingIn
from app.services.folder_mapping import configure_folders
from app.services.auditing import audit
from test_imap_sources_030b13 import Imap, req
from app.services import worker_guard
from app.services.provider_journal import Journal, fingerprint
from app.models import PROVIDER_TABLES
from app.routes.provider_retention import _mailbox
from app.services.backup_format import GROUPS, SCHEMA, create_archive
from app.services.backup_restore import validate_target, restore_into
from app.services.storage import StoredFile, write_encrypted
from app.services.provider_imap import RemoteProof
from test_completion_030b23 import data
from hashlib import sha256

SOURCE=os.environ.get('XTRAPEC_PROVIDER_PG_SOURCE')
TARGET=os.environ.get('XTRAPEC_PROVIDER_PG_TARGET')
pytestmark=pytest.mark.skipif(not SOURCE or not TARGET,reason='Explicit isolated provider PostgreSQL clone URLs not provided')


def isolated(url, expected):
    value=make_url(url)
    assert value.drivername=='postgresql+psycopg'
    assert value.host=='qa-pg' and value.database==expected and value.username=='qa'
    assert value.query.get('sslmode')=='verify-full' and value.query.get('sslrootcert')=='/tls/ca.crt'
    engine=create_engine(value,hide_parameters=True)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT current_database(),current_user,(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),(SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user)")).one()==(expected,'qa',True,False)
        assert conn.scalar(text('SELECT version_num FROM alembic_version'))==SCHEMA
        assert conn.scalar(text('SELECT count(*) FROM users'))==0
        assert conn.scalar(text('SELECT count(*) FROM mailboxes'))==0
        assert conn.scalar(text('SELECT count(*) FROM provider_retention_locations'))==0
        assert conn.scalar(text('SELECT mode FROM installation_mode WHERE id=1'))=='pending'
    return engine


def test_pg_provider_journal_lock_and_full_restore(tmp_path,monkeypatch):
    cfg=get_settings()
    root=tmp_path/'source-mail';root.mkdir()
    spool=tmp_path/'spool';spool.mkdir()
    dest=tmp_path/'restore-mail';dest.mkdir()
    key=tmp_path/'recovery-key';key.write_bytes(base64.urlsafe_b64encode(b'R'*32));key.chmod(0o600)
    for k,v in {'database_mode':'integrated','database_url':SOURCE,'app_encryption_key':base64.urlsafe_b64encode(b'A'*32).decode(),
                'backup_key_file':str(key),'storage_root':str(root),'backup_root':str(spool),
                'backup_min_free_bytes':1048576,'backup_max_bytes':64*1024*1024}.items():
        monkeypatch.setattr(cfg,k,v)
    src=isolated(SOURCE,'provider_source')
    dst=isolated(TARGET,'provider_restore')
    try:
        # Provision both isolation markers only in the dedicated clone.
        marker=str(uuid4())
        (dest/'.xtrapec-isolated-restore').write_text(marker)
        with dst.begin() as conn:
            conn.execute(text('CREATE TABLE xtrapec_restore_target (marker varchar(36) NOT NULL)'))
            conn.execute(text('INSERT INTO xtrapec_restore_target (marker) VALUES (:marker)'),{'marker':marker})
        with Session(src,expire_on_commit=False) as db:
            db.get(InstallationMode,1).mode='enterprise';db.commit()
            admin,operator,box=data(db)
            stamp=datetime.now(timezone.utc)
            box.uidvalidity='99';box.next_uid=10;box.initial_sync_completed_at=box.last_sync_at=stamp
            db.commit()
            j=Journal(db,PROVIDER_TABLES)
            p=j.configure(box.id,enabled=True,days=0,identity=fingerprint(box),actor_id=admin.id,expected_generation=0)
            rows={}; originals={}
            for uid in (1,2,3,4):
                raw=('From: fixture@example.invalid\r\nSubject: synthetic '+str(uid)+'\r\n\r\nPEC\r\n').encode()
                relative=f'{box.id}/99/{uid}.eml';write_encrypted(root,relative,raw)
                digest=sha256(raw).hexdigest()
                msg=Message(mailbox_id=box.id,uidvalidity='99',imap_uid=uid,raw_path=relative,size_bytes=len(raw),
                            eml_sha256=digest,received_at=stamp,subject='synthetic')
                db.add(msg);db.flush()
                row=j.queue(mailbox_id=box.id,message_id=msg.id,source_key='primary',folder=box.imap_folder,
                            identity=fingerprint(box),validity=99,uid=uid,size=len(raw),digest=digest,
                            generation=p['generation'],actor_id=admin.id)
                rows[uid]=row['id'];originals[uid]=(msg.id,relative,raw,RemoteProof(99,uid,len(raw),stamp,(),digest))
            # Queue all positions before introducing an unresolved write.
            for uid in (2,3,4):
                row=j.entry(box.id,rows[uid]);row=j.transition(row,'delete_attempted',proof=originals[uid][3])
                row=j.transition(row,'deleted')
                row=j.transition(row,'restore_queued',actor_id=admin.id,session_id=str(uuid4()))
                if uid in (3,4):row=j.transition(row,'append_attempted',append_uidnext=20)
                if uid==4:row=j.transition(row,'restored',restored_uid=21)
            folder=configure_folders(db,box.id,[FolderMappingIn(remote_name='Sent',kind='inbound')])[0]
            folder.uidvalidity='110';folder.next_uid=9
            raw=b'From: fixture@example.invalid\r\nSubject: mapping restore\r\n\nBody\r\n'
            path=f'{box.id}/110/8.eml';write_encrypted(root,path,raw)
            digest=sha256(raw).hexdigest()
            msg=Message(mailbox_id=box.id,direction='inbound',workflow_state='unmanaged',raw_path=path,eml_sha256=digest,size_bytes=len(raw))
            db.add(msg);db.flush()
            loc=MessageImapLocation(message_id=msg.id,folder_id=folder.id,uidvalidity='110',imap_uid=8)
            label=MessageLabel(message_id=msg.id,label_id=folder.label_id)
            db.add_all([loc,label]);db.flush()
            event=audit(db,'message.folder_ingested',admin,mailbox_id=box.id,message_id=msg.id)
            receipt=PecReceipt(receipt_message_id=originals[2][0],outbound_message_id=originals[1][0],receipt_type='accettazione')
            db.add(receipt);db.flush()
            grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==operator.id,MailboxGrant.mailbox_id==box.id))
            mapping_ids=(folder.id,msg.id,loc.id,label.id,event.id,receipt.id,grant.id,admin.id)
            original_label=folder.label_id
            db.commit();box_id=box.id
        # The API transaction lock must conflict with the pinned worker lock,
        # including after a worker commit on the same physical connection.
        monkeypatch.setattr(worker_guard,'engine',src)
        with worker_guard.mailbox_session(box_id) as held:
            assert held is not None
            held.scalar(text('SELECT 1'));held.commit()
            with Session(src) as db:
                with pytest.raises(HTTPException) as exc:_mailbox(db,box_id,serialize=True)
                assert exc.value.status_code==409
        with Session(src) as db:
            assert _mailbox(db,box_id,serialize=True).id==box_id
            db.rollback()
        # Existing FK protection prevents purge of any tracked local PEC.
        with Session(src) as db:
            with pytest.raises(IntegrityError):
                db.execute(delete(Message).where(Message.id==originals[3][0]));db.commit()
            db.rollback()
        archive=spool/'provider.xpb'
        manifest=create_archive(src,root,archive,list(GROUPS),spool)
        assert manifest['schema']==SCHEMA and manifest['tables']['provider_retention_locations']['count']==4
        folder_id,msg_id,loc_id,label_id,event_id,receipt_id,grant_id,admin_id=mapping_ids
        from app.models import User
        monkeypatch.setattr(mapping,'imap_connect',lambda box: Imap())
        with Session(src) as db:
            admin=db.get(User,admin_id)
            preview=mapping.mapping_preview(box_id,folder_id,'sent',admin,db)
            assert preview['eligible_messages']==1 and preview['confirmation']
            assert mapping.mapping_apply(box_id,folder_id,mapping.MappingApply(target='sent',confirmation=preview['confirmation']),req(),admin,db)['changed']==1
            assert db.get(Message,msg_id).direction=='outbound'
            assert db.get(MailboxFolder,folder_id).kind=='sent'
            assert StoredFile(root,path).read_bytes()==raw
        qualified,clone_root=validate_target(TARGET,dest)
        try:
            report=restore_into(qualified,archive,clone_root,spool,list(GROUPS))
        finally:qualified.dispose()
        assert report['status']=='restored_isolated'
        with Session(dst) as db:
            restored=db.get(Message,msg_id)
            assert (restored.direction,restored.workflow_state,restored.delivery_status)==('inbound','unmanaged',None)
            assert (restored.raw_path,restored.eml_sha256,restored.size_bytes)==(path,digest,len(raw))
            assert StoredFile(dest,path).read_bytes()==raw
            folder=db.get(MailboxFolder,folder_id)
            assert (folder.kind,folder.uidvalidity,folder.next_uid,folder.label_id)==('inbound','110',9,original_label)
            loc=db.get(MessageImapLocation,loc_id)
            assert (loc.message_id,loc.folder_id,loc.uidvalidity,loc.imap_uid)==(msg_id,folder_id,'110',8)
            assert db.get(MessageLabel,label_id).label_id==original_label
            assert db.get(AuditEvent,event_id).action=='message.folder_ingested'
            assert db.scalar(select(AuditEvent.id).where(AuditEvent.message_id==msg_id,AuditEvent.action=='message.mapping_corrected')) is None
            grant=db.get(MailboxGrant,grant_id)
            assert grant.can_read and grant.can_send and grant.can_manage
            receipt=db.get(PecReceipt,receipt_id)
            assert (receipt.receipt_message_id,receipt.outbound_message_id)==(originals[2][0],originals[1][0])
            j=Journal(db,PROVIDER_TABLES)
            assert not db.get(Mailbox,box_id).active
            assert not j.policy(box_id)['enabled'] and j.policy(box_id)['generation']==2
            for uid,expected in [(1,'delete_cancelled'),(2,'deleted'),(3,'append_uncertain'),(4,'restored')]:
                row=j.entry(box_id,rows[uid])
                assert row['state']==expected and row['session_id'] is None
                assert StoredFile(dest,originals[uid][1]).read_bytes()==originals[uid][2]
            assert j.restored(box_id,'primary',99,21)['message_id']==originals[4][0]
        with Session(src) as db:
            j=Journal(db,PROVIDER_TABLES)
            assert j.policy(box_id)['enabled'] and db.get(Mailbox,box_id).active
            assert [j.entry(box_id,rows[u])['state'] for u in (1,2,3,4)]==['delete_queued','restore_queued','append_attempted','restored']
    finally:
        dst.dispose();src.dispose()
