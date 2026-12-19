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
        'INBOX':'primary','Sent':'sent','Clienti/PEC':'skip','Cestino':'skip'}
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
    data=MailboxIn(name='New',email_address='new@example.com',imap_host='imap.invalid',
        imap_username='new@example.com',imap_password='secret',smtp_host='smtp.invalid',
        smtp_username='new@example.com',smtp_password='secret',initial_sync_policy='all',
        folder_mappings=[FolderMappingIn(remote_name='Sent',kind='sent'),
                         FolderMappingIn(remote_name='Clienti/PEC',kind='inbound')])
    from app.routes.mailboxes import discover_confirmable_account
    from app.schemas import ImapDiscoveryIn
    with patch('app.services.connections.imap_connect_credentials', return_value=Imap()):
        data.discovery_proof=discover_confirmable_account(ImapDiscoveryIn(**data.model_dump()),admin)['discovery_proof']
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


@pytest.mark.parametrize('line,role', [
    (b'(\\Junk) "/" "Sent"', 'skip'),
    (b'(\\Sent) "/" "Bozze"', 'sent'),
    (b'(\\Sent \\Trash) "/" "Sent"', 'skip'),
    (b'() "." "INBOX.Posta inviata"', 'sent'),
    (b'() "/" "INBOX/Bozze"', 'skip'),
    (b'() "/" "Custom"', 'skip'),
    (b'() "/" "Outbox"', 'skip'),
])
def test_discovery_safe_suggestions(line, role):
    assert parse_list_line(line)['suggested_role'] == role


@pytest.mark.parametrize('lines', [[], [b'broken'], [b'() "/" "INBOX"', b'broken'],
    [b'() "/" "INBOX"', b'() "/" "inbox"']])
def test_discovery_rejects_incomplete_or_ambiguous_list(lines):
    conn = Mock()
    conn.list.return_value = ('OK', lines)
    with pytest.raises(ValueError):
        discover_folders(conn)


@pytest.mark.parametrize('change', ['missing','tampered','expired','host','port','security','username','password','user','unknown','primary'])
def test_create_requires_bound_discovery(env, monkeypatch, change):
    from app.routes.mailboxes import discover_confirmable_account
    from app.schemas import ImapDiscoveryIn
    from app.security import fernet
    db, admin, box = env
    connection = Imap()
    monkeypatch.setattr('app.services.connections.imap_connect_credentials', lambda *args: connection)
    data = MailboxIn(name='New', email_address='new@example.com', imap_host='imap.invalid',
        imap_username='new@example.com', imap_password='synthetic', smtp_host='smtp.invalid',
        smtp_same_credentials=True, initial_sync_policy='none')
    discovery = discover_confirmable_account(ImapDiscoveryIn(**data.model_dump()), admin)
    data.discovery_proof = discovery['discovery_proof']
    if change == 'missing': data.discovery_proof = ''
    elif change == 'tampered': data.discovery_proof = 'invalid'
    elif change == 'expired':
        import time
        cipher = fernet()
        data.discovery_proof = cipher.encrypt_at_time(cipher.decrypt(data.discovery_proof.encode()), int(time.time())-601).decode()
    elif change == 'host': data.imap_host = 'other.invalid'
    elif change == 'port': data.imap_port = 143
    elif change == 'security': data.imap_security = 'starttls'
    elif change == 'username': data.imap_username = 'other'
    elif change == 'password': data.imap_password = 'changed'
    elif change == 'user': admin = User(id='other-admin', role='admin')
    elif change == 'unknown': data.folder_mappings = [FolderMappingIn(remote_name='Unknown', kind='sent')]
    elif change == 'primary': data.imap_folder = 'Sent'
    with pytest.raises(HTTPException) as err:
        create_mailbox(data, req(), admin, db)
    assert err.value.status_code == 422
    assert db.scalar(select(Mailbox).where(Mailbox.email_address=='new@example.com')) is None
    assert not connection.selects


def test_confirmable_discovery_rejects_missing_inbox_and_connection_failure(env, monkeypatch):
    from app.routes.mailboxes import discover_confirmable_account
    from app.schemas import ImapDiscoveryIn
    db, admin, box = env
    data = ImapDiscoveryIn(imap_host='imap.invalid', imap_username='synthetic', imap_password='synthetic')
    connection = Mock()
    connection.list.return_value = ('OK', [b'() "/" "Sent"'])
    monkeypatch.setattr('app.services.connections.imap_connect_credentials', lambda *args: connection)
    with pytest.raises(HTTPException) as err:
        discover_confirmable_account(data, admin)
    assert err.value.status_code == 422
    connection.logout.assert_called_once()
    connection.list.side_effect = OSError('synthetic failure')
    with pytest.raises(HTTPException) as err:
        discover_confirmable_account(data, admin)
    assert err.value.status_code == 502



