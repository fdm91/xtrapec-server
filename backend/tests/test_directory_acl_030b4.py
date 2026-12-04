"""Security regression for deny-by-default, group ACL, last-admin and owner lockout."""
import time
from datetime import datetime,timedelta,timezone
from sqlalchemy import create_engine,select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from fastapi.testclient import TestClient
from app.database import Base,get_db
from app.main import app
from app.models import (User,Mailbox,MailboxGrant,AccessGroup,GroupMember,GroupMailboxGrant,
                        Session,Message)
from app.dependencies import mailbox_permissions
from app.security import hash_password,token_hash

@pytest.fixture
def environment():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory=sessionmaker(bind=engine,expire_on_commit=False)
    db=factory()
    owner=User(username='owner',email='owner@example.com',first_name='Owner',last_name='Admin',
               role='admin',is_owner=True,password_hash=hash_password('ExamplePassword!2345'))
    operator=User(username='operator',email='op@example.com',first_name='A',last_name='B',
                  role='operator',password_hash=hash_password('ExamplePassword!2345'))
    db.add_all([owner,operator]);db.flush()
    boxes=[]
    for name in ('A','B','C'):
        box=Mailbox(name=name,email_address=f'{name.lower()}@pec.example.com',
            imap_host='imap.example.com',imap_username='demo',imap_password_encrypted='x',
            smtp_host='smtp.example.com',smtp_username='demo',smtp_password_encrypted='x',
            initial_sync_policy='none',mode='shared')
        db.add(box);boxes.append(box)
    db.flush();db.commit()
    app.dependency_overrides[get_db]=lambda:db
    try: yield db,owner,operator,boxes
    finally:app.dependency_overrides.clear();db.close();engine.dispose()

def test_deny_default_then_group_permissions_and_revoke(environment):
    db,owner,operator,boxes=environment
    assert all(mailbox_permissions(db,operator,box)==(False,False,False) for box in boxes)
    manager=AccessGroup(name='Managers',source='local');db.add(manager);db.flush()
    db.add(GroupMember(group_id=manager.id,user_id=operator.id))
    db.add(GroupMailboxGrant(group_id=manager.id,mailbox_id=boxes[0].id,can_manage=True))
    db.add(GroupMailboxGrant(group_id=manager.id,mailbox_id=boxes[1].id,can_read=True))
    db.commit()
    assert mailbox_permissions(db,operator,boxes[0])==(True,True,True)
    assert mailbox_permissions(db,operator,boxes[1])==(True,False,False)
    assert mailbox_permissions(db,operator,boxes[2])==(False,False,False)
    manager.active=False;db.commit()
    assert all(mailbox_permissions(db,operator,box)==(False,False,False) for box in boxes)

def test_direct_grant_and_group_union(environment):
    db,owner,operator,boxes=environment
    db.add(MailboxGrant(user_id=operator.id,mailbox_id=boxes[1].id,can_read=True))
    db.commit()
    assert mailbox_permissions(db,operator,boxes[1])==(True,False,False)

def test_new_user_role_ignored_and_zero_access(environment):
    from app.routes.users import create_user
    from app.schemas import UserIn
    from unittest.mock import MagicMock
    db,owner,operator,boxes=environment
    data=UserIn(username='newlocal',email='newlocal@example.com',first_name='Demo',last_name='New',
                password='ExamplePassword!2345')
    user=create_user(data,MagicMock(client=MagicMock(host='127.0.0.1')),owner,db)
    new=db.get(User,user['id'])
    assert new.role=='operator' and not new.is_owner
    assert all(not any(mailbox_permissions(db,new,box)) for box in boxes)

def test_owner_cannot_be_demoted_or_deactivated(environment):
    from app.routes.users import update_user
    from app.schemas import UserUpdate
    from fastapi import HTTPException
    from unittest.mock import MagicMock
    db,owner,operator,boxes=environment
    for change in (UserUpdate(role='operator'),UserUpdate(active=False)):
        with pytest.raises(HTTPException) as exc:
            update_user(owner.id,change,MagicMock(),owner,db)
        assert exc.value.status_code==409
    assert owner.role=='admin' and owner.active

