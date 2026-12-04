"""Beta.13 provider mocks / SQLite: no production IMAP, SMTP or credentials."""
from unittest.mock import Mock
import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxFolder, MailboxArchive, MailboxArchiveFolder,
                        Message, MessageImapLocation, MessageArchiveLocation, MessageLabel, Label)
from app.schemas import MailboxIn, FolderMappingIn, MailboxArchiveIn, MailboxArchiveUpdate
from app.routes.imap_archive import configure_archive, archive_settings, update_archive, add_archive_folder
from app.routes.mailboxes import create_mailbox
from app.services.imap_quota import quota_from_connection
from app.services.imap_discovery import parse_list_line, discover_folders
from app.services.folder_mapping import configure_folders
from app.services.imap_extra import sync_folder, sync_external_archive
from app.serializers import message_out


class Imap:
    def __init__(self, raw=None, validity='110'):
        self.validity=validity
        self.raw=raw or (b'From: supplier@example.net\r\nTo: company@pec.it\r\n'
                  b'Subject: PEC cartella\r\nMessage-ID: <folder-unique@example.net>\r\n'
                  b'Date: Tue, 24 Nov 2026 12:00:00 +0100\r\n\r\nBody')
        self.selects=[]
    def select(self, name, readonly=False):
        assert readonly is True
        self.selects.append(name)
        return 'OK',[b'1 EXISTS']
    def response(self,name):
        return 'OK',[str(self.validity if name=='UIDVALIDITY' else 2).encode()]
    def uid(self,cmd,*args):
        if cmd=='search':
            start=int(args[-1].split(':')[0])
            return 'OK',[b'1' if start<=1 else b'']
        if 'RFC822.SIZE' in args[-1]:
            return 'OK',[b'1 (RFC822.SIZE '+str(len(self.raw)).encode()+b' INTERNALDATE "24-Nov-2026 12:00:00 +0100")']
        return 'OK',[(b'1 BODY[]',self.raw),b')']
    def list(self):
        return 'OK',[b'(\\HasNoChildren) "/" "INBOX"',
                     b'(\\HasNoChildren \\Sent) "/" "Sent"',
                     b'(\\HasNoChildren) "/" "Clienti/PEC"',
                     b'(\\NoSelect) "/" "Containers"',
                     b'(\\Trash) "/" "Cestino"']
    def logout(self):
        pass

@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine, expire_on_commit=False)()
    admin=User(username='owner13',email='owner13@example.org',role='admin',is_owner=True,password_hash='x')
    box=Mailbox(name='PEC source', email_address='source@pec.it',imap_host='imap.invalid',
        imap_username='source@pec.it',imap_password_encrypted='x',imap_folder='INBOX',
        smtp_host='smtp.invalid',smtp_username='source@pec.it',smtp_password_encrypted='x',
        initial_sync_policy='none')
    db.add_all([admin,box]);db.commit()
    try:yield db,admin,box
    finally:db.close();engine.dispose()


def req():
    return Request({'type':'http','method':'POST','path':'/api/v1/mailboxes',
          'headers':[],'client':('127.0.0.1',54321),'scheme':'https','server':('test',443)})


def test_quota_reads_separate_untagged_response():
    conn=Mock()
    conn.getquotaroot.return_value=('OK',[b'INBOX ""'])
    conn.response.return_value=('QUOTA',[b'"" (STORAGE 218000 2097152)'])
    assert quota_from_connection(conn,'INBOX')=={
       'used_kib':218000,'limit_kib':2097152,'percent':round(218000*100/2097152,2)}


def test_quota_getquota_fallback_and_absence_not_zero():
    c=Mock();c.getquotaroot.return_value=('OK',[b'INBOX "User Quota"']);c.response.return_value=('QUOTA',[None]);c.getquota.return_value=('OK',[b'"User Quota" (STORAGE 1024 2048)'])
    assert quota_from_connection(c,'INBOX')['percent']==50
    c.getquota.return_value=('NO',[b'Not available'])
    assert quota_from_connection(c,'INBOX') is None


def test_imap_folder_listing_roles_and_no_select():
    folders=discover_folders(Imap())
    assert len(folders)==4
    assert {x['remote_name']:x['suggested_role'] for x in folders} == {
        'INBOX':'primary','Sent':'sent','Clienti/PEC':'inbound','Cestino':'skip'}
    assert parse_list_line(b'(\\Sent) "/" "Sent Items"')['suggested_role']=='sent'
    assert parse_list_line(b'(\\NoSelect) "/" "Unselectable"') is None


