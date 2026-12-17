"""beta.11 regression coverage: bulk permissions are fail-closed, local identity edits,
private contacts and mailbox quota snapshots. Never touches a live provider.
"""
import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxGrant, AccessGroup, GroupMember,
                        GroupMailboxGrant, Contact, MailboxQuotaSnapshot)
from app.dependencies import may_bulk_send, need_bulk_send
from app.routes.bulk_campaigns import list_campaigns, preview, PrepareIn
from app.routes.contacts import resolve_contact_names, resolve_contact_details, ContactResolveIn
from app.routes.mailboxes import visible_quota
from app.routes.users import update_user
from app.schemas import UserUpdate

@pytest.fixture
def env():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    admin=User(username='owner11',email='owner11@example.org',password_hash='x',role='admin',is_owner=True)
    operator=User(username='user11',email='user11@example.org',password_hash='x',role='operator')
    other=User(username='other11',email='other11@example.org',password_hash='x',role='operator')
    db.add_all([admin,operator,other]);db.flush()
    mailbox=Mailbox(name='Box11',email_address='box11@pec.example.org',imap_host='imap.invalid',
        imap_username='x',imap_password_encrypted='x',smtp_host='smtp.invalid',
        smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
    db.add(mailbox);db.flush()
    grant=MailboxGrant(user_id=operator.id,mailbox_id=mailbox.id,can_read=True,can_send=True,can_manage=True)
    db.add(grant);db.commit()
    try:yield db,admin,operator,other,mailbox,grant
    finally:db.close();engine.dispose()

def test_manager_cannot_bulk_send_without_explicit_permission(env):
    db,admin,operator,other,box,grant=env
    assert may_bulk_send(db,operator,box) is False
    with pytest.raises(HTTPException) as err:need_bulk_send(db,operator,box.id)
    assert err.value.status_code==403
    data=PrepareIn(mailbox_id=box.id,name='Test',source_format='text',
                   content='a@example.org',subject_template='Notice',body_template='Body')
    with pytest.raises(HTTPException) as error:preview(data,user=operator,db=db)
    assert error.value.status_code==403
    assert list_campaigns(offset=0,limit=25,user=operator,db=db)['total']==0
    assert may_bulk_send(db,admin,box) is True

def test_user_permission_requires_send_and_can_be_revoked_immediately(env):
    db,admin,operator,other,box,grant=env
    grant.can_bulk_send=True;db.commit()
    assert may_bulk_send(db,operator,box)
    grant.can_send=False;grant.can_manage=False;db.commit()
    assert not may_bulk_send(db,operator,box)
    grant.can_send=True;db.commit()
    assert may_bulk_send(db,operator,box)
    grant.can_bulk_send=False;db.commit()
    assert not may_bulk_send(db,operator,box)

def test_group_bulk_permission_revocation_is_immediate(env):
    db,admin,operator,other,box,grant=env
    grp=AccessGroup(name='SendGroup11',active=True)
    db.add(grp);db.flush()
    db.add(GroupMember(group_id=grp.id,user_id=operator.id))
    g=GroupMailboxGrant(group_id=grp.id,mailbox_id=box.id,can_bulk_send=True)
    db.add(g);db.commit()
    assert may_bulk_send(db,operator,box)
    grp.active=False;db.commit()
    assert not may_bulk_send(db,operator,box)
    grp.active=True;db.commit()
    assert may_bulk_send(db,operator,box)
    db.delete(g);db.commit()
    assert not may_bulk_send(db,operator,box)
    operator.role='readonly';grant.can_bulk_send=True;db.commit()
    assert not may_bulk_send(db,operator,box)

def test_local_user_identity_edit_and_owner_protection(env):
    db,admin,operator,other,box,grant=env
    req=Request({'type':'http','method':'PATCH','path':'/api/v1/users','headers':[],'query_string':b'',
                 'client':('127.0.0.1',4319),'scheme':'http','server':('test',80)})
    out=update_user(operator.id,UserUpdate(username='NewUser11',email='NewUser11@example.org',
        first_name='Franco',last_name='Rosso'),req,admin,db)
    assert out['username']=='newuser11' and out['email']=='newuser11@example.org'
    assert out['first_name']=='Franco'
    with pytest.raises(HTTPException) as err:update_user(operator.id,UserUpdate(email=other.email),req,admin,db)
    assert err.value.status_code==409
    with pytest.raises(HTTPException) as err:update_user(admin.id,UserUpdate(active=False),req,admin,db)
    assert err.value.status_code==409
    operator.account_source='ldap';db.commit()
    with pytest.raises(HTTPException) as err:update_user(operator.id,UserUpdate(username='ldap-edit'),req,admin,db)
    assert err.value.status_code==409

def test_contact_resolver_private_and_quota_visible_only(env):
    db,admin,operator,other,box,grant=env
    db.add(Contact(owner_id=operator.id,name='Nome in rubrica',email='sender@pec.example.org'))
    db.add(Contact(owner_id=other.id,name='Privato',email='private@pec.example.org'))
    db.add(MailboxQuotaSnapshot(mailbox_id=box.id,supported=True,used_kib=80,limit_kib=100,percent=80))
    db.commit()
    names=resolve_contact_names(ContactResolveIn(emails=['sender@pec.example.org','private@pec.example.org']),operator,db)
    assert names=={'sender@pec.example.org':'Nome in rubrica'}
    details=resolve_contact_details(ContactResolveIn(emails=['sender@pec.example.org','private@pec.example.org']),operator,db)
    assert list(details)==['sender@pec.example.org'] and details['sender@pec.example.org']['name']=='Nome in rubrica'
    assert visible_quota(operator,db)[0]['quota']['percent']==80
    assert visible_quota(other,db)==[]