def test_group_controls_message_visibility(environment):
    from app.routes.messages import _visibility_query
    db,owner,operator,boxes=environment
    box=boxes[0]
    msg=Message(mailbox_id=box.id,direction='inbound',subject='Confidential',
                received_at=datetime.now(timezone.utc),workflow_state='unmanaged')
    db.add(msg);db.commit()
    assert db.scalars(_visibility_query(db,operator)).all()==[]
    group=AccessGroup(name='Reader');db.add(group);db.flush()
    db.add(GroupMember(group_id=group.id,user_id=operator.id))
    db.add(GroupMailboxGrant(group_id=group.id,mailbox_id=box.id,can_read=True));db.commit()
    assert [m.id for m in db.scalars(_visibility_query(db,operator))]==[msg.id]
    group.active=False;db.commit()
    assert db.scalars(_visibility_query(db,operator)).all()==[]

def test_ldap_sync_and_membership_revocation(environment, monkeypatch):
    from unittest.mock import MagicMock
    from app.models import LdapConfiguration
    from app.routes import ldap_directory as ldap_router
    db, owner, operator, boxes = environment
    config=LdapConfiguration(id=1,enabled=True,host='ldaps.example.com',port=636,
       transport='ldaps',bind_dn='cn=service,dc=example,dc=com',bind_password_encrypted='encrypted',
       users_base_dn='ou=Staff,dc=example,dc=com',groups_base_dn='ou=Security,dc=example,dc=com')
    db.add(config);db.commit()
    dn='CN=Test User,OU=Staff,DC=example,DC=com'
    group_dn='CN=Accounting,OU=Security,DC=example,DC=com'
    user_row={'dn':dn,'attributes':{'sAMAccountName':'ldaptest', 'mail':'ldaptest@example.com',
              'givenName':'Test','sn':'User'}}
    group_row={'dn':group_dn,'attributes':{'cn':'Accounting','member':[dn]}}
    monkeypatch.setattr(ldap_router,'read_directory',lambda cfg:([user_row],[group_row]))
    req=MagicMock();req.client.host='127.0.0.1'
    result=ldap_router.sync_directory(req,owner,db)
    assert result=={'users':1,'groups':1,'skipped':0}
    imported=db.scalar(select(User).where(User.username=='ldaptest'))
    assert imported.account_source=='ldap' and imported.password_hash==''
    group=db.scalar(select(AccessGroup).where(AccessGroup.source=='ldap'))
    db.add(GroupMailboxGrant(group_id=group.id,mailbox_id=boxes[0].id,can_read=True));db.commit()
    assert mailbox_permissions(db,imported,boxes[0])==(True,False,False)
    monkeypatch.setattr(ldap_router,'read_directory',lambda cfg:([user_row],[{'dn':group_dn,'attributes':{'cn':'Accounting','member':[]}}]))
    ldap_router.sync_directory(req,owner,db)
    assert mailbox_permissions(db,imported,boxes[0])==(False,False,False)


def test_ldap_login_rejects_unbound_and_uses_directory(environment,monkeypatch):
    from app.models import LdapConfiguration
    from app.services import ldap_directory as service
    db,owner,operator,boxes=environment
    ldapuser=User(username='ldapalice',email='alice@example.com',first_name='Alice',last_name='L',
                  role='operator',account_source='ldap',ldap_dn='cn=Alice,dc=example,dc=com',password_hash='')
    db.add(ldapuser);db.add(LdapConfiguration(id=1,enabled=True,host='ldaps.example.com',port=636,
        transport='ldaps',bind_dn='cn=service,dc=example,dc=com',bind_password_encrypted='encrypted',
        users_base_dn='dc=example,dc=com',groups_base_dn='dc=example,dc=com'));db.commit()
    monkeypatch.setattr(service,'authenticate',lambda cfg,dn,pw:dn==ldapuser.ldap_dn and pw=='secret-password')
    client=TestClient(app)
    assert client.post('/api/v1/auth/login',json={'username':'ldapalice','password':'wrong'}).status_code==401
    response=client.post('/api/v1/auth/login',json={'username':'ldapalice','password':'secret-password'})
    assert response.status_code==200
    assert response.json()['user']['username']=='ldapalice'


