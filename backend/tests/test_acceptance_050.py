from admin_proof_helper import authorize
"""Synthetic acceptance tests for the 0.5.0 security boundaries."""
from datetime import datetime, timezone
from fastapi import HTTPException, Response
from sqlalchemy import select
import pytest
from app.models import User, MailboxGrant, MessageAssignee, MailSignature, GroupMember, Draft, AuditEvent, SignatureBinding, SystemMailSettings, EmailOutbox, Session
from app.schemas import UserIn, DraftIn
from app.routes import users, composition, drafts, recovery, operations
from app.services.password_policy import validate_password, Policy
from app.services.signatures import selected_signature
from app.services.reply_leases import acquire, release, metadata
from app.services.assignments import assigned_principals,replace_assignments
from app.services.auditing import audit
from app.routes.retirement import preview,retire,RetireIn,Choice
from test_collaboration_040 import lab


def test_recreated_user_never_inherits_retired_principal(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    name,email,uid=alice.username,alice.email,alice.id
    signature=MailSignature(user_id=uid,personal=True,name='Private',format='text',body='Old signature')
    db.add(signature);replace_assignments(db,box,msg,user_ids=[uid],group_ids=[])
    history=audit(db,'message.read',alice,message_id=msg.id,mailbox_id=box.id);db.commit();event_id=history.id
    p=preview('user',uid,admin,db)
    retire('user',uid,RetireIn(fingerprint=p['fingerprint'],confirmed=True,choices=[Choice(mailbox_id=box.id,kind='ignore')]),authorize(db,admin,uid,'retire'),admin,db)
    assert alice.retired_email==email and alice.username.startswith('retired-')
    new=users.create_user(UserIn(username=name,email=email,first_name='New',last_name='Person',password='NewPassword1!'),req[2],admin,db)
    assert new['id']!=uid
    assert not db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==new['id']))
    assert not db.scalar(select(GroupMember).where(GroupMember.user_id.in_([uid,new['id']])))
    assert not db.scalar(select(MailSignature).where(MailSignature.user_id.in_([uid,new['id']])))
    assert not db.scalar(select(MessageAssignee).where(MessageAssignee.user_id.in_([uid,new['id']])))
    assert db.get(AuditEvent,event_id).actor_user_id==uid and db.get(AuditEvent,event_id).details['actor_email']==email


def test_policy_and_mandatory_signature(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    for bad in ('lowercase12!','UPPERCASE12!','NoNumbers!','NoSpecial12','Aa1!short'):
        with pytest.raises(HTTPException):validate_password(db,bad)
    assert validate_password(db,'GoodPassword1!')=='GoodPassword1!'
    with pytest.raises(ValueError):Policy(min_length=9)
    with pytest.raises(ValueError):Policy(special=0)
    s1=MailSignature(mailbox_id=box.id,name='General',format='text',body='General');s2=MailSignature(mailbox_id=box.id,name='Individual',format='text',body='Individual')
    db.add_all([s1,s2]);db.commit()
    composition.set_binding(box.id,'all','*',composition.BindingIn(signature_id=s1.id),req[2],admin,db)
    assert selected_signature(db,alice,box,None).id==s1.id
    with pytest.raises(HTTPException):selected_signature(db,alice,box,s2.id)
    composition.set_binding(box.id,'user',alice.id,composition.BindingIn(signature_id=s2.id),req[2],admin,db)
    assert selected_signature(db,alice,box,None).id==s2.id
    with pytest.raises(HTTPException):composition.delete_signature('mailbox',box.id,s2.id,req[2],admin,db)
    composition.set_binding(box.id,'user',alice.id,composition.BindingIn(),req[2],admin,db)
    composition.set_binding(box.id,'all','*',composition.BindingIn(),req[2],admin,db)
    assert composition.default_signature(box.id,composition.BindingIn(signature_id=s2.id),req[0],alice,db)['default_id']==s2.id
    assert composition.selection(box.id,bob,db)['default_id'] is None


def test_draft_retry_and_shared_mailbox_reply_lock(lab):
    import uuid
    db,admin,alice,bob,box,group,msg,req,_=lab
    box.mode='shared';db.commit()
    reply=acquire(db,alice,req[0],msg.id)
    assert metadata(db,[msg])[msg.id]['user_id']==alice.id
    with pytest.raises(HTTPException):acquire(db,bob,req[1],msg.id)
    db.rollback()
    data=DraftIn(client_draft_id=uuid.uuid4(),mailbox_id=box.id,to=['sender@example.org'],subject='Test',body='First',reply_message_id=msg.id,reply_token=reply['token'])
    created=drafts.create_draft(data,req[0],alice,db)
    assert drafts.create_draft(data,req[0],alice,db)['id']==created['id']
    data.body='Updated';assert drafts.update_draft(created['id'],data,req[0],alice,db)['body']=='Updated'
    with pytest.raises(HTTPException):drafts.get_draft(created['id'],bob,db)
    db.get(Draft,created['id']).status='sending';db.commit()
    with pytest.raises(HTTPException):drafts.update_draft(created['id'],data,req[0],alice,db)
    release(db,alice,req[0],msg.id,reply['token'])


def test_email_second_factor_optional_only(lab):
    from app.security import random_token,token_hash,decrypt_secret
    from app.models import LoginChallenge
    from datetime import timedelta
    db,admin,alice,bob,box,group,msg,req,_=lab
    db.add(SystemMailSettings(id=1,enabled=True))
    alice.totp_secret_encrypted='synthetic';admin.totp_secret_encrypted='synthetic';db.commit()
    assert recovery.email_login_eligible(db,alice) and not recovery.email_login_eligible(db,admin)
    alice.strong_auth_policy='totp';db.commit();assert not recovery.email_login_eligible(db,alice)
    alice.strong_auth_policy='optional';alice.recovery_password_reset=True;db.commit();assert not recovery.email_login_eligible(db,alice)
    alice.recovery_password_reset=False
    token=random_token();db.add(LoginChallenge(user_id=alice.id,token_hash=token_hash(token),purpose='login',expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)));db.commit()
    recovery.email_login_request(recovery.MFARequest(challenge_token=token),req[0],db)
    row=db.scalar(select(EmailOutbox).where(EmailOutbox.kind==recovery.EMAIL_LOGIN));code=decrypt_secret(row.body).strip().splitlines()[-1]
    result=recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[0],Response(),db)
    assert result['ok'] and result['user']['id']==alice.id
    with pytest.raises(HTTPException):recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[0],Response(),db)