def test_mapping_preview_read_only_and_scoped(env):
    from app.routes.imap_folders import mapping_preview
    db, admin, box = env
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
    folder.uidvalidity = '110'
    folder.next_uid = 9
    msg = Message(mailbox_id=box.id, direction='inbound', imap_uid=5, uidvalidity='100')
    db.add(msg)
    db.flush()
    db.add(MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=8))
    db.commit()
    result = mapping_preview(box.id, folder.id, 'sent', admin, db)
    assert result['linked_messages'] == result['direction_mismatches'] == 1
    assert result['shared_or_local_mismatches'] == 1
    assert result['advisory_only'] is True
    assert result['next_uid'] == 9
    assert mapping_preview(box.id, folder.id, 'inbound', admin, db)['direction_mismatches'] == 0
    assert not db.new and not db.dirty and not db.deleted
    assert folder.kind == 'inbound' and msg.direction == 'inbound'
    with pytest.raises(HTTPException) as exc:
        mapping_preview(box.id, folder.id, 'trash', admin, db)
    assert exc.value.status_code == 422
    with pytest.raises(HTTPException) as exc:
        mapping_preview(box.id, 'missing', 'sent', admin, db)
    assert exc.value.status_code == 404


@pytest.mark.parametrize('case', ['success', 'stale', 'uidvalidity', 'rollback', 'conflict'])
def test_mapping_apply_conservative(env, monkeypatch, case):
    from app.routes import imap_folders as routes
    db, admin, box = env
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
    folder.uidvalidity = '110'
    folder.next_uid = 9
    msg = Message(mailbox_id=box.id, direction='inbound', raw_path='synthetic.eml', eml_sha256='a'*64)
    db.add(msg)
    db.flush()
    db.add(MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=8))
    db.add(MessageLabel(message_id=msg.id, label_id=folder.label_id))
    if case == 'conflict':
        msg.workflow_state = 'managed'
    db.commit()
    preview = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    if case == 'conflict':
        assert preview['blocked_reason'] == 'message_conflict' and preview['confirmation'] is None
        return
    assert preview['eligible_messages'] == 1
    payload = routes.MappingApply(target='sent', confirmation=preview['confirmation'])
    conn = Imap(validity='111' if case == 'uidvalidity' else '110')
    monkeypatch.setattr(routes, 'imap_connect', lambda box: conn)
    if case == 'stale':
        folder.next_uid = 10
        db.commit()
    if case == 'rollback':
        def fail(*args, **kwargs):
            raise RuntimeError('synthetic audit failure')
        monkeypatch.setattr(routes, 'audit', fail)
    if case != 'success':
        with pytest.raises(RuntimeError if case == 'rollback' else HTTPException):
            routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)
        assert msg.direction == 'inbound' and folder.kind == 'inbound'
        return
    assert routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)['changed'] == 1
    assert (msg.direction, msg.workflow_state, msg.delivery_status) == ('outbound', 'not_applicable', 'imported')
    assert folder.next_uid == 9 and msg.raw_path == 'synthetic.eml' and msg.eml_sha256 == 'a'*64
    assert db.scalar(select(MessageLabel.id).where(MessageLabel.message_id == msg.id))
    with pytest.raises(HTTPException):
        routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)
    fresh = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    assert routes.mapping_apply(box.id, folder.id, routes.MappingApply(target='sent', confirmation=fresh['confirmation']), req(), admin, db)['changed'] == 0


