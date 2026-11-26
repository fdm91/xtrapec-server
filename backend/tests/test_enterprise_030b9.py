"""Enterprise beta.9 regressions: ACL, isolated IMAP cursors, SMTP outcomes, LDAP safety.
No network, no production database, no provider credentials.
"""
import hashlib
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (
    User, Mailbox, MailboxFolder, Message, MessageImapLocation,
    MailboxGrant, AccessGroup, GroupMailboxGrant, GroupMember,
    MessageAssignee, MessageGroupAssignee, LdapConfiguration,
    SystemMailSettings, EmailOutbox, MailboxQuotaSnapshot,
)
from app.routes.messages import permitted, _visibility_query
from app.routes.system_mail import MailSettingsIn
from app.services.assignments import is_assigned, replace_assignments
from app.services.imap_extra import sync_folder
from app.services.ldap_sync import reconcile_directory, resolved_members
from app.services.quota_monitor import snapshot_out
from app.services.system_mail import config_safe, enqueue, process_outbox


@pytest.fixture
def setup():
    engine = create_engine('sqlite+pysqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)
    with session() as db:
        owner = User(username='owner9', email='owner9@example.test', first_name='Admin',last_name='One',role='admin',password_hash='x')
        alice = User(username='alice9', email='alice9@example.test', first_name='Alice',last_name='A',role='operator',password_hash='x')
        bob = User(username='bob9', email='bob9@example.test',first_name='Bob',last_name='B',role='operator',password_hash='x')
        outsider = User(username='outsider9', email='outsider9@example.test',first_name='Other',last_name='C',role='operator',password_hash='x')
        db.add_all((owner, alice, bob, outsider))
        db.flush()
        box = Mailbox(name='PEC test9', email_address='test9@pec.example.test', mode='controlled',
                      imap_host='imap.invalid',imap_username='test',imap_password_encrypted='x',
                      smtp_host='smtp.invalid',smtp_username='test',smtp_password_encrypted='x',
                      initial_sync_policy='none')
        db.add(box)
        db.flush()
        db.add_all((MailboxGrant(mailbox_id=box.id,user_id=owner.id,can_manage=True),
                    MailboxGrant(mailbox_id=box.id,user_id=alice.id,can_read=True),
                    MailboxGrant(mailbox_id=box.id,user_id=bob.id,can_read=True)))
        group=AccessGroup(name='Workgroup9')
        db.add(group)
        db.flush()
        db.add(GroupMailboxGrant(group_id=group.id,mailbox_id=box.id,can_read=True))
        db.add(GroupMember(group_id=group.id,user_id=bob.id))
        msg=Message(mailbox_id=box.id,direction='inbound',subject='Confidential9',workflow_state='unmanaged')
        db.add(msg)
        db.commit()
        yield db, owner, alice, bob, outsider, box, group, msg
    engine.dispose()


def test_multi_assignment_acl_and_group_revocation(setup):
    db, owner, alice, bob, outsider, box, group, msg = setup
    assert db.scalars(_visibility_query(db, alice)).all() == []
    before=replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[group.id]);db.commit()
    assert before=={'user_ids': [], 'group_ids': []}
    assert is_assigned(db,msg,alice) and is_assigned(db,msg,bob)
    assert [x.id for x in db.scalars(_visibility_query(db,bob))] == [msg.id]
    assert permitted(db,bob,msg).id == box.id
    with pytest.raises(HTTPException) as denied:
        permitted(db,outsider,msg)
    assert denied.value.status_code == 403
    group.active=False;db.commit()
    assert not is_assigned(db,msg,bob)
    assert db.scalars(_visibility_query(db,bob)).all()==[]
    assert is_assigned(db,msg,alice)


def test_multi_assign_bad_principal_is_atomic(setup):
    db, owner, alice, bob, outsider, box, group, msg = setup
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    with pytest.raises(HTTPException) as denied:
        replace_assignments(db,box,msg,user_ids=[bob.id,outsider.id],group_ids=[])
    assert denied.value.status_code==422
    assert db.scalars(select(MessageAssignee.user_id)).all()==[alice.id]
    assert msg.assigned_to_user_id==alice.id


