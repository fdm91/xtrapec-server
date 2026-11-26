from admin_proof_helper import authorize
"""Enterprise identity, scoped roles and shared workflow regression tests. No live services."""
from datetime import datetime, timedelta, timezone
from contextlib import nullcontext
from unittest.mock import patch
from types import SimpleNamespace
import pytest
from fastapi import HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxGrant, AccessGroup, GroupMember, GroupMailboxGrant,
    MailboxRole, Message, MessageRead, AuditEvent, LdapConfiguration, Session, LoginChallenge, ApiToken, Label, LabelMailbox)
from app.schemas import GrantIn, StateIn, UserUpdate, IdentityProfile, BulkDownloadIn, LabelColorIn
from app.routes.mailbox_roles import RoleIn, create_role, update_role, delete_role
from app.routes.mailboxes import set_grant, mailbox_summary, assignable_principals
from app.routes.access_groups import set_group_grant, GroupGrant
from app.routes.messages import list_messages, get_message, set_state, download_eml, download_selected_eml, download_attachment, all_attachments
from app.routes.users import update_user, revoke_ldap_cache
from app.dependencies import extra_permission, mailbox_permissions, may_bulk_send
from app.routes.integrations import external_state, external_label_color, bearer_token
from app.services.ldap_cache import authenticate_cached
from app.services.ldap_sync import reconcile_directory
from app.services.imap_sync import PrimaryMailboxUnavailable, sync_primary_mailbox
from app.security import token_hash
from app import worker

@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    admin=User(username='owner16',email='owner16@example.org',password_hash='x',role='admin',is_owner=True)
    user=User(username='user16',email='user16@example.org',password_hash='x',role='operator')
    other=User(username='other16',email='other16@example.org',password_hash='x',role='operator')
    def mkbox(name):
        return Mailbox(name=name,email_address=name+'@pec.example.org',imap_host='imap.invalid',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.invalid',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
    a,b=mkbox('alpha16'),mkbox('beta16')
    db.add_all([admin,user,other,a,b]);db.flush()
    grant=MailboxGrant(user_id=user.id,mailbox_id=a.id,can_read=True,can_send=True,can_manage=False)
    msg=Message(mailbox_id=a.id,subject='Open');done=Message(mailbox_id=a.id,subject='Done',workflow_state='managed');secret=Message(mailbox_id=b.id,subject='Other mailbox')
    db.add_all([grant,msg,done,secret]);db.commit()
    req=Request({'type':'http','method':'PATCH','path':'/api/v1/test','headers':[],'query_string':b'','client':('127.0.0.1',4000),'scheme':'http','server':('test',80)})
    try:yield SimpleNamespace(db=db,admin=admin,user=user,other=other,a=a,b=b,grant=grant,msg=msg,done=done,secret=secret,req=req)
    finally:db.close();engine.dispose()


def denied(fn,status=403):
    with pytest.raises(HTTPException) as error:fn()
    assert error.value.status_code==status


def test_role_assign_update_and_group_union(env):
    e=env; db=e.db
    assert extra_permission(db,e.user,e.a,'download') and extra_permission(db,e.user,e.a,'workflow')
    role=create_role(RoleIn(name='No file export',can_read=True,can_workflow=True),e.req,e.admin,db)
    set_grant(e.a.id,GrantIn(user_id=e.user.id,role_id=role['id']),e.req,e.admin,db)
    assert mailbox_permissions(db,e.user,e.a)==(True,False,False)
    assert extra_permission(db,e.user,e.a,'workflow') and not extra_permission(db,e.user,e.a,'download')
    group=AccessGroup(name='Roles',active=True);db.add(group);db.flush();db.add(GroupMember(group_id=group.id,user_id=e.other.id));db.commit()
    set_group_grant(group.id,GroupGrant(mailbox_id=e.a.id,role_id=role['id']),e.req,e.admin,db)
    assert extra_permission(db,e.other,e.a,'workflow')
    update_role(role['id'],RoleIn(name='Restricted',can_read=True,can_download=True),e.req,e.admin,db)
    assert not extra_permission(db,e.user,e.a,'workflow') and not extra_permission(db,e.other,e.a,'workflow')
    assert extra_permission(db,e.user,e.a,'download') and extra_permission(db,e.other,e.a,'download')
    group.active=False;db.commit();assert not extra_permission(db,e.other,e.a,'download')
    denied(lambda:delete_role(role['id'],e.req,e.admin,db),409)
    denied(lambda:update_role('builtin-readonly',RoleIn(name='Changed'),e.req,e.admin,db),409)


def test_workflow_without_send_and_no_download(env):
    e=env;db=e.db
    set_grant(e.a.id,GrantIn(user_id=e.user.id,can_read=True,can_send=False,can_download=False,can_workflow=True),e.req,e.admin,db)
    result=set_state(e.msg.id,StateIn(state='managed',confirmed=True,note='Resolved'),e.req,e.user,db)
    assert result['workflow_state']=='managed' and not mailbox_permissions(db,e.user,e.a)[1]
    for operation in (lambda:download_eml(e.msg.id,e.req,e.user,db),lambda:download_attachment(e.msg.id,0,e.req,e.user,db),lambda:all_attachments(e.msg.id,e.req,e.user,db),lambda:download_selected_eml(BulkDownloadIn(message_ids=[e.msg.id]),e.req,e.user,db)):
        denied(operation)
    e.user.role='readonly';db.commit()
    denied(lambda:set_state(e.msg.id,StateIn(state='unmanaged'),e.req,e.user,db))
    assert not may_bulk_send(db,e.user,e.a)


def test_role_cannot_bypass_assignment_or_mailbox_scope(env):
    e=env;db=e.db;e.a.mode='controlled';db.commit()
    set_grant(e.a.id,GrantIn(user_id=e.user.id,role_id='builtin-readwrite'),e.req,e.admin,db)
    assert list_messages(direction='inbound',user=e.user,db=db)['total']==0
    denied(lambda:get_message(e.msg.id,e.req,e.user,db))
    e.msg.assigned_to_user_id=e.user.id;db.commit()
    assert list_messages(direction='inbound',user=e.user,db=db)['total']==1
    denied(lambda:get_message(e.secret.id,e.req,e.user,db))


def test_read_audit_is_not_a_workflow_state(env):
    e=env;db=e.db
    detail=get_message(e.msg.id,e.req,e.user,db)
    assert 'is_read' not in detail and detail['workflow_state']=='unmanaged'
    assert db.scalar(select(func.count()).select_from(MessageRead))==0
    assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action=='message.read'))==1
    for state,message in [('unmanaged',e.msg),('managed',e.done)]:
        rows=list_messages(direction='inbound',state=state,user=e.user,db=db)
        assert rows['total']==1 and rows['items'][0]['id']==message.id and 'is_read' not in rows['items'][0]
    denied(lambda:list_messages(read_filter='unread',user=e.user,db=db),422)


