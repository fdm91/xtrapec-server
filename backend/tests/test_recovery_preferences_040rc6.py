from admin_proof_helper import authorize
"""Synthetic recovery and workspace preference regression (no real SMTP or LDAP)."""
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
from starlette.requests import Request
from fastapi import HTTPException
from sqlalchemy import select
import pytest
from app.models import InstallationMode,EmailOutbox,LoginChallenge,Session,Passkey,SystemMailSettings,MailboxEmailPreference
from app.security import decrypt_secret,hash_password,verify_password,random_token,token_hash
from app.routes import recovery
from app.routes.messages import list_messages,may_view_message
from app.routes.mailboxes import mailbox_summary,list_mailboxes
from app.routes.notifications import list_notifications,save_mailbox_email_preferences
from app.schemas import MailboxEmailPrefsIn
from app.services.notifications import create_notifications
from app.services.system_mail import process_outbox,is_email_allowed
from app.services.strong_auth import effective_policy
from test_installation_contacts_040rc5 import lab


def req(session=None):
    r=Request({'type':'http','method':'POST','path':'/api/v1/auth/recovery','headers':[], 'client':('127.0.0.1',1234),'scheme':'https','server':('test.example.org',443)})
    if session:r.state.session=session
    return r


def config(db):
    db.add(SystemMailSettings(id=1,enabled=True,send_new_mail=True,send_sync_errors=True,send_quota_alerts=True));db.commit()


def code(db,user,kind):
    item=db.scalar(select(EmailOutbox).where(EmailOutbox.user_id==user.id,EmailOutbox.kind==kind,EmailOutbox.status=='pending').order_by(EmailOutbox.created_at.desc()))
    raw=decrypt_secret(item.body).strip().splitlines()[-1]
    assert len(raw)==43 and raw not in item.body
    assert db.scalar(select(LoginChallenge.id).where(LoginChallenge.token_hash==token_hash(raw),LoginChallenge.purpose==kind))
    return raw,item


def login_challenge(db,user):
    t=random_token();db.add(LoginChallenge(user_id=user.id,token_hash=token_hash(t),purpose='login',expires_at=datetime.now(timezone.utc)+timedelta(minutes=5)));db.commit();return t


def test_password_recovery_preserves_mfa_and_blocks_chain(lab,monkeypatch):
    db,admin,(alice,bob),_,_=lab;config(db)
    alice.password_hash=hash_password('original-password');alice.totp_secret_encrypted='synthetic-factor';db.commit()
    sess=Session(user_id=alice.id,token_hash=token_hash(random_token()),csrf_hash=token_hash(random_token()),expires_at=datetime.now(timezone.utc)+timedelta(hours=1));db.add(sess);db.commit();sid=sess.id
    for name in ('unknown',alice.username,alice.username):assert recovery.password_request(recovery.PasswordRequest(username=name),req(),db)=={'ok':True}
    assert len(db.scalars(select(EmailOutbox)).all())==1
    raw,item=code(db,alice,recovery.PASSWORD)
    from app.services import system_mail
    delivered=[];monkeypatch.setattr(system_mail,'send_email',lambda cfg,address,subject,body:delivered.append(body))
    assert process_outbox(db)==1 and raw in delivered[0] and item.body==''
    payload=recovery.PasswordFinish(code=raw,new_password='Replacement-password1!')
    assert recovery.password_confirm(payload,req(),db)=={'ok':True}
    assert verify_password('Replacement-password1!',alice.password_hash) and alice.totp_secret_encrypted=='synthetic-factor'
    assert db.get(Session,sid) is None and alice.recovery_password_reset
    assert not recovery.mfa_eligible(db,alice)
    with pytest.raises(HTTPException):recovery.password_confirm(payload,req(),db)


def test_mfa_recovery_requires_current_password_and_reenrolment(lab):
    db,admin,(alice,bob),_,_=lab;config(db)
    alice.password_hash=hash_password('original-password');alice.totp_secret_encrypted='synthetic-factor';db.add(Passkey(user_id=alice.id,credential_id='synthetic-key',credential_public_key='synthetic-public'));db.commit()
    challenge=login_challenge(db,alice);assert recovery.mfa_request(recovery.MFARequest(challenge_token=challenge),req(),db)=={'ok':True}
    raw,_=code(db,alice,recovery.MFA)
    for password in ('wrong','original-password'):
        data=recovery.MFAFinish(challenge_token=challenge,code=raw,current_password=password)
        if password=='wrong':
            with pytest.raises(HTTPException):recovery.mfa_confirm(data,req(),db)
        else:assert recovery.mfa_confirm(data,req(),db)=={'ok':True}
    assert alice.totp_secret_encrypted is None and alice.mfa_reenroll_required
    assert not db.scalars(select(Passkey).where(Passkey.user_id==alice.id)).all()
    assert effective_policy(db,alice)=='any' and not recovery.password_eligible(db,alice)
    with pytest.raises(HTTPException):recovery.mfa_confirm(data,req(),db)


