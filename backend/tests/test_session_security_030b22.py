"""HTTP-level authentication/session regressions using local disposable SQLite and mocked mail/factors."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from app.config import get_settings
from app.database import Base, get_db
from app.models import User, Session, SessionSettings, LoginChallenge, Passkey, EmailOutbox, SystemMailSettings
from app.routes import auth, security_factors
from app.security import hash_password, encrypt_secret, token_hash
from app.services.system_mail import process_outbox

PW='synthetic-password-42'
@pytest.fixture
def env(monkeypatch):
    monkeypatch.setattr(get_settings(),'cookie_secure',True)
    engine=create_engine('sqlite+pysqlite://',poolclass=StaticPool,connect_args={'check_same_thread':False})
    Base.metadata.create_all(engine)
    maker=sessionmaker(bind=engine,expire_on_commit=False)
    with maker() as db:
        db.add_all([User(username='alice',email='alice@example.test',password_hash=hash_password(PW)),
                    User(username='bob',email='bob@example.test',password_hash=hash_password(PW),locale='en'),
                    User(username='admin',email='admin@example.test',role='admin',password_hash=hash_password(PW),totp_secret_encrypted=encrypt_secret('TESTSECRET')),
                    SystemMailSettings(id=1,enabled=True,host='smtp.invalid',from_address='security@example.test')]);db.commit()
    app=FastAPI();app.include_router(auth.router,prefix='/api/v1');app.include_router(security_factors.router,prefix='/api/v1')
    def dep():
        with maker() as db:yield db
    app.dependency_overrides[get_db]=dep
    try:yield app,maker
    finally:engine.dispose()


def login(client,user='alice',remember=False):
    return client.post('/api/v1/auth/login',json={'username':user,'password':PW,'remember_me':remember})


def csrf(client):return {'X-CSRF-Token':client.cookies.get('mp_csrf') or ''}
def rows(client):return client.get('/api/v1/auth/sessions').json()['items']
def admin_login(c):
    r=login(c,'admin');assert r.json()['mfa_required']
    with patch('app.routes.security_factors.match_counter',return_value=987654):
        r=c.post('/api/v1/auth/mfa/login',json={'challenge_token':r.json()['challenge_token'],'code':'123456'})
    assert r.status_code==200,r.text

def set_policy(c,minutes=60,enabled=True,default=False):
    return c.put('/api/v1/auth/session-policy',headers=csrf(c),json={'duration_minutes':minutes,'remember_enabled':enabled,'remember_default':default})


def test_default_ordinary_and_tampered_remember(env):
    app,maker=env;c=TestClient(app,base_url='https://testserver')
    assert c.get('/api/v1/auth/login-options').json()=={'remember_enabled':False,'remember_default':False}
    r=login(c,remember=True);assert r.status_code==200
    assert all('Max-Age' not in v for v in r.headers.get_list('set-cookie'))
    data=rows(c);assert len(data)==1 and data[0]['current'] and not data[0]['remembered']
    assert 'token_hash' not in data[0] and 'csrf_hash' not in data[0]
    assert set_policy(c).status_code==403
    with maker() as db:
        row=db.scalar(select(Session));assert abs((row.expires_at-row.created_at).total_seconds()-get_settings().session_hours*3600)<2
        notice=db.scalar(select(EmailOutbox));assert notice.kind=='security_login' and notice.to_address=='alice@example.test' and 'nuovo accesso' in notice.subject
        assert notice.mailbox_id is None and notice.message_id is None and PW not in notice.body


def test_admin_settings_remember_and_revocation(env):
    app,maker=env;a=TestClient(app,base_url='https://testserver');admin_login(a)
    for bad in (0,43201,1.5,'20'):
        assert set_policy(a,bad).status_code==422
    assert set_policy(a,30,False,True).status_code==422
    assert set_policy(a,30,True,True).status_code==200
    c=TestClient(app,base_url='https://testserver');assert c.get('/api/v1/auth/login-options').json()=={'remember_enabled':True,'remember_default':True}
    r=login(c,remember=True);assert r.status_code==200
    assert all('Max-Age=2592000' in v for v in r.headers.get_list('set-cookie'))
    assert any('HttpOnly' in v and 'Secure' in v and 'SameSite=strict' in v for v in r.headers.get_list('set-cookie'))
    assert rows(c)[0]['remembered']
    c2=TestClient(app,base_url='https://testserver');assert login(c2,remember=False).status_code==200
    with maker() as db:
        values=list(db.scalars(select(Session).join(User).where(User.username=='alice')))
        assert sorted(round((x.expires_at-x.created_at).total_seconds()/60) for x in values)==[30,43200]
    assert set_policy(a,15,False).status_code==200
    assert c.get('/api/v1/auth/me').status_code==401
    assert c2.get('/api/v1/auth/me').status_code==200
    with maker() as db:
        assert not db.scalar(select(Session).where(Session.remembered.is_(True)))


def test_session_ownership_csrf_and_revocation(env):
    app,maker=env;a,b,c=(TestClient(app,base_url='https://testserver') for _ in range(3))
    assert login(a).status_code==login(b).status_code==login(c,'bob').status_code==200
    own=rows(a);assert len(own)==2
    other=next(x['id'] for x in own if not x['current']);mine=next(x['id'] for x in own if x['current']);foreign=rows(c)[0]['id']
    assert a.delete(f'/api/v1/auth/sessions/{foreign}',headers=csrf(a)).status_code==404
    assert a.delete(f'/api/v1/auth/sessions/{mine}',headers=csrf(a)).status_code==409
    assert a.delete(f'/api/v1/auth/sessions/{other}').status_code==403
    assert a.delete(f'/api/v1/auth/sessions/{other}',headers=csrf(a)).status_code==200
    assert b.get('/api/v1/auth/me').status_code==401 and c.get('/api/v1/auth/me').status_code==200
    assert login(b).status_code==200
    assert a.post('/api/v1/auth/sessions/revoke-others',headers=csrf(a)).json()['revoked']==1
    assert b.get('/api/v1/auth/me').status_code==401 and len(rows(a))==1
    assert a.post('/api/v1/auth/logout',headers=csrf(a)).status_code==200
    assert a.get('/api/v1/auth/me').status_code==401


def test_mfa_remember_propagated_only_after_all_factors(env):
    app,maker=env
    with maker() as db:
        u=db.scalar(select(User).where(User.username=='alice'));u.totp_secret_encrypted=encrypt_secret('TEST');u.strong_auth_policy='both'
        db.add(Passkey(user_id=u.id,credential_id='dGVzdA',credential_public_key='dGVzdA'))
        db.add(SessionSettings(id=1,duration_minutes=60,remember_enabled=True));db.commit()
    c=TestClient(app,base_url='https://testserver');r=login(c,remember=True);assert r.json()['mfa_required']
    assert not c.cookies.get('mp_session')
    with patch('app.routes.security_factors.match_counter',return_value=1):
        r=c.post('/api/v1/auth/mfa/login',json={'challenge_token':r.json()['challenge_token'],'code':'123456'})
    assert r.json()['mfa_required'] and r.json()['methods']==['passkey']
    with maker() as db:
        assert db.scalar(select(EmailOutbox)) is None and db.scalar(select(Session)) is None
        ch=db.scalar(select(LoginChallenge));assert ch.remember_requested and ch.completed_methods==['totp']
        u=db.get(User,ch.user_id);resp=Response();req=Request({'type':'http','method':'POST','path':'/','headers':[]})
        result=security_factors.finish_login(db,u,ch,resp,req,'passkey')
        assert result['user']['mfa_setup_required'] is False
        session=db.scalar(select(Session));assert session.remembered and set(session.mfa_methods)=={'totp','passkey'}
        assert 'Max-Age=2592000' in resp.headers['set-cookie']
        assert db.scalar(select(EmailOutbox)).kind=='security_login'


def test_setup_session_not_remembered_and_mail_after_enrollment(env):
    app,maker=env
    with maker() as db:
        u=db.scalar(select(User).where(User.username=='alice'));u.strong_auth_policy='any'
        db.add(SessionSettings(id=1,duration_minutes=60,remember_enabled=True));db.commit()
    c=TestClient(app,base_url='https://testserver');r=login(c,remember=True);assert r.json()['user']['mfa_setup_required']
    assert all('Max-Age' not in v for v in r.headers.get_list('set-cookie'))
    assert c.get('/api/v1/auth/sessions').status_code==403
    with maker() as db:assert db.scalar(select(EmailOutbox)) is None
    r=c.post('/api/v1/auth/mfa/setup',headers=csrf(c),json={'current_password':PW});assert r.status_code==200,r.text
    with patch('app.routes.security_factors.match_counter',return_value=1):
        r=c.post('/api/v1/auth/mfa/confirm',headers=csrf(c),json={'challenge_token':r.json()['challenge_token'],'code':'123456'})
    assert r.status_code==200 and not r.json()['user']['mfa_setup_required']
    assert not rows(c)[0]['remembered']
    with maker() as db:assert len(list(db.scalars(select(EmailOutbox))))==1


def test_mail_worker_security_scope_and_no_retry(env):
    app,maker=env;a,b=TestClient(app,base_url='https://testserver'),TestClient(app,base_url='https://testserver')
    assert login(a).status_code==200 and login(b,'bob').status_code==200
    with maker() as db:
        bob=db.scalar(select(User).where(User.username=='bob'));bob.email='changed@example.test';db.commit()
        with patch('app.services.system_mail.send_email',side_effect=OSError) as mail:
            assert process_outbox(db)==0 and mail.call_count==1
            assert process_outbox(db)==0 and mail.call_count==1
        assert {x.status for x in db.scalars(select(EmailOutbox))}=={'unknown','suppressed'}
        db.get(SystemMailSettings,1).enabled=False;db.commit()
    assert login(a).status_code==200
    with maker() as db:assert len(list(db.scalars(select(EmailOutbox))))==2


def test_expired_sessions_excluded_and_denied(env):
    app,maker=env;c=TestClient(app,base_url='https://testserver');login(c)
    with maker() as db:
        row=db.scalar(select(Session));row.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1);db.commit()
    assert c.get('/api/v1/auth/me').status_code==401
    assert login(c).status_code==200 and len(rows(c))==1