def test_profile_privacy_and_directory_owned_fields(env):
    e=env;db=e.db
    profile=IdentityProfile(phone='123',fiscal_code='TEST-001',birth_date='1990-01-01',custom={'department':'IT'})
    out=update_user(e.user.id,UserUpdate(profile=profile),e.req,e.admin,db)
    assert out['profile']['birth_date']=='1990-01-01' and 'ldap_cache_hash' not in out
    e.grant.can_manage=True;db.add(MailboxGrant(user_id=e.other.id,mailbox_id=e.a.id,can_read=True));db.commit()
    # Global admins are implicit message assignees, not explicit mailbox grants.
    # Keep the privacy and ACL assertions precise; never accept an arbitrary count.
    outsider=User(username='outsider16',email='outsider16@example.org',password_hash='x',role='operator')
    disabled=User(username='disabled16',email='disabled16@example.org',password_hash='x',role='operator',active=False)
    db.add_all([outsider,disabled]);db.flush()
    db.add(MailboxGrant(user_id=disabled.id,mailbox_id=e.a.id,can_read=True));db.commit()
    principals=assignable_principals(e.a.id,kind='user',q='',limit=25,offset=0,user=e.user,db=db)
    expected={e.user.id,e.other.id,e.admin.id}
    assert principals['total']==len(expected)
    assert {x['id'] for x in principals['items']}==expected
    private_fields={'profile','ldap_cache_expires_at','ldap_cache_hash','password_hash','totp_secret_encrypted','ldap_dn'}
    assert all(not private_fields.intersection(x) for x in principals['items'])
    assert assignable_principals(e.a.id,kind='user',q=e.admin.username,limit=25,offset=0,user=e.user,db=db)['total']==1
    denied(lambda:assignable_principals(e.a.id,kind='user',q='',limit=25,offset=0,user=outsider,db=db))
    denied(lambda:set_grant(e.a.id,GrantIn(user_id=e.admin.id,can_read=True),e.req,e.admin,db),409)
    assert db.scalar(select(MailboxGrant.id).where(MailboxGrant.mailbox_id==e.a.id,MailboxGrant.user_id==e.admin.id)) is None
    e.user.account_source='ldap';db.commit()
    denied(lambda:update_user(e.user.id,UserUpdate(profile=profile),e.req,e.admin,db),409)
    with pytest.raises(ValidationError):IdentityProfile(custom={'bad key':'x'})