def test_ldap_and_admin_recovery_boundaries(lab,monkeypatch):
    db,admin,(alice,bob),_,_=lab;config(db)
    db.get(InstallationMode,1).mode='enterprise';alice.account_source='ldap';alice.totp_secret_encrypted='synthetic-factor';db.commit()
    assert recovery.password_request(recovery.PasswordRequest(username=alice.username),req(),db)=={'ok':True}
    assert not db.scalars(select(EmailOutbox)).all()
    admin.totp_secret_encrypted='synthetic-admin-factor';db.commit()
    assert not recovery.mfa_eligible(db,admin)
    recent=SimpleNamespace(mfa_methods=['totp'],created_at=datetime.now(timezone.utc))
    with pytest.raises(HTTPException):recovery.admin_password(alice.id,recovery.AdminPassword(new_password='Replacement-password1!'),req(recent),admin,db)
    with pytest.raises(HTTPException):recovery.admin_mfa(admin.id,req(recent),admin,db)
    with pytest.raises(HTTPException):recovery.admin_mfa(alice.id,req(SimpleNamespace(mfa_methods=['totp'],created_at=datetime.now(timezone.utc)-timedelta(minutes=11))),admin,db)
    token=login_challenge(db,alice);recovery.mfa_request(recovery.MFARequest(challenge_token=token),req(),db)
    raw,_=code(db,alice,recovery.MFA)
    proofs=[];monkeypatch.setattr(recovery,'verify_account_password',lambda db,user,pw:proofs.append((user.account_source,pw)) or True)
    recovery.mfa_confirm(recovery.MFAFinish(challenge_token=token,code=raw,current_password='directory-password'),req(),db)
    assert proofs==[('ldap','directory-password')] and alice.mfa_reenroll_required
    bob.totp_secret_encrypted='synthetic-factor';db.commit()
    assert recovery.admin_password(bob.id,recovery.AdminPassword(new_password='Replacement-password1!'),authorize(db,admin,bob.id,'reset-password'),admin,db)=={'ok':True}
    assert bob.totp_secret_encrypted=='synthetic-factor' and bob.recovery_password_reset
    recovery.admin_mfa(bob.id,authorize(db,admin,bob.id,'reset-mfa'),admin,db)
    assert not bob.totp_secret_encrypted and bob.mfa_reenroll_required


def test_hidden_workspace_both_modes(lab):
    db,admin,(alice,bob),(a,b),messages=lab
    for mode in ('private','enterprise'):
        db.get(InstallationMode,1).mode=mode
        pref=db.get(MailboxEmailPreference,(admin.id,a.id))
        if not pref:db.add(MailboxEmailPreference(user_id=admin.id,mailbox_id=a.id,dashboard_visible=False))
        db.commit()
        assert list_messages(user=admin,db=db,direction='inbound',limit=1)['total']==1
        assert list_messages(user=admin,db=db,direction='outbound')['total']==0
        assert list_messages(user=admin,db=db,dashboard=True)['total']==1
        assert mailbox_summary(admin,db,dashboard=True)['total_unmanaged']==0
        assert {r['mailbox_id'] for r in mailbox_summary(admin,db)['items']}=={a.id,b.id}
        assert len(list_mailboxes(admin,db))==2
        assert may_view_message(db,admin,messages[0])
        assert list_messages(user=alice,db=db,direction='inbound')['total']==2


def test_independent_notification_channels(lab,monkeypatch):
    db,admin,(alice,bob),(a,b),messages=lab;config(db)
    save_mailbox_email_preferences(a.id,MailboxEmailPrefsIn(in_app_enabled=False,push_enabled=False,new_mail=True),req(),alice,db)
    assert is_email_allowed(db,alice,a,'new_mail',message=messages[0])
    create_notifications(db,a,'new_mail',message=messages[0]);db.commit()
    assert list_notifications(alice,db)['total']==0
    assert db.scalar(select(EmailOutbox.id).where(EmailOutbox.user_id==alice.id))
    save_mailbox_email_preferences(a.id,MailboxEmailPrefsIn(new_mail=False,in_app_enabled=True),req(),alice,db)
    pref=db.get(MailboxEmailPreference,(alice.id,a.id));assert pref.push_enabled and pref.in_app_enabled
    sent=[];from app.services import system_mail
    monkeypatch.setattr(system_mail,'send_email',lambda cfg,address,subject,body:sent.append(address))
    process_outbox(db);assert alice.email not in sent
    create_notifications(db,a,'new_mail',message=messages[3]);db.commit()
    assert list_notifications(alice,db)['total']==1
    alice.notify_new_mail=False;db.commit();assert list_notifications(alice,db)['total']==0


def test_expired_recovery_code_suppressed_even_with_mail_disabled(lab):
    db,admin,(alice,bob),_,_=lab;config(db)
    recovery.password_request(recovery.PasswordRequest(username=alice.username),req(),db)
    raw,item=code(db,alice,recovery.PASSWORD)
    row=db.scalar(select(LoginChallenge).where(LoginChallenge.token_hash==token_hash(raw)))
    row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
    db.get(SystemMailSettings,1).enabled=False;db.commit()
    assert process_outbox(db)==0 and item.body=='' and item.status=='suppressed'
    with pytest.raises(HTTPException):recovery.password_confirm(recovery.PasswordFinish(code=raw,new_password='Replacement-password1!'),req(),db)


def test_rule_action_names_and_update(lab):
    from app.routes.workflow import create_rule,update_rule,rule_list_out
    from app.models import AssignmentRule
    from app.schemas import RuleIn
    db,admin,(alice,bob),(a,b),_=lab
    db.get(InstallationMode,1).mode='enterprise';a.mode='controlled';db.commit()
    created=create_rule(a.id,RuleIn(name='Synthetic',match_field='subject',match_text='invoice',assign_user_id=alice.id,state='managed'),req(),admin,db)
    rid=created['id'];r=db.get(AssignmentRule,rid)
    assert rule_list_out(db,[r])[0]['assign_user_name']==alice.username
    updated=update_rule(a.id,rid,RuleIn(name='Updated',match_field='subject',match_text='test',state='spam',active=False),req(),admin,db)
    assert updated['state']=='spam' and not updated['active'] and updated['assign_user_id'] is None
    with pytest.raises(HTTPException):update_rule(b.id,rid,RuleIn(name='Invalid',match_text='test',state='spam'),req(),admin,db)
