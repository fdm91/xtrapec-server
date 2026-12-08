"""Synthetic SQLite acceptance. Real PostgreSQL races and browser remain separate gates."""
from datetime import datetime,timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine,select,func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.database import Base
from app.models import InstallationMode,User,Mailbox,MailboxGrant,Message,UserEmailPreference,MailboxEmailPreference,IntegrationSettings
from app.services.installation import bind_private,check_request,mode,push_allowed
from app.dependencies import mailbox_permissions,need_mailbox
from app.routes.messages import list_messages,may_view_message,permitted
from app.routes.mailboxes import mailbox_summary
from app.routes.contacts import may_manage_shared,list_contacts
from app.routes.installation import choose,ModeIn,save_box_preferences,BoxPrefIn
from app.services import strong_auth

@pytest.fixture
def lab():
    engine=create_engine('sqlite+pysqlite:///:memory:');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        admin=User(username='owner',email='owner@example.org',role='admin',is_owner=True,password_hash='x',active=True)
        users=[User(username=n,email=n+'@example.org',role='operator',password_hash='x',active=True) for n in ('alice','bob')]
        boxes=[Mailbox(name=n,email_address=n+'@pec.example.org',mode='shared',initial_sync_policy='none',imap_host='imap.example.org',imap_username=n,imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username=n,smtp_password_encrypted='x',active=True) for n in ('alpha','beta')]
        db.add_all([admin,*users,*boxes,InstallationMode(id=1,mode='private')]);db.flush()
        bind_private(db,users[0].id,boxes[0].id);bind_private(db,users[1].id,boxes[1].id)
        def msg(box,sender,recipients,direction='inbound',state='managed'):
            return Message(mailbox_id=box.id,direction=direction,workflow_state=state,sender=sender,recipients=recipients,cc=[],bcc=[],subject='test',preview='test',received_at=datetime.now(timezone.utc),raw_path='synthetic.eml',size_bytes=1)
        messages=[msg(boxes[0],'Target <target@example.org>',[boxes[0].email_address]),msg(boxes[0],boxes[0].email_address,['TARGET@example.org'],'outbound'),msg(boxes[1],'target@example.org',[boxes[1].email_address]),msg(boxes[0],'not-target@example.org',[boxes[0].email_address],state='unmanaged')]
        db.add_all(messages);db.commit();yield db,admin,users,boxes,messages
    engine.dispose()

def test_private_contact_scope(lab):
    db,admin,(alice,bob),(a,b),messages=lab
    assert mailbox_permissions(db,alice,a)==(True,True,False)
    assert mailbox_permissions(db,alice,b)==(False,False,False)
    assert not may_view_message(db,alice,messages[2]);assert may_view_message(db,bob,messages[2])
    with pytest.raises(HTTPException):permitted(db,alice,messages[2])
    assert {x['id'] for x in list_messages(user=alice,db=db,contact_email='target@example.org')['items']}=={messages[0].id,messages[1].id}
    assert list_messages(user=bob,db=db,contact_email='target@example.org')['total']==1
    assert list_messages(user=admin,db=db,contact_email='target@example.org')['total']==3
    assert list_messages(user=alice,db=db,direction='inbound')['total']==2

def test_unique_binding_and_private_routes(lab):
    db,admin,(alice,bob),(a,b),_=lab
    for uid,bid in [(admin.id,a.id),(alice.id,b.id)]:
        with pytest.raises(HTTPException) as e:bind_private(db,uid,bid)
        assert e.value.status_code==409
    for path in ('/api/v1/ldap/config','/api/v1/access-groups','/api/v1/mailbox-roles','/api/v1/mailboxes/'+a.id+'/grants','/api/v1/messages/abc/assignments','/api/v1/integrations/tokens','/api/v1/bulk-campaigns'):
        with pytest.raises(HTTPException):check_request(db,admin,path,'POST')
    assert not may_manage_shared(db,admin)
    with pytest.raises(HTTPException):list_contacts(user=admin,db=db,scope='shared')
    check_request(db,alice,'/api/v1/messages','GET')
    assert db.scalar(select(func.count()).select_from(MailboxGrant))==2