def directory(e):
    e.user.account_source='ldap';e.user.ldap_dn='cn=test,dc=example,dc=org';e.user.totp_secret_encrypted='test-enrollment'
    cfg=LdapConfiguration(id=1,enabled=True,host='ldap.invalid',cache_hours=2,profile_attribute_mapping={'phone':'telephoneNumber','custom.department':'department'},max_deletion_percent=100)
    e.db.add(cfg);e.db.commit()
    return cfg


def test_ldap_mapping_preserves_administrative_disable(env):
    e=env;cfg=directory(e)
    update_user(e.user.id,UserUpdate(active=False),authorize(e.db,e.admin,e.user.id,'deactivate'),e.admin,e.db)
    entries=[{'dn':e.user.ldap_dn,'attributes':{'sAMAccountName':e.user.username,'mail':e.user.email,'givenName':'Test','sn':'User','telephoneNumber':'123','department':'IT'}}]
    reconcile_directory(e.db,cfg,entries,[],actor=e.admin,request=e.req)
    assert not e.user.active and e.user.admin_disabled and e.user.profile['custom']['department']=='IT'
    assert e.user.profile['phone']=='123'
    update_user(e.user.id,UserUpdate(active=True),e.req,e.admin,e.db)
    assert e.user.active and not e.user.admin_disabled