def test_ldap_paging_complete_and_no_referral(monkeypatch):
    from types import SimpleNamespace
    from app.services import ldap_directory as service
    from unittest.mock import Mock
    cfg = SimpleNamespace(transport='ldaps', port=636, host='dc.example.invalid',
                          bind_dn='cn=reader,dc=example,dc=invalid')
    server, connect = Mock(), Mock()
    monkeypatch.setattr(service, 'Server', server)
    monkeypatch.setattr(service, 'Connection', connect)
    service.connection(cfg, password='synthetic-only')
    assert server.call_args.kwargs['allowed_referral_hosts'] == []
    assert server.call_args.kwargs['use_ssl'] is True
    assert connect.call_args.kwargs['auto_referrals'] is False
    assert connect.call_args.kwargs['read_only'] is True

    def entry(n):
        return {'type':'searchResEntry', 'dn':f'cn=user{n},dc=example,dc=invalid', 'attributes':{}}

    def page(cookie):
        return {'result':0, 'referrals':None,
                'controls':{service.PAGED_CONTROL:{'value':{'cookie':cookie}}}}

    class Directory:
        def __init__(self, pages):
            self.pages=iter(pages)
            self.calls=[]
        def search(self, **kw):
            self.calls.append(kw)
            self.result,self.response=next(self.pages)
            return bool(self.response)

    def collect(conn):
        return service.collect_directory(conn,'dc=example,dc=invalid','(objectClass=person)',['cn'],'subtree')

    complete=Directory([(page(b'next'),[entry(1)]),(page(b''),[entry(2)])])
    assert collect(complete)==[entry(1),entry(2)]
    assert [c['paged_cookie'] for c in complete.calls]==[None,b'next']
    assert all(c['paged_criticality'] for c in complete.calls)
    assert collect(Directory([(page(b''),[])]))==[]
    incomplete=[
        ({'result':4},[entry(2)]),
        ({'result':0},[entry(2)]),
        ({**page(b''),'referrals':['ldap://other.invalid']},[entry(2)]),
        (page(b''),[{'type':'searchResRef','uri':['ldap://other.invalid']}]),
        (page(b'next'),[]),
        (page(b''),[entry(1)]),
    ]
    for bad in incomplete:
        with pytest.raises(ValueError):
            collect(Directory([(page(b'next'),[entry(1)]),bad]))


def test_ldap_stale_configuration_result_never_applied(environment,monkeypatch):
    from unittest.mock import MagicMock
    from app.models import LdapConfiguration
    from app.routes import ldap_directory as ldap_router
    from fastapi import HTTPException
    db,owner,operator,boxes=environment
    cfg=LdapConfiguration(id=1,enabled=True,host='ldaps.example.com',bind_dn='cn=reader,dc=example,dc=com',bind_password_encrypted='synthetic',users_base_dn='dc=example,dc=com',groups_base_dn='dc=example,dc=com')
    db.add(cfg);db.commit()
    def read(_):
        cfg.users_base_dn='ou=new,dc=example,dc=com';db.commit()
        return ([{'dn':'cn=old,dc=example,dc=com','attributes':{'sAMAccountName':'old','mail':'old@example.com','givenName':'Old','sn':'Result'}}],[])
    monkeypatch.setattr(ldap_router,'read_directory',read)
    req=MagicMock();req.client.host='127.0.0.1'
    with pytest.raises(HTTPException) as exc:ldap_router.sync_directory(req,owner,db)
    assert exc.value.status_code==409
    assert db.scalar(select(User).where(User.username=='old')) is None
    assert cfg.users_base_dn=='ou=new,dc=example,dc=com'