def test_dashboard_push_preferences(lab):
    db,admin,(alice,bob),(a,b),messages=lab
    db.add(MailboxEmailPreference(user_id=admin.id,mailbox_id=b.id,dashboard_visible=False,push_enabled=False));db.commit()
    assert list_messages(user=admin,db=db,contact_email='target@example.org',dashboard=True)['total']==2
    assert list_messages(user=admin,db=db,contact_email='target@example.org')['total']==3
    assert {x['mailbox_id'] for x in mailbox_summary(admin,db,dashboard=True)['items']}=={a.id}
    assert not push_allowed(db,admin,b) and push_allowed(db,bob,b)
    db.add(UserEmailPreference(user_id=admin.id,push_enabled=False));db.commit();assert not push_allowed(db,admin,a)

def test_manager_shared_directory_permissions(lab):
    db,admin,(alice,bob),(a,b),_=lab
    db.get(InstallationMode,1).mode='enterprise'
    db.query(MailboxGrant).delete();db.add(MailboxGrant(user_id=alice.id,mailbox_id=a.id,can_read=True,can_manage=True))
    db.add(IntegrationSettings(id=1,shared_contacts_enabled=True));db.commit()
    assert may_manage_shared(db,admin) and may_manage_shared(db,alice) and not may_manage_shared(db,bob)

def test_first_choice_and_replay(monkeypatch):
    engine=create_engine('sqlite+pysqlite:///:memory:');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        admin=User(username='owner',email='owner@example.org',role='admin',is_owner=True,password_hash='x',active=True)
        db.add_all([admin,InstallationMode(id=1,mode='pending')]);db.commit()
        req=MagicMock();req.client.host='127.0.0.1';req.state.session=SimpleNamespace(mfa_pending=True,mfa_methods=['totp'])
        with pytest.raises(HTTPException):check_request(db,admin,'/api/v1/mailboxes','GET')
        check_request(db,admin,'/api/v1/installation','POST')
        with pytest.raises(HTTPException):choose(ModeIn(mode='private',confirmed=True),req,admin,db)
        req.state.session.mfa_pending=False
        monkeypatch.setattr(strong_auth,'enrolled',lambda db,u:{'totp'})
        monkeypatch.setattr(strong_auth,'effective_policy',lambda db,u:'any')
        assert choose(ModeIn(mode='private',confirmed=True),req,admin,db)=={'mode':'private'}
        with pytest.raises(HTTPException) as e:choose(ModeIn(mode='enterprise',confirmed=True),req,admin,db)
        assert e.value.status_code==409
    engine.dispose()


def test_private_archive_mode_and_binding(lab,tmp_path,monkeypatch):
    import base64
    from app.config import get_settings
    from app.services.backup_format import create_archive,public_manifest
    from app.services.backup_restore import restore_into
    from test_backups_030b26 import new_db
    from app.models import MailboxRole
    db,admin,users,boxes,_=lab
    # Built-in roles exist in real migrated databases, but are inert in private mode.
    db.add(MailboxRole(id='builtin-readonly',name='Read Only',can_read=True));db.commit()
    from sqlalchemy import text
    db.execute(text('CREATE TABLE alembic_version (version_num varchar(32) NOT NULL)'))
    db.execute(text("INSERT INTO alembic_version VALUES ('038_provider_retention')"));db.commit()
    cfg=get_settings();key=tmp_path/'key';key.write_bytes(base64.urlsafe_b64encode(b'z'*32))
    for name,value in {'backup_key_file':str(key),'backup_max_bytes':50*1024*1024,'backup_min_free_bytes':1024*1024,'app_encryption_key':base64.urlsafe_b64encode(b'a'*32).decode()}.items():monkeypatch.setattr(cfg,name,value)
    mail=tmp_path/'mail';mail.mkdir();spool=tmp_path/'spool';spool.mkdir();archive=tmp_path/'private.xpb'
    manifest=create_archive(db.bind,mail,archive,['identities','permissions','mailboxes'],spool)
    assert public_manifest(manifest)['installation_mode']=='private'
    for initial in ('enterprise','pending'):
        target=new_db(tmp_path/(initial+'.sqlite'))
        with Session(target) as dest:dest.add(InstallationMode(id=1,mode=initial));dest.commit()
        if initial=='enterprise':
            with pytest.raises(ValueError,match='BackupCompatibilityInvalid'):restore_into(target,archive,tmp_path/'enterprise-mail',spool)
        else:
            restore_into(target,archive,tmp_path/'pending-mail',spool)
            with Session(target) as dest:
                assert dest.get(InstallationMode,1).mode=='private'
                assert dest.scalar(select(func.count()).select_from(MailboxGrant).where(MailboxGrant.private_binding))==2
                assert dest.get(MailboxRole,'builtin-readonly') is not None
        target.dispose()


