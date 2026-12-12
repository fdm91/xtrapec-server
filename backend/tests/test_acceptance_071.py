"""0.7.1: synthetic credentials and signature policies; no real mail."""
from datetime import datetime,timedelta,timezone
import pytest
from fastapi import HTTPException,Response
from starlette.requests import Request
from sqlalchemy import select
from app.routes import users,auth,recovery,composition
from app.models import User,Session,GroupMailboxGrant,MailSignature,SignatureBinding
from app.schemas import UserIn,PasswordIn,LoginIn
from app.security import token_hash,verify_password
from app.dependencies import current_user
from app.services.signatures import signature_selection,selected_signature
from admin_proof_helper import authorize
from test_collaboration_040 import lab

TEMP='Temporary-123!'
NEW='Personal-456!'

def req(path,method='GET',token='synthetic-session',csrf='synthetic-csrf'):
    return Request({'type':'http','method':method,'path':'/api/v1'+path,'headers':[(b'cookie',('mp_session='+token).encode()),(b'x-csrf-token',csrf.encode())],'client':('127.0.0.1',1234),'scheme':'https','server':('test.example.org',443)})

def session_for(db,user):
    db.add(Session(user_id=user.id,token_hash=token_hash('synthetic-session'),csrf_hash=token_hash('synthetic-csrf'),expires_at=datetime.now(timezone.utc)+timedelta(hours=1),mfa_pending=False,mfa_methods=[]));db.commit()

def test_temporary_password_for_created_local_user(lab):
    db,admin,alice,bob,box,group,msg,requests,_=lab
    out=users.create_user(UserIn(username='temporary',email='temporary@example.org',first_name='Temp',last_name='User',password=TEMP),requests[2],admin,db)
    user=db.get(User,out['id']);assert user.password_change_required
    resp=Response();logged=auth.login(LoginIn(username=user.username,password=TEMP,remember_me=True),resp,req('/auth/login','POST'),db)
    assert logged['user']['password_change_required'];assert not db.scalar(select(Session).where(Session.user_id==user.id)).remembered
    session_for(db,user)
    for path,method in [('/mailboxes','GET'),('/messages','GET'),('/auth/preferences','PATCH'),('/users','GET'),('/auth/passkeys/register/begin','POST')]:
        with pytest.raises(HTTPException) as e:current_user(req(path,method),db)
        assert e.value.status_code==403
    r=req('/auth/me');assert auth.me(r,current_user(r,db),db)['user']['password_change_required']
    r=req('/auth/password','POST');current_user(r,db)
    with pytest.raises(HTTPException) as e:auth.password(PasswordIn(current_password=TEMP,new_password=TEMP),r,user,db)
    assert e.value.status_code==422;db.rollback()
    r=req('/auth/password','POST');current_user(r,db)
    with pytest.raises(HTTPException) as e:auth.password(PasswordIn(current_password=TEMP,new_password='weakpassword'),r,user,db)
    assert e.value.status_code==422;db.rollback()
    r=req('/auth/password','POST');current_user(r,db)
    auth.password(PasswordIn(current_password=TEMP,new_password=NEW),r,user,db)
    assert not user.password_change_required and verify_password(NEW,user.password_hash)
    assert current_user(req('/messages'),db).id==user.id
    assert len(list(db.scalars(select(Session).where(Session.user_id==user.id))))==1
    assert not alice.password_change_required

def test_admin_reset_requires_new_password_and_revokes_sessions(lab):
    db,admin,alice,bob,box,group,msg,requests,_=lab
    verified=authorize(db,admin,alice.id,'reset-password')
    recovery.admin_password(alice.id,recovery.AdminPassword(new_password=TEMP),verified,admin,db)
    assert alice.password_change_required and verify_password(TEMP,alice.password_hash)
    assert not list(db.scalars(select(Session).where(Session.user_id==alice.id)))
    with pytest.raises(HTTPException):recovery.admin_password(alice.id,recovery.AdminPassword(new_password=NEW),verified,admin,db)
    db.rollback();assert verify_password(TEMP,alice.password_hash)

def test_group_and_mailbox_forced_signatures_block_personal_default(lab):
    db,admin,alice,bob,box,group,msg,requests,_=lab
    grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group.id));grant.can_reply_only=True
    personal=MailSignature(user_id=alice.id,name='Personal',format='text',body='Personal');forced=MailSignature(mailbox_id=box.id,name='Required',format='text',body='Required');db.add_all([personal,forced]);db.commit()
    assert composition.default_signature(box.id,composition.BindingIn(signature_id=personal.id),requests[0],alice,db)['default_id']==personal.id
    for scope,principal in [('group',group.id),('all','*')]:
        composition.set_binding(box.id,scope,principal,composition.BindingIn(signature_id=forced.id),requests[2],admin,db)
        assert signature_selection(db,alice,box)=={'forced_id':forced.id,'default_id':None}
        assert selected_signature(db,alice,box,None).id==forced.id
        for value in (personal.id,None):
            with pytest.raises(HTTPException) as e:composition.default_signature(box.id,composition.BindingIn(signature_id=value),requests[0],alice,db)
            assert e.value.status_code==403;db.rollback()
        composition.set_binding(box.id,scope,principal,composition.BindingIn(signature_id=None),requests[2],admin,db)
        assert signature_selection(db,alice,box)['default_id']==personal.id

def test_mfa_precedes_password_and_csrf_is_still_required(lab):
    db,admin,alice,bob,box,group,msg,requests,_=lab
    alice.password_change_required=True;alice.mfa_required=True;db.commit();session_for(db,alice)
    for path in ('/messages','/auth/password'):
        with pytest.raises(HTTPException) as e:current_user(req(path,'POST'),db)
        assert e.value.status_code==403 and 'MFA' in e.value.detail
    assert current_user(req('/auth/mfa/setup','POST'),db).id==alice.id
    alice.mfa_required=False;db.commit()
    with pytest.raises(HTTPException) as e:current_user(req('/auth/password','POST',csrf='incorrect'),db)
    assert e.value.status_code==403 and 'CSRF' in e.value.detail


def test_legacy_backup_password_flag_defaults_and_current_schema(lab):
    from app.services.backup_format import legacy_defaults,SCHEMA,ENCRYPTED_SCHEMAS
    assert SCHEMA=='038_provider_retention'
    assert '033_signature_audience' in ENCRYPTED_SCHEMAS
    assert legacy_defaults('users','033_signature_audience')=={'password_change_required':False}
    assert 'password_change_required' not in legacy_defaults('users',SCHEMA)