def test_main_folder_mapping_uses_label_and_independent_uid(env,monkeypatch):
    db,admin,box=env
    import app.services.imap_extra as extra
    monkeypatch.setattr(extra,'store_eml',lambda *args:'/tmp/pec13.eml')
    folder=configure_folders(db,box.id,[FolderMappingIn(remote_name='Clienti/PEC',kind='inbound')],policy='none')[0]
    db.commit()
    assert folder.label_id is not None
    assert db.get(Label,folder.label_id).name=='PEC'
    assert sync_folder(db,Imap(),box,folder)[0]==1
    msg=next((m for m in db.scalars(select(Message)) if m.subject=='PEC cartella'),None)
    assert msg.direction=='inbound' and msg.created_by_id is None
    assert db.scalar(select(MessageLabel).where(MessageLabel.message_id==msg.id,
                    MessageLabel.label_id==folder.label_id)) is not None
    assert box.next_uid==1 and box.uidvalidity is None
    assert db.scalar(select(MessageImapLocation).where(MessageImapLocation.folder_id==folder.id))


def test_sent_provider_import_no_operator_or_workflow(env,monkeypatch):
    db,admin,box=env
    import app.services.imap_extra as extra
    monkeypatch.setattr(extra,'store_eml',lambda *args:'/tmp/sent13.eml')
    folder=configure_folders(db,box.id,[FolderMappingIn(remote_name='Sent',kind='sent')])[0]
    db.commit()
    assert folder.label_id is None  # Sent never gets an incoming workflow label.
    assert sync_folder(db,Imap(),box,folder)[0]==1
    msg=db.scalar(select(Message).where(Message.direction=='outbound'))
    assert msg.workflow_state=='not_applicable'
    assert msg.created_by_id is None
    assert message_out(msg)['workflow_state'] is None
    assert message_out(msg)['sender_attribution']=='provider_legacy'
    # Legacy sent remains unknown even if folder re-synchronizes.
    assert sync_folder(db,Imap(),box,folder)[0]==0


def test_external_archive_account_separate_cursor_and_no_smtp(env,monkeypatch):
    db,admin,box=env
    import app.services.imap_extra as extra
    archive=MailboxArchive(mailbox_id=box.id,imap_host='imaps.archivio.pec.it',
        imap_username='account_pec.it@archivio.pec.it',imap_password_encrypted='cipher',enabled=True)
    db.add(archive);db.flush()
    folder=configure_folders(db,box.id,[FolderMappingIn(remote_name='2026/11/Certificati',kind='inbound')],archive=True)[0]
    db.commit()
    assert folder.initial_sync_policy=='all'
    fake=Imap(validity='888')
    monkeypatch.setattr(extra,'imap_connect_archive',lambda row:fake)
    monkeypatch.setattr(extra,'store_eml',lambda *a:'/tmp/archive13.eml')
    assert sync_external_archive(db,box)==1
    msg=next((m for m in db.scalars(select(Message)) if m.subject=='PEC cartella'),None)
    assert msg.direction=='inbound' and msg.created_by_id is None
    assert folder.next_uid==2 and box.next_uid==1
    assert db.scalar(select(MessageArchiveLocation).where(MessageArchiveLocation.folder_id==folder.id))
    assert archive.last_error is None and fake.selects==['2026/11/Certificati']
    assert sync_external_archive(db,box)==0


def test_external_archive_reuses_exact_sent_message_and_preserves_creator(env,monkeypatch):
    import hashlib
    db,admin,box=env
    import app.services.imap_extra as extra
    raw=Imap().raw
    original=Message(mailbox_id=box.id,direction='outbound',subject='PEC cartella',
        eml_sha256=hashlib.sha256(raw).hexdigest(),created_by_id=admin.id,delivery_status='submitted')
    db.add(original)
    archive=MailboxArchive(mailbox_id=box.id,imap_host='imaps.archivio.pec.it',
         imap_username='archivio@example.net',imap_password_encrypted='cipher',enabled=True)
    db.add(archive);db.flush()
    folder=configure_folders(db,box.id,[FolderMappingIn(remote_name='2026/Sent',kind='sent')],archive=True)[0]
    db.commit()
    monkeypatch.setattr(extra,'imap_connect_archive',lambda row:Imap(raw=raw))
    monkeypatch.setattr(extra,'store_eml',lambda *a:'/tmp/archive-sent13.eml')
    assert sync_external_archive(db,box)==0
    assert original.created_by_id==admin.id and original.delivery_status=='submitted'
    assert db.scalar(select(MessageArchiveLocation).where(MessageArchiveLocation.folder_id==folder.id))
    assert folder.label_id is None  # Sent is not a received-mail label.