@pytest.mark.parametrize('case', ['reverse', 'duplicate', 'receipt', 'expired', 'other_admin', 'operator_change', 'read_audit'])
def test_mapping_c2(env, monkeypatch, case):
    import time
    from app.routes import imap_folders as routes
    from app.models import PecReceipt
    from app.services.pec_crypto import blind
    db, admin, box = env
    reverse = case == 'reverse'
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='sent' if reverse else 'inbound')])[0]
    folder.uidvalidity = '110'
    msg = Message(mailbox_id=box.id, direction='outbound' if reverse else 'inbound',
                  workflow_state='not_applicable' if reverse else 'unmanaged',
                  delivery_status='imported' if reverse else None,
                  raw_path='synthetic.eml', eml_sha256='b'*64,
                  internet_message_id='<synthetic@example.org>')
    db.add(msg)
    db.flush()
    db.add(MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=8))
    if case in {'duplicate', 'receipt'}:
        other = Message(mailbox_id=box.id, direction='inbound', raw_path='other.eml',
                        eml_sha256='b'*64 if case == 'duplicate' else 'c'*64)
        db.add(other)
        db.flush()
        if case == 'receipt':
            db.add(PecReceipt(receipt_message_id=other.id, receipt_type='accettazione',
                              original_message_id='<synthetic@example.org>', reference_blind=blind('rfc', 'synthetic@example.org')))
    if case == 'read_audit':
        from app.services.auditing import audit
        audit(db, 'message.read', admin, message_id=msg.id, mailbox_id=box.id)
    db.commit()
    target = 'inbound' if reverse else 'sent'
    preview = routes.mapping_preview(box.id, folder.id, target, admin, db)
    if case in {'duplicate', 'receipt'}:
        assert preview['blocked_reason'] == 'message_conflict'
        assert preview['confirmation'] is None
        return
    token = preview['confirmation']
    assert token
    if case == 'expired':
        cipher = routes.fernet()
        token = cipher.encrypt_at_time(cipher.decrypt(token.encode()), int(time.time()) - 601).decode()
    if case == 'other_admin':
        admin = User(username='other', email='other@example.org', role='admin', is_owner=True, password_hash='x')
        db.add(admin)
        db.commit()
    if case == 'operator_change':
        msg.workflow_state = 'managed'
        db.commit()
    conn = Imap()
    monkeypatch.setattr(routes, 'imap_connect', lambda box: conn)
    payload = routes.MappingApply(target=target, confirmation=token)
    if case == 'read_audit':
        assert routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)['changed'] == 1
        assert msg.direction == 'outbound'
        return
    if not reverse:
        with pytest.raises(HTTPException) as exc:
            routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)
        assert exc.value.status_code == 409
        assert not conn.selects
        assert msg.direction == 'inbound' and folder.kind == 'inbound'
        return
    assert routes.mapping_apply(box.id, folder.id, payload, req(), admin, db)['changed'] == 1
    assert (msg.direction, msg.workflow_state, msg.delivery_status) == ('inbound', 'unmanaged', None)
    assert folder.label_id is not None
    assert msg.raw_path == 'synthetic.eml' and msg.eml_sha256 == 'b'*64


@pytest.mark.parametrize('count', [5000, 5001])
def test_mapping_c3_batch_limit(env, count):
    from app.routes import imap_folders as routes
    db, admin, box = env
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
    folder.uidvalidity = '110'
    # Already correctly classified rows exercise the actual folder size boundary
    # without creating thousands of encrypted payloads or remote operations.
    for uid in range(1, count + 1):
        msg = Message(mailbox_id=box.id, direction='outbound', workflow_state='not_applicable',
                      delivery_status='imported')
        db.add(msg)
        db.flush()
        db.add(MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=uid))
    db.commit()
    result = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    assert result['linked_messages'] == count
    assert result['blocked_reason'] == ('batch_limit' if count > 5000 else None)
    assert bool(result['confirmation']) == (count == 5000)
    assert folder.kind == 'inbound'


def test_mapping_c3_original_and_creator(env, monkeypatch, tmp_path):
    from hashlib import sha256
    from app.config import get_settings
    from app.routes import imap_folders as routes
    from app.services.storage import store_eml, resolve_eml
    db, admin, box = env
    monkeypatch.setattr(get_settings(), 'storage_root', str(tmp_path))
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
    folder.uidvalidity = '110'
    raw = Imap().raw
    path = store_eml(box.id, '110', 8, raw)
    digest = sha256(raw).hexdigest()
    msg = Message(mailbox_id=box.id, direction='inbound', raw_path=path, eml_sha256=digest,
                  size_bytes=len(raw), created_by_id=admin.id)
    db.add(msg); db.flush()
    db.add(MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=8))
    db.add(MessageLabel(message_id=msg.id, label_id=folder.label_id))
    db.commit()
    assert routes.mapping_preview(box.id, folder.id, 'sent', admin, db)['blocked_reason'] == 'message_conflict'
    msg.created_by_id = None; db.commit()
    before = (tmp_path / path).read_bytes()
    preview = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    monkeypatch.setattr(routes, 'imap_connect', lambda box: Imap())
    assert routes.mapping_apply(box.id, folder.id, routes.MappingApply(target='sent', confirmation=preview['confirmation']), req(), admin, db)['changed'] == 1
    assert (tmp_path / path).read_bytes() == before
    assert resolve_eml(path).read_bytes() == raw
    assert msg.raw_path == path and msg.eml_sha256 == digest and msg.size_bytes == len(raw)
    assert db.scalar(select(MessageLabel.id).where(MessageLabel.message_id == msg.id))


