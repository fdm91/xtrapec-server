"""0.7.0 targeted regression on synthetic data."""
import time
from datetime import datetime,timedelta,timezone
from sqlalchemy import select,text
from fastapi import HTTPException
import pytest
from test_collaboration_040 import lab
from admin_proof_helper import authorize,setup_actor,request
from app.routes import admin_actions,composition,users,recovery
from app.models import MailSignature,SignatureAudience,MailboxGrant,GroupMailboxGrant,GroupMember,LoginChallenge,Session
from app.schemas import UserUpdate
from app.services.mfa import code_for_counter
from app.services.signatures import selected_signature,rendered_body,available_query
from app.services.backup_format import decode_row,SCHEMA

def test_admin_proof_bound_and_single_use(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    session,secret=setup_actor(db,admin);r=request(session)
    with pytest.raises(HTTPException):users.update_user(alice.id,UserUpdate(active=False),r,admin,db)
    db.rollback()
    challenge=admin_actions.begin(admin_actions.BeginAction(target_id=alice.id,action='deactivate'),r,admin,db)
    otp=code_for_counter(secret,int(time.time())//30)
    def data(target,action,token=None):return admin_actions.VerifyAction(target_id=target,action=action,challenge_token=token or challenge['challenge_token'],method='totp',code=otp)
    for target,action in ((bob.id,'deactivate'),(alice.id,'retire')):
        with pytest.raises(HTTPException):admin_actions.verify(data(target,action),r,admin,db)
        db.rollback()
    proof=admin_actions.verify(data(alice.id,'deactivate'),r,admin,db)['proof'];verified=request(session,proof)
    for target,action in ((bob.id,'deactivate'),(alice.id,'retire')):
        with pytest.raises(HTTPException):admin_actions.consume(db,verified,admin,target,action)
        db.rollback()
    other=Session(user_id=admin.id,token_hash='b'*64,csrf_hash='c'*64,mfa_methods=['totp'],mfa_verified=True,expires_at=datetime.now(timezone.utc)+timedelta(hours=1));db.add(other);db.commit()
    with pytest.raises(HTTPException):admin_actions.consume(db,request(other,proof),admin,alice.id,'deactivate')
    db.rollback()
    users.update_user(alice.id,UserUpdate(active=False),verified,admin,db);assert not alice.active
    with pytest.raises(HTTPException):admin_actions.consume(db,verified,admin,alice.id,'deactivate')
    db.rollback()
    new=admin_actions.begin(admin_actions.BeginAction(target_id=bob.id,action='deactivate'),r,admin,db)
    with pytest.raises(HTTPException):admin_actions.verify(data(bob.id,'deactivate',new['challenge_token']),r,admin,db)
    assert bob.active

def test_admin_proof_expiry_and_recent_session_not_enough(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    proof=authorize(db,admin,alice.id,'reset-mfa')
    row=db.scalar(select(LoginChallenge).where(LoginChallenge.purpose=='admin_verified'));row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    with pytest.raises(HTTPException):recovery.admin_mfa(alice.id,proof,admin,db)
    db.rollback()
    with pytest.raises(HTTPException):recovery.admin_mfa(alice.id,request(proof.state.session),admin,db)
    db.rollback()
    recovery.admin_mfa(alice.id,authorize(db,admin,alice.id,'reset-mfa'),admin,db)
    assert alice.mfa_reenroll_required

def test_manager_signature_distribution_and_html_safe_fields(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==alice.id,MailboxGrant.mailbox_id==box.id));grant.can_reply_only=False;grant.can_manage=True;grant.can_send=True
    alice.first_name='<b>Alice</b>';alice.last_name='Smith';alice.profile={'custom':{'department':'A&B'}};db.commit()
    from app.routes.mailboxes import assignable_principals
    assert bob.id in {r['id'] for r in assignable_principals(box.id,kind='user',limit=25,offset=0,user=alice,db=db,purpose='signature')['items']}
    with pytest.raises(HTTPException):assignable_principals(box.id,kind='user',limit=25,offset=0,user=bob,db=db,purpose='signature')
    data=composition.SignatureIn(name='Company',format='html',body='<p>${first_name} ${last_name} ${custom.department}</p>',restricted=True,audiences=[composition.AudienceIn(scope='user',principal_id=alice.id)])
    row=composition.create_signature('mailbox',box.id,data,req[0],alice,db);sid=row['id'];assert row['restricted'] and len(row['audiences'])==1
    assert db.scalar(select(SignatureAudience).where(SignatureAudience.signature_id==sid))
    assert selected_signature(db,alice,box,sid).id==sid
    with pytest.raises(HTTPException):selected_signature(db,bob,box,sid)
    plain,html=rendered_body('Hi',selected_signature(db,alice,box,sid),user=alice);assert '&lt;b&gt;Alice&lt;/b&gt;' in html and 'A&amp;B' in html
    assert '<b>Alice</b>' in plain
    with pytest.raises(HTTPException):composition.create_signature('user',bob.id,data,req[0],alice,db)
    db.rollback()
    with pytest.raises(HTTPException):composition.create_signature('mailbox',box.id,composition.SignatureIn(name='bad',format='html',body='<a href="${email}">hello</a>'),req[0],alice,db)
    db.rollback()
    composition.set_binding(box.id,'user',bob.id,composition.BindingIn(signature_id=sid),req[0],alice,db)
    assert selected_signature(db,bob,box,None).id==sid
    assert [r['id'] for r in composition.available_signatures(box.id,bob,db)]==[sid]
    composition.set_binding(box.id,'user',bob.id,composition.BindingIn(signature_id=None),req[0],alice,db)
    data.audiences=[];composition.update_signature('mailbox',box.id,sid,data,req[0],alice,db)
    assert not db.scalar(available_query(db,alice,box).where(MailSignature.id==sid))
    with pytest.raises(HTTPException):composition.create_signature('mailbox',box.id,data,req[1],bob,db)

def test_signature_audience_group_and_legacy_ciphertext(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    gg=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group.id));gg.can_reply_only=True;db.commit()
    data=composition.SignatureIn(name='Group',body='${email}',restricted=True,audiences=[composition.AudienceIn(scope='group',principal_id=group.id)])
    row=composition.create_signature('mailbox',box.id,data,req[2],admin,db);sid=row['id'];assert selected_signature(db,bob,box,sid)
    db.delete(db.scalar(select(GroupMember).where(GroupMember.group_id==group.id,GroupMember.user_id==bob.id)));db.commit()
    with pytest.raises(HTTPException):selected_signature(db,bob,box,sid)
    stored=db.execute(text('SELECT id,user_id,group_id,mailbox_id,personal,name,format,body FROM mail_signatures WHERE id=:id'),{'id':sid}).mappings().one()
    assert stored['body'].startswith('xp1:')
    decoded=decode_row(MailSignature.__table__,dict(stored),'032_pec_encryption');assert decoded['body']=='${email}' and decoded['restricted'] is False and SCHEMA=='038_provider_retention'