def test_archive_safe_api_and_uid_identity_protection(env):
    db,admin,box=env
    from unittest.mock import patch
    with patch('app.routes.imap_archive.encrypt_secret',return_value='ENCRYPTED'):
        result=configure_archive(box.id,MailboxArchiveIn(imap_host='imaps.archivio.pec.it',
            imap_username='account_pec.it@archivio.pec.it',imap_password='verysecret',enabled=True,
            folder_mappings=[FolderMappingIn(remote_name='INBOX',kind='inbound')]),req(),admin,db)
    assert result['configured'] is True
    assert result['folders'][0]['kind']=='inbound'
    assert 'password' not in str(result).lower()
    assert db.get(MailboxArchive,box.id).imap_password_encrypted=='ENCRYPTED'
    with pytest.raises(HTTPException) as err:
        configure_archive(box.id,MailboxArchiveIn(imap_host='changed.invalid',
            imap_username='other',imap_password='secret',enabled=True,
            folder_mappings=[]),req(),admin,db)
    assert err.value.status_code==409
    # One row per mailbox: the config is not duplicated.
    assert len(db.scalars(select(MailboxArchive)).all())==1


def test_archive_changes_blocked_after_first_snapshot(env):
    db,admin,box=env
    row=MailboxArchive(mailbox_id=box.id,imap_host='archive.invalid',imap_username='old',
        imap_password_encrypted='secret',enabled=False)
    db.add(row);db.flush()
    folder=MailboxArchiveFolder(mailbox_id=box.id,remote_name='INBOX',kind='inbound',
                                initial_snapshot_uidvalidity='55')
    db.add(folder);db.commit()
    with pytest.raises(HTTPException) as err:
        update_archive(box.id,MailboxArchiveUpdate(imap_username='new'),req(),admin,db)
    assert err.value.status_code==409
    assert row.imap_username=='old'


def test_mailbox_create_mappings_atomic(env):
    db,admin,box=env
    from unittest.mock import patch
    data=MailboxIn(name='New',email_address='new@pec.it',imap_host='imap.invalid',
        imap_username='new@pec.it',imap_password='secret',smtp_host='smtp.invalid',
        smtp_username='new@pec.it',smtp_password='secret',initial_sync_policy='all',
        folder_mappings=[FolderMappingIn(remote_name='Sent',kind='sent'),
                         FolderMappingIn(remote_name='Clienti',kind='inbound')])
    with patch('app.routes.mailboxes.encrypt_secret',return_value='ENCRYPTED'):
        created=create_mailbox(data,req(),admin,db)
    assert created['imap_folder']=='INBOX'
    folders=db.scalars(select(MailboxFolder).where(MailboxFolder.mailbox_id==created['id'])).all()
    assert {f.kind for f in folders}=={'sent','inbound'}
    assert all(f.enabled and f.next_uid==1 and f.initial_sync_policy=='all' for f in folders)


def test_provider_resent_copy_correlates_app_sent_without_inventing_operator(env, monkeypatch):
    """Different raw bytes can represent the same XtraPEC-authored outbound mail."""
    db, admin, box = env
    import app.services.imap_extra as extra
    raw = (b'From: supplier@example.net\r\nTo: company@pec.it\r\n'
           b'Subject: PEC cartella\r\nMessage-ID: <folder-unique@example.net>\r\n'
           b'Date: Tue, 24 Nov 2026 12:00:00 +0100\r\n'
           b'X-Provider-Copy: yes\r\n\r\nBody')
    original = Message(mailbox_id=box.id,direction='outbound',
        internet_message_id='<folder-unique@example.net>',
        sender='supplier@example.net',recipients=['company@pec.it'],
        subject='PEC cartella',created_by_id=admin.id,delivery_status='submitted',
        eml_sha256='some-other-hash')
    db.add(original)
    folder = configure_folders(db,box.id,[FolderMappingIn(remote_name='Sent',kind='sent')])[0]
    db.commit()
    monkeypatch.setattr(extra,'store_eml',lambda *a:'/tmp/should-not-create.eml')
    assert sync_folder(db,Imap(raw=raw),box,folder)[0]==0
    assert db.scalar(select(MessageImapLocation).where(MessageImapLocation.message_id==original.id))
    assert original.created_by_id==admin.id
    assert len(db.scalars(select(Message).where(Message.mailbox_id==box.id)).all())==1



def test_additional_folder_truncated_eml_retains_cursor(env, monkeypatch):
    db, admin, box = env
    import app.services.imap_extra as extra
    monkeypatch.setattr(extra, 'store_eml', lambda *args: '/tmp/pec13-retry.eml')
    folder = configure_folders(db, box.id, [
        FolderMappingIn(remote_name='Clienti/PEC', kind='inbound')], policy='none')[0]
    db.commit()

    class Truncated(Imap):
        def uid(self, cmd, *args):
            status, data = super().uid(cmd, *args)
            if cmd == 'fetch' and 'BODY.PEEK[]' in args[-1]:
                return 'OK', [(b'1 BODY[]', self.raw[:-1]), b')']
            return status, data

    with pytest.raises(RuntimeError, match='Invalid IMAP EML'):
        sync_folder(db, Truncated(), box, folder)
    assert folder.next_uid == 1
    assert folder.initial_sync_completed_at is None
    assert db.scalar(select(MessageImapLocation.id)) is None
    assert sync_folder(db, Imap(), box, folder)[0] == 1
    assert folder.next_uid == 2
