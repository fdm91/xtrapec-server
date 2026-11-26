"""HTTP-level visibility and fresh-factor tests against a disposable SQLite database."""
from datetime import datetime, timedelta, timezone
import time
from fastapi import FastAPI, Depends, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from app.database import Base, get_db
from app.config import get_settings
from app.dependencies import current_user, only_admin
from app.models import User, Session, LoginChallenge, Mailbox, MailboxGrant, Message, MessageAssignee, AuditEvent
from app.routes import auth, impersonation, mailboxes, messages, contacts, security_factors
from app.security import encrypt_secret, token_hash
from app.services.mfa import code_for_counter
from app.services.impersonation import HEADER, effective_identity, preview_read_allowed

SECRET = 'JBSWY3DPEHPK3PXP'
P = '/api/v1'
BASE = P + '/auth/impersonation'

@pytest.fixture
def lab(monkeypatch):
    monkeypatch.setattr(get_settings(),'cookie_secure',False)
    engine=create_engine('sqlite+pysqlite://',poolclass=StaticPool,connect_args={'check_same_thread':False})
    Base.metadata.create_all(engine)
    maker=sessionmaker(bind=engine,expire_on_commit=False)
    with maker() as db:
        admin=User(username='admin',email='admin@example.test',role='admin',password_hash='synthetic',totp_secret_encrypted=encrypt_secret(SECRET))
        alice=User(username='alice',email='alice@example.test',password_hash='synthetic',strong_auth_policy='both')
        bob=User(username='bob',email='bob@example.test',password_hash='synthetic')
        disabled=User(username='disabled',email='disabled@example.test',password_hash='synthetic',active=False)
        other_admin=User(username='admin2',email='admin2@example.test',role='admin',password_hash='synthetic')
        db.add_all([admin,alice,bob,disabled,other_admin]);db.flush()
        box=Mailbox(name='controlled',email_address='pec@example.test',mode='controlled',imap_host='imap.invalid',imap_username='test',imap_password_encrypted='synthetic',smtp_host='smtp.invalid',smtp_username='test',smtp_password_encrypted='synthetic',initial_sync_policy='managed')
        db.add(box);db.flush()
        for u in (alice,bob):db.add(MailboxGrant(user_id=u.id,mailbox_id=box.id,can_read=True,can_send=True,can_manage=False))
        visible=Message(mailbox_id=box.id,direction='inbound',subject='Alice visible',sender='a@example.test',recipients=['pec@example.test'],body_text='visible only',workflow_state='unmanaged',assigned_to_user_id=alice.id)
        hidden=Message(mailbox_id=box.id,direction='inbound',subject='Bob private',sender='b@example.test',recipients=['pec@example.test'],body_text='private only',workflow_state='unmanaged',assigned_to_user_id=bob.id)
        db.add_all([visible,hidden]);db.flush()
        ids={u.username:u.id for u in (admin,alice,bob,disabled,other_admin)};ids.update(box=box.id,visible=visible.id,hidden=hidden.id)
        for name,actor,methods,pending in [('admin-cookie',admin,['totp'],False),('admin-other',admin,['totp'],False),('bob-cookie',bob,[],False),('pending-cookie',admin,[],True)]:
            db.add(Session(user_id=actor.id,token_hash=token_hash(name),csrf_hash=token_hash(name+'-csrf'),expires_at=datetime.now(timezone.utc)+timedelta(hours=1),mfa_pending=pending,mfa_verified=bool(methods),mfa_methods=methods))
        db.commit()
    app=FastAPI()
    for r in (auth.router,impersonation.router,mailboxes.router,messages.router,contacts.router,security_factors.router):app.include_router(r,prefix=P)
    @app.get(P+'/unknown-read')
    def unknown(user=Depends(current_user)):return {'id':user.id}
    @app.get(P+'/admin-test')
    def admin_only(user=Depends(only_admin)):return {'id':user.id}
    def dep():
        with maker() as db:yield db
    app.dependency_overrides[get_db]=dep
    def client(token='admin-cookie'):
        c=TestClient(app);c.cookies.set('mp_session',token);c.cookies.set('mp_csrf',token+'-csrf');return c
    try:yield maker,ids,client
    finally:engine.dispose()