def test_shared_inbound_assignment_without_visibility_expansion(setup):
    db, owner, alice, bob, outsider, box, group, msg=setup
    box.mode='shared';db.commit()
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    assert is_assigned(db,msg,alice)
    assert permitted(db,bob,msg).id==box.id
    with pytest.raises(HTTPException):permitted(db,outsider,msg)
    msg.direction='outbound';db.commit()
    # 0.4.0 RC2 permits assignments of sent PEC too. Shared-mailbox
    # permissions must remain unchanged, and outsiders still have no access.
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    assert is_assigned(db,msg,alice)
    assert permitted(db,bob,msg).id==box.id
    with pytest.raises(HTTPException) as denied:
        permitted(db,outsider,msg)
    assert denied.value.status_code==403
    # Switch to controlled: only the assigned reader and manager/admin see it.
    box.mode='controlled';db.commit()
    assert permitted(db,alice,msg).id==box.id
    assert permitted(db,owner,msg).id==box.id
    with pytest.raises(HTTPException) as denied:
        permitted(db,bob,msg)
    assert denied.value.status_code==403
    assert [m.id for m in db.scalars(_visibility_query(db,alice))]==[msg.id]
    assert list(db.scalars(_visibility_query(db,bob)))==[]
    # An unauthorized principal cannot be added in either mode.
    with pytest.raises(HTTPException) as denied:
        replace_assignments(db,box,msg,user_ids=[outsider.id],group_ids=[])
    assert denied.value.status_code==422
    assert is_assigned(db,msg,alice)


class FakeImap:
    def __init__(self, raw=None, validity='91'):
        self.validity=validity
        self.raw=raw or (b'From: sender@example.test\r\nTo: test9@pec.example.test\r\n'
                     b'Subject: Archive PEC\r\nMessage-ID: <archive9@example.test>\r\n'
                     b'Date: Fri, 20 Nov 2026 12:00:00 +0100\r\n\r\nHello')
    def select(self, name, readonly=False):
        assert readonly
        return 'OK',[b'1 EXISTS']
    def response(self, name):
        return 'OK', [str(self.validity if name=='UIDVALIDITY' else 2).encode()]
    def uid(self, command, *args):
        if command=='search':
            lower=int(args[-1].split(':')[0]);return 'OK',[b'1' if lower<=1 else b'']
        assert command=='fetch'
        if 'RFC822.SIZE' in args[-1]:
            return 'OK',[b'1 (RFC822.SIZE '+str(len(self.raw)).encode()+b' INTERNALDATE "20-Nov-2026 12:00:00 +0100")']
        return 'OK',[(b'1 (BODY[] {len})', self.raw), b')']