def test_cache_only_on_network_failure_no_sliding_and_revoke(env):
    e=env;cfg=directory(e);pwd='example-test-password'
    with patch('app.services.ldap_cache.server_unreachable',return_value=False),patch('app.services.ldap_directory.authenticate',return_value=True):
        assert authenticate_cached(e.db,cfg,e.user,pwd)==(True,False)
    expiry=e.user.ldap_cache_expires_at
    assert e.user.ldap_cache_hash.startswith('$argon2id$') and pwd not in e.user.ldap_cache_hash
    with patch('app.services.ldap_cache.server_unreachable',return_value=True),patch('app.services.ldap_directory.authenticate') as bind:
        assert authenticate_cached(e.db,cfg,e.user,pwd)==(True,True)
        assert authenticate_cached(e.db,cfg,e.user,'wrong-password')==(False,False)
        assert not bind.called and expiry==e.user.ldap_cache_expires_at
    # Reachable TLS/bind failure must not fall back to the old verifier.
    with patch('app.services.ldap_cache.server_unreachable',return_value=False),patch('app.services.ldap_directory.authenticate',return_value=False):
        assert authenticate_cached(e.db,cfg,e.user,pwd)==(False,False)
    assert e.user.ldap_cache_hash is None
    with patch('app.services.ldap_cache.server_unreachable',return_value=False),patch('app.services.ldap_directory.authenticate',return_value=True):
        authenticate_cached(e.db,cfg,e.user,pwd)
    e.db.add(Session(user_id=e.user.id,token_hash='test-token',csrf_hash='test-csrf',expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
    e.db.commit();revoke_ldap_cache(e.user.id,e.req,e.admin,e.db)
    assert e.user.ldap_cache_hash is None and e.db.scalar(select(Session.id).where(Session.user_id==e.user.id)) is None


def test_ldap_cache_admin_excluded_and_scope_validation(env):
    from app.routes.ldap_directory import DirectorySettings
    e=env;cfg=directory(e);e.user.role='admin';e.db.commit()
    with patch('app.services.ldap_cache.server_unreachable',return_value=True) as offline,patch('app.services.ldap_directory.authenticate',return_value=False):
        assert authenticate_cached(e.db,cfg,e.user,'example-test-password')==(False,False)
        assert not offline.called
    assert e.user.ldap_cache_hash is None
    params=dict(host='ldap.invalid',bind_dn='cn=bind',users_base_dn='dc=example',groups_base_dn='dc=example')
    with pytest.raises(ValidationError):DirectorySettings(**params,profile_attribute_mapping={'custom.pwd':'unicodePwd'})
    with pytest.raises(ValidationError):DirectorySettings(**params,cache_hours=25)
    with pytest.raises(ValidationError):DirectorySettings(**params,users_scope='invalid')
    assert DirectorySettings(**params,users_scope='level',groups_scope='base').users_scope=='level'


def test_offline_after_three_failed_accesses_and_recovers(env):
    e=env;db=e.db;e.b.active=False;db.commit()
    # Exercise the real worker and mailbox_session SQLite path on the SAME
    # isolated engine. mailbox_session imports SessionLocal from app.database,
    # not from app.worker. Do not stub away the lock/session context manager.
    from app import database
    from app.services import worker_guard
    with patch.object(worker,'SessionLocal',return_value=nullcontext(db)), \
         patch.object(database,'SessionLocal',return_value=nullcontext(db)) as mailbox_factory, \
         patch.object(worker_guard,'engine',db.bind), \
         patch.object(worker,'sync_mailbox',side_effect=PrimaryMailboxUnavailable('test')) as sync, \
         patch.object(worker,'create_notifications'),patch.object(worker,'monitor_quotas'), \
         patch.object(worker,'process_outbox'),patch.object(worker,'process_bulk_campaign'), \
         patch.object(worker,'process_push'), \
         patch('app.cli.reconcile_campaigns.automatic_reconciliation',return_value=('',0)), \
         patch.object(worker,'_last_reconcile',0.0),patch.object(worker,'_reconcile_cursor',''):
        for n in (1,2,3):
            e.a.last_sync_at=None;db.commit();assert worker.run_once() is True
            assert e.a.consecutive_access_failures==n
            assert mailbox_summary(e.user,db)['offline_count']==int(n>=3)
            assert mailbox_summary(e.other,db)['offline_count']==0
        assert mailbox_factory.call_count==3 and sync.call_count==3
        assert all(call.args[0] is db and call.args[1].id==e.a.id for call in sync.call_args_list)
        assert e.b.consecutive_access_failures==0
    # A successful select, even when a subsequent metadata error occurs, clears offline.
    conn=SimpleNamespace(select=lambda *args,**kwargs:('OK',[]),response=lambda *args:('UIDVALIDITY',[]),logout=lambda:None)
    with patch('app.services.imap_sync.imap_connect',return_value=conn):
        with pytest.raises(RuntimeError):sync_primary_mailbox(db,e.a)
    db.rollback();assert e.a.consecutive_access_failures==0 and mailbox_summary(e.user,db)['offline_count']==0


def test_api_manage_scope_and_shared_label_protection(env):
    e=env;db=e.db
    raw='mp_'+'a'*40;token=ApiToken(label='Scoped',token_hash=token_hash(raw),mailbox_ids=[e.a.id],scopes=['manage'],created_by_id=e.admin.id)
    db.add(token);db.commit()
    assert bearer_token('Bearer '+raw,db).id==token.id
    result=external_state(e.msg.id,StateIn(state='managed',confirmed=True,note='API test'),e.req,token,db)
    assert result['workflow_state']=='managed'
    denied(lambda:external_state(e.secret.id,StateIn(state='unmanaged'),e.req,token,db))
    label=Label(mailbox_id=e.a.id,name='Shared');db.add(label);db.flush();db.add(LabelMailbox(label_id=label.id,mailbox_id=e.b.id));db.commit()
    denied(lambda:external_label_color(e.a.id,label.id,LabelColorIn(color='#123456'),e.req,token,db))
    token.scopes=['read'];db.commit();denied(lambda:external_state(e.msg.id,StateIn(state='unmanaged'),e.req,token,db))
    e.admin.active=False;db.commit();denied(lambda:bearer_token('Bearer '+raw,db),401)