def csrf(c,ctx=None):
    return {'X-CSRF-Token':c.cookies.get('mp_csrf'),**({HEADER:ctx} if ctx else {})}

def begin(c,target):return c.post(BASE+'/begin',json={'target_id':target},headers=csrf(c))
def otp():return code_for_counter(SECRET,int(time.time())//30)
def verify(c,challenge,code=None):return c.post(BASE+'/verify',json={'challenge_token':challenge,'method':'totp','code':code or otp()},headers=csrf(c))
def start(c,target):
    r=begin(c,target);assert r.status_code==200,r.text
    r=verify(c,r.json()['challenge_token']);assert r.status_code==200,r.text
    return c.get(P+'/auth/me').json()['preview']['context']


def test_real_totp_and_exact_target_visibility(lab):
    maker,ids,client=lab;c=client()
    assert c.get(P+'/auth/me').json()['user']['id']==ids['admin']
    assert c.get(P+'/messages').json()['total']==2
    ctx=start(c,ids['alice']);h={HEADER:ctx}
    me=c.get(P+'/auth/me').json();assert me['user']['id']==ids['alice'] and me['preview']['active'] and not me['user']['mfa_setup_required']
    response=c.get(P+'/messages',headers=h)
    assert response.status_code==200,response.text
    assert response.json()['total']==1
    assert c.get(P+'/messages/'+ids['visible'],headers=h).status_code==200
    assert c.get(P+'/messages/'+ids['hidden'],headers=h).status_code==403
    assert c.get(P+'/messages').status_code==409
    assert c.get(P+'/messages',headers={HEADER:'other'}).status_code==409
    assert c.get(P+'/admin-test',headers=h).status_code==403
    assert c.get(P+'/unknown-read',headers=h).status_code==403
    assert c.get(P+'/auth/mfa/status',headers=h).status_code==403
    assert c.get(P+'/auth/sessions',headers=h).status_code==403
    assert c.post(P+'/messages/'+ids['visible']+'/claim',headers=csrf(c,ctx)).status_code==403
    assert c.post(P+'/messages/'+ids['visible']+'/reply-lease',headers=csrf(c,ctx)).status_code==403
    assert c.post(P+'/contacts/resolve',headers=csrf(c,ctx),json={'emails':['a@example.test']}).status_code==200
    assert c.post(BASE+'/stop',headers=h).status_code==403
    assert c.post(BASE+'/stop',headers=csrf(c,ctx)).status_code==200
    assert c.get(P+'/auth/me').json()['user']['id']==ids['admin']
    assert c.get(P+'/messages',headers=h).status_code==409
    assert c.get(P+'/messages').json()['total']==2
    with maker() as db:
        rows=list(db.scalars(select(AuditEvent).where(AuditEvent.action.in_(['auth.impersonation_started','message.read','auth.impersonation_stopped']))))
        assert {x.action for x in rows}=={'auth.impersonation_started','message.read','auth.impersonation_stopped'}
        assert all(x.actor_user_id==ids['admin'] for x in rows)
        assert next(x for x in rows if x.action=='message.read').details['impersonated_user_id']==ids['alice']
        assert db.scalar(select(User).where(User.id==ids['alice'])).totp_last_counter is None
        assert db.scalar(select(Session).where(Session.token_hash==token_hash('admin-cookie'))).preview_context is None


def test_bound_one_use_challenge_and_admin_only(lab):
    _,ids,client=lab;c=client();other=client('admin-other')
    assert begin(client('bob-cookie'),ids['alice']).status_code==403
    assert begin(client('pending-cookie'),ids['alice']).status_code==403
    assert c.post(BASE+'/begin',json={'target_id':ids['alice']}).status_code==403
    for target in ('admin','admin2','disabled'):
        assert begin(c,ids[target]).status_code==404
    r=begin(c,ids['alice']);token=r.json()['challenge_token']
    assert verify(other,token).status_code==401
    r=begin(c,ids['bob']);new=r.json()['challenge_token']
    assert verify(c,token).status_code==401
    assert verify(c,new).status_code==200
    ctx=c.get(P+'/auth/me').json()['preview']['context']
    assert c.post(BASE+'/begin',headers=csrf(c,ctx),json={'target_id':ids['alice']}).status_code==403
    assert c.post(BASE+'/stop',headers=csrf(c,ctx)).status_code==200
    assert verify(c,new).status_code==401
    r=begin(c,ids['alice']);assert verify(c,r.json()['challenge_token']).status_code==401 # OTP replay


def test_attempt_budget_survives_reopening_and_target_switch(lab):
    _,ids,client=lab;c=client();wrong='000000' if otp()!='000000' else '111111'
    for i in range(5):
        r=begin(c,ids['alice' if i%2 else 'bob']);assert r.status_code==200,r.text
        assert verify(c,r.json()['challenge_token'],wrong).status_code==401
    assert begin(c,ids['alice']).status_code==429
    assert c.get(P+'/auth/me').json()['user']['id']==ids['admin']


@pytest.mark.parametrize('reason',['expiry','disabled','promotion','factor_revoked'])
def test_invalid_preview_does_not_fall_back(lab,reason):
    maker,ids,client=lab;c=client();ctx=start(c,ids['alice'])
    with maker() as db:
        if reason=='expiry':db.scalar(select(Session).where(Session.token_hash==token_hash('admin-cookie'))).preview_expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
        elif reason=='disabled':db.get(User,ids['alice']).active=False
        elif reason=='promotion':db.get(User,ids['alice']).role='admin'
        elif reason=='factor_revoked':db.get(User,ids['admin']).totp_secret_encrypted=None
        db.commit()
    assert c.get(P+'/messages',headers={HEADER:ctx}).status_code in (403,409)
    assert c.get(P+'/messages').status_code in (403,409)
    assert not c.get(P+'/auth/me').json()['preview']['active']
    if reason=='factor_revoked':assert c.post(P+'/auth/logout',headers=csrf(c,ctx)).status_code==200
    else:assert c.post(BASE+'/stop',headers=csrf(c,ctx)).status_code==200


def test_logout_and_revocation_preserve_other_sessions(lab):
    maker,ids,client=lab;c=client();other=client('admin-other');ctx=start(c,ids['alice'])
    assert c.post(P+'/auth/logout',headers=csrf(c,ctx)).status_code==200
    assert c.get(P+'/auth/me').status_code==401
    assert other.get(P+'/auth/me').json()['user']['id']==ids['admin']
    with maker() as db:assert db.scalar(select(Session).where(Session.token_hash==token_hash('admin-other'))) is not None


def test_real_webauthn_assertion_bound_to_admin_and_origin(lab,monkeypatch):
    pytest.importorskip('webauthn')
    cbor2=pytest.importorskip('cbor2')
    import hashlib,json,struct
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives import hashes
    from app.models import Passkey
    from app.routes.security_factors import b64
    maker,ids,client=lab;c=client()
    monkeypatch.setattr(get_settings(),'webauthn_origin','https://example.test')
    monkeypatch.setattr(get_settings(),'webauthn_rp_id','example.test')
    private=ec.generate_private_key(ec.SECP256R1());public=private.public_key().public_numbers()
    cose=cbor2.dumps({1:2,3:-7,-1:1,-2:public.x.to_bytes(32,'big'),-3:public.y.to_bytes(32,'big')})
    credential_id=b64(b'synthetic-passkey-id')
    with maker() as db:
        db.add(Passkey(user_id=ids['admin'],label='QA',credential_id=credential_id,credential_public_key=b64(cose),sign_count=0));db.commit()
    r=begin(c,ids['alice']);assert r.status_code==200,r.text
    ch=r.json();assert 'passkey' in ch['methods'] and ch['options']['userVerification']=='required'
    def assertion(origin,flags=5):
        client_data=json.dumps({'type':'webauthn.get','challenge':ch['options']['challenge'],'origin':origin,'crossOrigin':False}).encode()
        auth_data=hashlib.sha256(b'example.test').digest()+bytes([flags])+struct.pack('>I',1)
        signature=private.sign(auth_data+hashlib.sha256(client_data).digest(),ec.ECDSA(hashes.SHA256()))
        return {'id':credential_id,'rawId':credential_id,'type':'public-key','response':{'clientDataJSON':b64(client_data),'authenticatorData':b64(auth_data),'signature':b64(signature),'userHandle':None}}
    def prove(origin,flags=5):return c.post(BASE+'/verify',headers=csrf(c),json={'challenge_token':ch['challenge_token'],'method':'passkey','credential':assertion(origin,flags)})
    assert prove('https://wrong.example.test').status_code==401
    assert prove('https://example.test',1).status_code==401 # user verification required
    r=prove('https://example.test');assert r.status_code==200,r.text
    ctx=c.get(P+'/auth/me').json()['preview'];assert ctx['method']=='passkey' and ctx['active']
    response=c.get(P+'/messages',headers={HEADER:ctx['context']})
    assert response.status_code==200,response.text
    assert response.json()['total']==1
    assert c.post(BASE+'/stop',headers=csrf(c,ctx['context'])).status_code==200
    assert prove('https://example.test').status_code==401


@pytest.mark.parametrize('route_metadata',[None,'/messages','/api/v1/messages'])
def test_preview_identity_independent_of_router_metadata(lab, route_metadata):
    """Simulate missing or relative route metadata without weakening real ACLs."""
    from types import SimpleNamespace
    maker,ids,client=lab;c=client();ctx=start(c,ids['alice'])
    with maker() as db:
        session=db.scalar(select(Session).where(Session.token_hash==token_hash('admin-cookie')))
        actor=db.get(User,ids['admin'])
        scope={} if route_metadata is None else {'route':SimpleNamespace(path=route_metadata)}
        request=SimpleNamespace(headers={HEADER:ctx},url=SimpleNamespace(path=P+'/messages'),method='GET',scope=scope,state=SimpleNamespace())
        effective=effective_identity(db,request,session,actor)
        assert effective.id==ids['alice']
        from app.routes.messages import _visibility_query
        assert [m.id for m in db.scalars(_visibility_query(db,effective))]==[ids['visible']]
        # Even an injected allowed route template cannot authorize a different path.
        request.url.path=P+'/auth/sessions'
        request.scope={'route':SimpleNamespace(path=P+'/messages')}
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as denied:
            effective_identity(db,request,session,actor)
        assert denied.value.status_code==403


def test_preview_path_allowlist_is_exact_and_method_bound():
    uid='12345678-1234-4abc-8abc-123456789abc'
    for path in ('/messages',f'/messages/{uid}',f'/messages/{uid}/attachments/0',f'/messages/{uid}/receipts/{uid}/eml','/bulk-campaigns/availability','/mailboxes/summary'):
        assert preview_read_allowed('GET',P+path),path
        assert not preview_read_allowed('DELETE',P+path),path
        assert not preview_read_allowed('PATCH',P+path),path
    for path in ('/messages/send','/messages/admin','/messages/../auth/sessions','/messages/'+uid+'/claim','/messages/'+uid+'/attachments/-1','/messages/'+uid+'/attachments/0/extra','/messages/'+uid+'x','/messages/','/bulk-campaigns/settings','/auth/sessions','/composition/signatures','/mailboxes/'+uid+'/grants'):
        assert not preview_read_allowed('GET',P+path),path
    for path in ('/contacts/resolve','/messages/export/eml.zip'):
        assert preview_read_allowed('POST',P+path)
        assert not preview_read_allowed('GET',P+path)
    assert not preview_read_allowed('POST',P+'/messages/send')
    assert not preview_read_allowed('POST',P+'/messages/'+uid+'/reply-lease')
    assert not preview_read_allowed('HEAD',P+'/messages')
    assert not preview_read_allowed('GET','/messages')