def test_optin_folder_snapshot_and_cursor_separation(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.imap_extra as sync
    monkeypatch.setattr(sync,'store_eml',lambda *a:'/tmp/030b9-test-message.eml')
    folder=MailboxFolder(mailbox_id=box.id,remote_name='Archivio/2026',kind='archive',enabled=True,
                         initial_sync_policy='all')
    db.add(folder);db.commit()
    imported, complete=sync_folder(db,FakeImap(),box,folder)
    assert (imported,complete)==(1,True)
    assert folder.uidvalidity=='91' and folder.next_uid==2
    assert folder.initial_snapshot_max_uid==1
    assert box.uidvalidity is None and box.next_uid==1  # legacy INBOX untouched
    records=[m for m in db.scalars(select(Message)) if m.subject=='Archive PEC']
    assert len(records)==1 and records[0].workflow_state=='managed'
    assert db.scalar(select(MessageImapLocation.id).where(MessageImapLocation.folder_id==folder.id))
    again, complete=sync_folder(db,FakeImap(),box,folder)
    assert (again,complete)==(0,True)
    assert len([m for m in db.scalars(select(Message)) if m.subject=='Archive PEC'])==1


def test_uidvalidity_change_is_fail_closed(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.imap_extra as sync
    monkeypatch.setattr(sync,'store_eml',lambda *a:'/tmp/030b9-test-message.eml')
    folder=MailboxFolder(mailbox_id=box.id,remote_name='Sent',kind='sent',enabled=True)
    db.add(folder);db.commit()
    sync_folder(db,FakeImap(),box,folder)
    cursor=folder.next_uid
    with pytest.raises(RuntimeError,match='UIDVALIDITY'):
        sync_folder(db,FakeImap(validity='92'),box,folder)
    assert folder.next_uid==cursor


def test_sent_dedup_links_identical_archive_and_marks_outbound(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.imap_extra as sync
    monkeypatch.setattr(sync,'store_eml',lambda *a:'/tmp/030b9-test-message.eml')
    sent=MailboxFolder(mailbox_id=box.id,remote_name='Sent',kind='sent',enabled=True)
    archive=MailboxFolder(mailbox_id=box.id,remote_name='Archive',kind='archive',enabled=True)
    db.add_all([sent,archive]);db.commit()
    assert sync_folder(db,FakeImap(),box,sent)[0]==1
    assert sync_folder(db,FakeImap(),box,archive)[0]==0
    items=[m for m in db.scalars(select(Message)) if m.subject=='Archive PEC']
    assert len(items)==1 and items[0].direction=='outbound' and items[0].delivery_status=='imported'
    assert len(list(db.scalars(select(MessageImapLocation))))==2


def test_system_smtp_disabled_settings_validate_and_redact():
    assert MailSettingsIn(enabled=False,host='',from_address='').enabled is False
    with pytest.raises(ValueError): MailSettingsIn(enabled=True,host='',from_address='')
    config=SystemMailSettings(enabled=True,host='smtp.invalid',from_address='alerts@example.test',password_encrypted='secret-not-clear')
    data=config_safe(config)
    assert data['password_configured'] and 'password_encrypted' not in data
    assert 'secret-not-clear' not in str(data)


def test_outbox_uncertain_never_retries(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.system_mail as service
    replace_assignments(db, box, msg, user_ids=[alice.id], group_ids=[])
    db.add(SystemMailSettings(id=1,enabled=True,host='smtp.invalid',from_address='notify@example.test',send_new_mail=True))
    assert enqueue(db,key='event:9',address=alice.email,kind='new_mail',subject='subject',body='body',
                   user_id=alice.id, mailbox_id=box.id, message_id=msg.id)
    db.commit()
    calls=[]
    def failed(*args):
        calls.append(args)
        raise TimeoutError('Do not persist this private SMTP response')
    monkeypatch.setattr(service,'send_email',failed)
    assert process_outbox(db)==0
    item=db.scalar(select(EmailOutbox).where(EmailOutbox.dedupe_key=='event:9'))
    assert item.status=='unknown' and item.error_type=='TimeoutError'
    assert len(calls)==1 and process_outbox(db)==0 and len(calls)==1
    assert 'Do not persist' not in repr(item.error_type)


def test_quota_snapshot_and_threshold():
    config=SimpleNamespace(supported=True,used_kib=900,limit_kib=1000,percent=90.0,checked_at=datetime.now(timezone.utc))
    assert snapshot_out(config,90)['warning']
    assert not snapshot_out(config,95)['warning']
    assert not snapshot_out(SimpleNamespace(supported=False,checked_at=None),90)['warning']


def test_nested_ldap_cycles_and_missing_directory_guard(setup):
    db, owner, alice, bob, outsider, box, group, msg=setup
    imported=User(username='ldpn9',email='ldpn9@example.test',password_hash='',first_name='L',last_name='DAP')
    db.add(imported);db.flush()
    d_user='cn=employee,dc=example'
    g1='cn=group1,dc=example';g2='cn=group2,dc=example'
    groups={g1:{'dn':g1,'members':[g2]},g2:{'dn':g2,'members':[g1,d_user]}}
    assert resolved_members(g1,groups,{d_user:imported},nested=True)=={imported.id}
    assert resolved_members(g1,groups,{d_user:imported},nested=False)==set()
    cfg=LdapConfiguration(id=1,enabled=True,min_sync_users=3,max_deletion_percent=20)
    db.add(cfg);db.commit()
    raw=[{'dn':d_user,'attributes':{'sAMAccountName':'ldpn9','mail':'ldpn9@example.test',
                                   'givenName':'L','sn':'DAP'}}]
    with pytest.raises(ValueError,match='minimum'):
        reconcile_directory(db,cfg,raw,[])
    assert cfg.last_sync_at is None


def test_group_automation_assigns_only_authorized_group(setup):
    db, owner, alice, bob, outsider, box, group, msg=setup
    from app.models import AssignmentRule
    from app.services.rules import apply_inbound_rules
    rule=AssignmentRule(mailbox_id=box.id,name='Invoice rule9',match_field='subject',
                        match_text='Invoice',priority=50,active=True,assign_group_id=group.id)
    db.add(rule)
    incoming=Message(mailbox_id=box.id,direction='inbound',subject='Invoice November',workflow_state='unmanaged')
    db.add(incoming);db.flush()
    assert apply_inbound_rules(db,incoming)
    db.commit()
    assert db.scalar(select(MessageGroupAssignee.id).where(MessageGroupAssignee.message_id==incoming.id))
    assert is_assigned(db,incoming,bob)
    assert not is_assigned(db,incoming,outsider)


def test_failed_folder_is_throttled_and_notified_once(setup,monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.imap_extra as folders
    class Broken(FakeImap):
        def select(self,*a,**k):return ('NO',[b'folder unavailable'])
        def logout(self):pass
    folder=MailboxFolder(mailbox_id=box.id,remote_name='Broken/2026',kind='archive',enabled=True)
    db.add(folder);db.commit()
    monkeypatch.setattr(folders,'imap_connect',lambda *_:Broken())
    assert folders.sync_additional_folders(db,box)==(0,False,True)
    assert folder.last_error=='RuntimeError' and folder.last_sync_at is not None
    from app.models import Notification
    count=len(list(db.scalars(select(Notification))))
    assert count>=1
    assert folders.sync_additional_folders(db,box)==(0,False,True)
    assert len(list(db.scalars(select(Notification))))==count


def test_revalidate_folder_protects_uid_generation(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    from unittest.mock import MagicMock
    from app.routes import imap_folders as route
    folder=MailboxFolder(mailbox_id=box.id,remote_name='Sent',kind='sent',enabled=False,
                         uidvalidity='91',next_uid=20,last_error='RuntimeError')
    db.add(folder);db.commit()
    mock=MagicMock();mock.client.host='127.0.0.1'
    monkeypatch.setattr(route,'imap_connect',lambda *_:FakeImap(validity='91'))
    result=route.revalidate_folder(box.id,folder.id,mock,owner,db)
    assert result['last_error'] is None and folder.next_uid==20
    folder.last_error='RuntimeError';db.commit()
    monkeypatch.setattr(route,'imap_connect',lambda *_:FakeImap(validity='92'))
    with pytest.raises(HTTPException) as err:
        route.revalidate_folder(box.id,folder.id,mock,owner,db)
    assert err.value.status_code==409 and folder.next_uid==20 and folder.last_error=='RuntimeError'


def test_quota_warning_deduplicated(setup, monkeypatch):
    db, owner, alice, bob, outsider, box, group, msg=setup
    import app.services.quota_monitor as quota
    from app.services.system_mail import is_email_allowed
    # Keep Alice and Bob as readers. Exercise both direct and group-based managers.
    direct = User(username='direct-manager9', email='direct-manager9@example.test',
                  first_name='Direct', last_name='Manager', role='operator', password_hash='x')
    via_group = User(username='group-manager9', email='group-manager9@example.test',
                     first_name='Group', last_name='Manager', role='operator', password_hash='x')
    manager_group = AccessGroup(name='Managers9')
    db.add_all((direct, via_group, manager_group)); db.flush()
    db.add_all((MailboxGrant(mailbox_id=box.id, user_id=direct.id, can_manage=True),
                GroupMailboxGrant(mailbox_id=box.id, group_id=manager_group.id, can_manage=True),
                GroupMember(group_id=manager_group.id, user_id=via_group.id)))
    cfg=SystemMailSettings(id=1,enabled=True,host='smtp.invalid',from_address='notifications@example.test',
                           send_sync_errors=True,send_quota_alerts=True,quota_threshold_percent=90)
    db.add(cfg)
    db.commit()
    now=datetime(2026,11,24,12,0,tzinfo=timezone.utc)
    def fake_refresh(db,box):
        row=db.get(MailboxQuotaSnapshot,box.id)
        if row is None:
            row=MailboxQuotaSnapshot(mailbox_id=box.id)
            db.add(row)
        row.used_kib=910;row.limit_kib=1000;row.percent=91.0;row.supported=True;row.checked_at=now
        db.commit()
        return row
    monkeypatch.setattr(quota,'refresh_quota',fake_refresh)
    quota.monitor_quotas(db,now=now)
    queued=list(db.scalars(select(EmailOutbox)))
    expected = {owner.id, direct.id, via_group.id}
    assert {row.user_id for row in queued} == expected
    assert len(queued) == len(expected)
    for kind in ('quota', 'sync_error'):
        assert all(is_email_allowed(db, user, box, kind) for user in (owner, direct, via_group))
        assert not any(is_email_allowed(db, user, box, kind) for user in (alice, bob, outsider))
    quota.monitor_quotas(db,now=now)
    assert len(list(db.scalars(select(EmailOutbox)))) == len(expected)
    # Queued notifications must be re-authorized after manager rights are revoked.
    manager_group.active = False; db.commit()
    delivered = []
    monkeypatch.setattr('app.services.system_mail.send_email',
                        lambda config, recipient, subject, body: delivered.append(recipient))
    assert process_outbox(db) == 2
    assert set(delivered) == {owner.email, direct.email}
    assert next(row for row in db.scalars(select(EmailOutbox)) if row.user_id == via_group.id).status == 'suppressed'


def test_revoked_group_grant_does_not_reveal_stale_assignment(setup):
    db, owner, alice, bob, outsider, box, group, msg=setup
    from app.models import GroupMailboxGrant
    replace_assignments(db,box,msg,user_ids=[],group_ids=[group.id]);db.commit()
    assert is_assigned(db,msg,bob)
    assert [x.id for x in db.scalars(_visibility_query(db,bob))]==[msg.id]
    grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group.id))
    db.delete(grant);db.commit()
    # Bob retains direct mailbox read, but cannot use a revoked group assignment.
    assert not is_assigned(db,msg,bob)
    assert db.scalars(_visibility_query(db,bob)).all()==[]


def test_rule_cannot_target_user_and_group_together():
    from app.schemas import RuleIn
    with pytest.raises(ValueError):
        RuleIn(name='invalid',match_text='invoice',assign_user_id='u',assign_group_id='g')