def test_integrity_alert_deduplicated(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    event=audit(db,'message.read',alice,mailbox_id=box.id,message_id=msg.id);db.commit()
    event.details={'changed':True};db.commit()
    assert operations.audit_integrity(None,100,admin,db)['counts']['mismatch']==1
    assert operations.audit_integrity(None,100,admin,db)['counts']['mismatch']==1
    alerts=list(db.scalars(select(EmailOutbox).where(EmailOutbox.kind=='audit_integrity_alert')))
    assert len(alerts)==1 and alerts[0].user_id==admin.id and event.id in alerts[0].body


def test_pg_concurrent_reply_lease(lab):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import sessionmaker
    db,admin,alice,bob,box,group,msg,req,_=lab
    if db.bind.dialect.name!='postgresql':pytest.skip('PostgreSQL concurrency only')
    box.mode='shared'; db.commit()
    ids=(alice.id,bob.id); mid=msg.id
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False)
    gate=Barrier(2)
    def run(i):
        with factory() as s:
            user=s.get(User,ids[i]);gate.wait(timeout=15)
            try:
                acquire(s,user,req[i],mid);return 200
            except HTTPException as e:
                s.rollback();return e.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        result=list(pool.map(run,range(2)))
    assert sorted(result)==[200,409],result


def test_pg_concurrent_email_code_consumption(lab):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import sessionmaker
    from app.security import random_token,token_hash,decrypt_secret
    from app.models import LoginChallenge
    from datetime import timedelta
    db,admin,alice,bob,box,group,msg,req,_=lab
    if db.bind.dialect.name!='postgresql':pytest.skip('PostgreSQL concurrency only')
    db.add(SystemMailSettings(id=1,enabled=True))
    alice.totp_secret_encrypted='synthetic'; token=random_token()
    db.add(LoginChallenge(user_id=alice.id,token_hash=token_hash(token),purpose='login',expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)))
    db.commit();recovery.email_login_request(recovery.MFARequest(challenge_token=token),req[0],db)
    row=db.scalar(select(EmailOutbox).where(EmailOutbox.kind==recovery.EMAIL_LOGIN));code=decrypt_secret(row.body).strip().splitlines()[-1]
    uid=alice.id
    before=len(list(db.scalars(select(Session.id).where(Session.user_id==uid))));db.commit()
    factory=sessionmaker(bind=db.get_bind(),expire_on_commit=False);gate=Barrier(2)
    def run(i):
        with factory() as s:
            gate.wait(timeout=15)
            try:
                result=recovery.email_login_verify(recovery.EmailLoginFinish(challenge_token=token,code=code),req[i],Response(),s)
                assert result['ok'];return 200
            except HTTPException as e:
                s.rollback();return e.status_code
    with ThreadPoolExecutor(max_workers=2) as pool:result=list(pool.map(run,range(2)))
    assert sorted(result)==[200,401],result
    assert len(list(db.scalars(select(Session.id).where(Session.user_id==uid))))==before+1