# 1.0.0 Personal workflow: direct route regressions using persisted installation mode.
@pytest.mark.parametrize('actor',['owner','bound'])
def test_personal_managed_without_operator_note(lab, actor):
    from app.routes.messages import set_state,batch_actions,manage_after_reply
    from app.schemas import StateIn,BatchActionIn
    from app.models import AuditEvent
    db,admin,(alice,bob),(a,b),messages=lab
    user=admin if actor=='owner' else alice
    req=MagicMock();req.client.host='127.0.0.1'
    first,last=messages[0],messages[3]
    assert set_state(last.id,StateIn(state='managed'),req,user,db)['workflow_state']=='managed'
    event=db.scalars(select(AuditEvent).where(AuditEvent.message_id==last.id,AuditEvent.action=='message.state_changed')).all()[-1]
    assert event.details['note']==''
    assert batch_actions(BatchActionIn(message_ids=[first.id,last.id],action='unmanaged'),req,user,db)['updated']==2
    assert batch_actions(BatchActionIn(message_ids=[first.id,last.id],action='managed'),req,user,db)['updated']==2
    assert first.workflow_state==last.workflow_state=='managed'
    set_state(last.id,StateIn(state='unmanaged'),req,user,db)
    last.replied_at=datetime.now(timezone.utc);db.commit()
    assert manage_after_reply(last.id,req,user,db)=={'ok':True}
    assert last.workflow_state=='managed'
    assert all(e.details.get('note','')=='' for e in db.scalars(select(AuditEvent).where(AuditEvent.message_id==last.id,AuditEvent.action=='message.state_changed')))


def test_personal_atomic_and_permissions(lab):
    from app.routes.messages import set_state,batch_actions
    from app.schemas import StateIn,BatchActionIn
    from app.models import PecReceipt
    from app.dependencies import extra_permission
    db,admin,(alice,bob),(a,b),messages=lab
    req=MagicMock();req.client.host='127.0.0.1'
    first,outbound,foreign,last=messages
    for other,code in [(foreign,403),(outbound,409)]:
        with pytest.raises(HTTPException) as err:
            batch_actions(BatchActionIn(message_ids=[last.id,other.id],action='managed'),req,alice,db)
        assert err.value.status_code==code
        assert last.workflow_state=='unmanaged'
    db.add(PecReceipt(receipt_message_id=first.id,receipt_type='accettazione'));db.commit()
    with pytest.raises(HTTPException) as err:
        batch_actions(BatchActionIn(message_ids=[last.id,first.id],action='managed'),req,alice,db)
    assert err.value.status_code==409 and last.workflow_state=='unmanaged'
    with pytest.raises(HTTPException) as err:
        set_state(foreign.id,StateIn(state='managed'),req,alice,db)
    assert err.value.status_code==403
    alice.role='readonly';db.flush()
    assert not extra_permission(db,alice,a,'workflow')
    assert not mailbox_permissions(db,alice,a)[1]
    with pytest.raises(HTTPException) as err:
        set_state(last.id,StateIn(state='managed'),req,alice,db)
    assert err.value.status_code==403


def test_personal_business_actions_denied(lab):
    from app.routes.messages import reject_assignment,AssignmentRejectionIn
    from app.services.draft_sharing import eligible_groups,check_share
    db,admin,(alice,bob),(a,b),messages=lab
    req=MagicMock();req.client.host='127.0.0.1'
    with pytest.raises(HTTPException) as err:
        check_request(db,alice,f'/api/v1/messages/{messages[0].id}/reject-assignment','POST')
    assert err.value.status_code==403
    with pytest.raises(HTTPException) as err:
        reject_assignment(messages[0].id,AssignmentRejectionIn(reason='synthetic'),req,alice,db)
    assert err.value.status_code==403
    with pytest.raises(HTTPException) as err:
        list_messages(state='unassigned',user=admin,db=db)
    assert err.value.status_code==403
    assert eligible_groups(db,alice,a,messages[0])==[]
    with pytest.raises(HTTPException) as err:
        check_share(db,alice,a,messages[0],'synthetic-group')
    assert err.value.status_code==403