def test_mapping_c31_mass_apply(env, monkeypatch, tmp_path):
    from hashlib import sha256
    from sqlalchemy import func
    from app.config import get_settings
    from app.models import AuditEvent
    from app.routes import imap_folders as routes
    from app.services.storage import store_eml, resolve_eml
    db, admin, box = env
    monkeypatch.setattr(get_settings(), 'storage_root', str(tmp_path))
    folder = configure_folders(db, box.id, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
    folder.uidvalidity = '110'; folder.next_uid = 5002
    db.flush()
    originals = {}
    for uid in range(1, 5002):
        raw = f'From: fixture@example.invalid\r\nSubject: synthetic {uid}\r\n\r\nBody\r\n'.encode()
        path = store_eml(box.id, '110', uid, raw)
        msg = Message(mailbox_id=box.id, direction='inbound', workflow_state='unmanaged',
                      raw_path=path, eml_sha256=sha256(raw).hexdigest(), size_bytes=len(raw))
        db.add(msg); db.flush()
        loc = MessageImapLocation(message_id=msg.id, folder_id=folder.id, uidvalidity='110', imap_uid=uid)
        if uid == 5001:
            extra = (msg, loc)
        else:
            db.add(loc)
            originals[msg.id] = (path, sha256(raw).hexdigest())
    db.commit()
    preview = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    assert preview['eligible_messages'] == 5000 and preview['confirmation']
    db.add(extra[1]); db.commit()
    conn = Imap()
    monkeypatch.setattr(routes, 'imap_connect', lambda box: conn)
    with pytest.raises(HTTPException) as exc:
        routes.mapping_apply(box.id, folder.id, routes.MappingApply(target='sent', confirmation=preview['confirmation']), req(), admin, db)
    assert exc.value.status_code == 409 and not conn.selects
    assert folder.kind == 'inbound'
    assert db.scalar(select(func.count()).select_from(Message).where(Message.direction == 'outbound')) == 0
    assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action == 'message.mapping_corrected')) == 0
    db.delete(extra[1]); db.delete(extra[0]); db.commit()
    preview = routes.mapping_preview(box.id, folder.id, 'sent', admin, db)
    assert routes.mapping_apply(box.id, folder.id, routes.MappingApply(target='sent', confirmation=preview['confirmation']), req(), admin, db)['changed'] == 5000
    assert folder.kind == 'sent' and folder.next_uid == 5002
    assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action == 'message.mapping_corrected')) == 5000
    rows = db.scalars(select(Message)).all()
    assert len(rows) == 5000
    for msg in rows:
        path, digest = originals[msg.id]
        assert (msg.direction, msg.workflow_state, msg.delivery_status) == ('outbound', 'not_applicable', 'imported')
        assert (msg.raw_path, msg.eml_sha256) == (path, digest)
        assert sha256(resolve_eml(path).read_bytes()).hexdigest() == digest
    assert db.scalar(select(func.count()).select_from(MessageImapLocation)) == 5000


def test_existing_mapping_reverification(env,monkeypatch):
    from app.routes.mailboxes import _reverify_existing_imap
    from app.services import connections
    db,admin,box=env
    folder=MailboxFolder(mailbox_id=box.id,remote_name='Sent',kind='sent',enabled=True)
    db.add(folder);db.commit()
    conn=Imap()
    connect=Mock(return_value=conn)
    monkeypatch.setattr(connections,'imap_connect_credentials',connect)
    _reverify_existing_imap(db,box,{'imap_password':'synthetic'})
    assert not conn.selects and connect.call_args.args[-1]=='synthetic'
    monkeypatch.setattr(conn,'list',lambda:('OK',[b'() "/" "INBOX"']))
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:_reverify_existing_imap(db,box,{'imap_password':'synthetic'})
    assert exc.value.status_code==409
