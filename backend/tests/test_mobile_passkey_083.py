"""Real synthetic ES256 WebAuthn ceremonies via the actual HTTP routes."""
import base64
import hashlib
import json
from unittest.mock import patch

import cbor2
import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.database import Base, get_db
from app.main import app, application
from app.models import LoginChallenge, Passkey, Session, User
from app.security import encrypt_secret, hash_password, token_hash
from app.services.mobile_identity import association, expected_origins

RP = 'pec.example.invalid'
WEB = 'https://' + RP
PACKAGE = 'it.xtrapec.android.test'
CERT = '12' * 32
PW = 'synthetic-password-42'
PREFIX = '/api/v1/auth/passkeys'
CAP = '/api/v1/mobile/capabilities'
DAL = '/.well-known/assetlinks.json'


def b64(value):
    return base64.urlsafe_b64encode(value).decode().rstrip('=')


NATIVE = 'android:apk-key-hash:' + b64(bytes.fromhex(CERT))


@pytest.fixture
def env(monkeypatch):
    cfg = get_settings()
    for name, value in {'cookie_secure': True, 'webauthn_rp_id': RP,
                        'webauthn_origin': WEB, 'android_passkey_package': PACKAGE,
                        'android_passkey_cert_sha256': CERT}.items():
        monkeypatch.setattr(cfg, name, value)
    engine = create_engine('sqlite+pysqlite://', poolclass=StaticPool,
                           connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    with maker() as db:
        password = hash_password(PW)
        db.add_all([User(username='alice', email='alice@example.test', password_hash=password,
                         strong_auth_policy='passkey'),
                    User(username='bob', email='bob@example.test', password_hash=password,
                         strong_auth_policy='passkey')])
        db.commit()

    def dep():
        with maker() as db:
            yield db

    app.dependency_overrides[get_db] = dep
    try:
        yield cfg, maker
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def client():
    # Do not enter TestClient lifespan: no real database/bootstrap or worker.
    return TestClient(application, base_url=WEB)


def cose(key):
    pub = key.public_key().public_numbers()
    return cbor2.dumps({1: 2, 3: -7, -1: 1, -2: pub.x.to_bytes(32, 'big'),
                        -3: pub.y.to_bytes(32, 'big')})


def enroll(maker, both=False):
    key = ec.generate_private_key(ec.SECP256R1())
    cid = bytes(range(16))
    with maker() as db:
        user = db.scalar(select(User).where(User.username == 'alice'))
        db.add(Passkey(user_id=user.id, label='Synthetic', credential_id=b64(cid),
                       credential_public_key=b64(cose(key)), sign_count=1))
        if both:
            user.strong_auth_policy = 'both'
            user.totp_secret_encrypted = encrypt_secret('TESTSECRET')
        db.commit()
    return key, cid


def login(c, user='alice'):
    r = c.post('/api/v1/auth/login', json={'username': user, 'password': PW})
    assert r.status_code == 200, r.text
    return r.json()


def begin(c):
    token = login(c)['challenge_token']
    assert not c.cookies.get('mp_session')
    r = c.post(PREFIX + '/login/options', json={'challenge_token': token})
    assert r.status_code == 200, r.text
    assert r.json()['options']['rpId'] == RP
    return token, r.json()['options']['challenge']


def assertion(key, cid, challenge, origin=NATIVE, rp=RP, flags=5, count=2):
    data = json.dumps({'type': 'webauthn.get', 'challenge': challenge, 'origin': origin}).encode()
    auth = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + count.to_bytes(4, 'big')
    signature = key.sign(auth + hashlib.sha256(data).digest(), ec.ECDSA(hashes.SHA256()))
    return {'id': b64(cid), 'rawId': b64(cid), 'type': 'public-key',
            'response': {'clientDataJSON': b64(data), 'authenticatorData': b64(auth),
                         'signature': b64(signature)}}


def verify(c, token, credential, **kwargs):
    return c.post(PREFIX + '/login/verify', json={'challenge_token': token, 'credential': credential}, **kwargs)


def csrf(c):
    return {'X-CSRF-Token': c.cookies.get('mp_csrf') or ''}


def registration(c):
    r = c.post(PREFIX + '/register/options', headers=csrf(c))
    assert r.status_code == 200, r.text
    assert r.json()['options']['rp']['id'] == RP
    return r.json()['challenge_token'], r.json()['options']['challenge']


def attestation(key, cid, challenge, origin=NATIVE, rp=RP, flags=0x45):
    data = json.dumps({'type': 'webauthn.create', 'challenge': challenge, 'origin': origin}).encode()
    auth = (hashlib.sha256(rp.encode()).digest() + bytes([flags]) + bytes(4)
            + bytes(16) + len(cid).to_bytes(2, 'big') + cid + cose(key))
    return {'id': b64(cid), 'rawId': b64(cid), 'type': 'public-key',
            'response': {'clientDataJSON': b64(data),
                         'attestationObject': b64(cbor2.dumps({'fmt': 'none', 'attStmt': {}, 'authData': auth}))}}


def register(c, token, credential, headers=None):
    return c.post(PREFIX + '/register/verify', headers=csrf(c) if headers is None else headers,
                  json={'challenge_token': token, 'credential': credential, 'label': 'Synthetic'})


def test_disabled_and_invalid_config(env, monkeypatch):
    cfg, _ = env
    c = client()
    for name, bad in [('android_passkey_package', ''), ('android_passkey_package', 'other.app'),
                      ('android_passkey_cert_sha256', ''), ('android_passkey_cert_sha256', '00'*32),
                      ('android_passkey_cert_sha256', '12:'*32), ('cookie_secure', False),
                      ('webauthn_origin', 'http://' + RP), ('webauthn_origin', WEB + ':443'),
                      ('webauthn_origin', WEB + ':444'), ('webauthn_origin', WEB + '/path'),
                      ('webauthn_origin', 'https://sub.' + RP), ('webauthn_origin', 'https://user@' + RP),
                      ('webauthn_origin', 'https://[')]:
        with monkeypatch.context() as m:
            m.setattr(cfg, name, bad)
            r = c.get(CAP)
            assert r.json() == {'contract': 1, 'passkey': False, 'push': False, 'push_contract': 2}
            r = c.get(DAL)
            assert r.status_code == 404 and r.headers['cache-control'] == 'no-store'
    for rp in ('localhost', '127.0.0.1', 'bad..example.invalid', '-bad.example.invalid'):
        assert association(rp, 'https://' + rp) is None
    assert expected_origins(RP, WEB + ':444') == WEB + ':444'
    c.close()


def test_enabled_dal_and_host(env, monkeypatch):
    cfg, _ = env
    c = client()
    for package in (PACKAGE, 'it.xtrapec.android'):
        monkeypatch.setattr(cfg, 'android_passkey_package', package)
        monkeypatch.setattr(cfg, 'android_passkey_cert_sha256', ':'.join(['12']*32))
        r = c.get(CAP)
        assert r.json() == {'contract': 1, 'passkey': True, 'push': False, 'push_contract': 2,
                            'passkey_package': package, 'passkey_fingerprint': ':'.join(['12']*32)}
        r = c.get(DAL)
        assert r.status_code == 200 and r.headers['content-type'].startswith('application/json')
        assert r.headers['cache-control'] == 'no-store' and r.headers['x-content-type-options'] == 'nosniff'
        assert r.json() == [{'relation': ['delegate_permission/common.get_login_creds'],
                             'target': {'namespace': 'android_app', 'package_name': package,
                                        'sha256_cert_fingerprints': [':'.join(['12']*32)]}}]
        assert c.get(DAL, headers={'Host': 'other.example.invalid'}).status_code == 404
        assert not c.get(CAP, headers={'Host': 'other.example.invalid'}).json()['passkey']
        assert expected_origins(RP, WEB) == [WEB, NATIVE]
    c.close()


def test_login_native_and_web(env):
    _, maker = env
    key, cid = enroll(maker)
    for count, origin in ((2, NATIVE), (3, WEB)):
        c = client()
        token, challenge = begin(c)
        proof = assertion(key, cid, challenge, origin=origin, count=count)
        r = verify(c, token, proof)
        assert r.status_code == 200 and r.json()['ok'], r.text
        assert c.cookies.get('mp_session') and c.get('/api/v1/auth/me').status_code == 200
        assert verify(c, token, proof).status_code == 401
        c.close()
    with maker() as db:
        assert db.scalar(select(Passkey)).sign_count == 3
        assert all(s.mfa_methods == ['passkey'] and not s.mfa_pending for s in db.scalars(select(Session)))


def test_login_invalid_proofs(env):
    _, maker = env
    key, cid = enroll(maker)
    for bad in ({'origin': 'android:apk-key-hash:' + b64(b'\x13'*32)}, {'origin': WEB+'.other'},
                {'rp': 'other.example.invalid'}, {'flags': 1}, {'count': 1},
                {'challenge': b64(b'\x99'*32)}, {'key': ec.generate_private_key(ec.SECP256R1())}):
        c = client()
        token, challenge = begin(c)
        args = {'key': key, 'cid': cid, 'challenge': challenge, **bad}
        r = verify(c, token, assertion(**args), headers={'Origin': WEB})
        assert r.status_code == 401 and not c.cookies.get('mp_session'), r.text
        with maker() as db:
            row = db.scalar(select(LoginChallenge).where(LoginChallenge.token_hash == token_hash(token)))
            assert row.attempts == 1
        c.close()
    with maker() as db:
        assert db.scalar(select(Passkey)).sign_count == 1
        assert db.scalar(select(Session)) is None


def test_login_both_policy(env):
    _, maker = env
    key, cid = enroll(maker, both=True)
    c = client()
    token, challenge = begin(c)
    r = verify(c, token, assertion(key, cid, challenge))
    assert r.status_code == 200 and r.json()['mfa_required'] and r.json()['methods'] == ['totp']
    assert not c.cookies.get('mp_session')
    with patch('app.routes.security_factors.match_counter', return_value=12345):
        r = c.post('/api/v1/auth/mfa/login', json={'challenge_token': r.json()['challenge_token'], 'code': '123456'})
    assert r.status_code == 200 and r.json()['ok'], r.text
    assert c.get('/api/v1/auth/me').status_code == 200
    c.close()
    with maker() as db:
        assert set(db.scalar(select(Session)).mfa_methods) == {'totp', 'passkey'}


def test_registration_native_and_web(env):
    _, maker = env
    c = client()
    assert login(c)['user']['mfa_setup_required']
    for n, origin in ((1, NATIVE), (2, WEB)):
        token, challenge = registration(c)
        proof = attestation(ec.generate_private_key(ec.SECP256R1()), bytes([n])*16, challenge, origin=origin)
        r = register(c, token, proof)
        assert r.status_code == 200 and not r.json()['user']['mfa_setup_required'], r.text
        assert register(c, token, proof).status_code == 401
    c.close()
    with maker() as db:
        assert len(list(db.scalars(select(Passkey)))) == 2


def test_registration_negative_controls(env):
    _, maker = env
    c, other, anonymous = client(), client(), client()
    assert login(c)['user']['mfa_setup_required']
    assert login(other, 'bob')['user']['mfa_setup_required']
    token, challenge = registration(c)
    key = ec.generate_private_key(ec.SECP256R1())
    cid = b'\x22'*16
    good = attestation(key, cid, challenge)
    assert register(anonymous, token, good).status_code == 401
    assert register(c, token, good, headers={}).status_code == 403
    assert register(other, token, good).status_code == 403
    for bad in ({'origin': 'android:apk-key-hash:' + b64(b'\x13'*32)}, {'rp': 'other.example.invalid'},
                {'flags': 0x41}, {'challenge': b64(b'\x99'*32)}):
        args = {'key': key, 'cid': cid, 'challenge': challenge, **bad}
        assert register(c, token, attestation(**args)).status_code == 401
    with maker() as db:
        assert db.scalar(select(Passkey)) is None
    assert register(c, token, good).status_code == 200
    for x in (c, other, anonymous):
        x.close()


def test_disable_during_challenge_preserves_browser(env, monkeypatch):
    cfg, maker = env
    key, cid = enroll(maker)
    c = client()
    token, challenge = begin(c)
    monkeypatch.setattr(cfg, 'android_passkey_package', '')
    assert verify(c, token, assertion(key, cid, challenge)).status_code == 401
    assert not c.cookies.get('mp_session')
    assert verify(c, token, assertion(key, cid, challenge, origin=WEB)).status_code == 200
    c.close()


def test_stale_setup_session_cannot_add_passkey_after_first_enrollment(env):
    _, maker = env
    first, stale = client(), client()
    try:
        assert login(first)['user']['mfa_setup_required']
        assert login(stale)['user']['mfa_setup_required']
        token1, challenge1 = registration(first)
        token2, challenge2 = registration(stale)
        proof1 = attestation(ec.generate_private_key(ec.SECP256R1()), b'a'*16, challenge1)
        proof2 = attestation(ec.generate_private_key(ec.SECP256R1()), b'b'*16, challenge2)
        assert register(first, token1, proof1).status_code == 200
        assert register(stale, token2, proof2).status_code == 401
        assert stale.post(PREFIX + '/register/options', headers=csrf(stale)).status_code == 401
        assert first.get('/api/v1/auth/me').status_code == 200
        with maker() as db:
            assert len(list(db.scalars(select(Passkey)))) == 1
    finally:
        first.close()
        stale.close()


def test_totp_confirmation_invalidates_other_setup_challenges(env):
    _, maker = env
    with maker() as db:
        db.scalar(select(User).where(User.username == 'alice')).strong_auth_policy = 'totp'
        db.commit()
    c = client()
    try:
        assert login(c)['user']['mfa_setup_required']
        tokens = []
        for _ in range(2):
            r = c.post('/api/v1/auth/mfa/setup', headers=csrf(c), json={'current_password': PW})
            assert r.status_code == 200, r.text
            tokens.append(r.json()['challenge_token'])
        with patch('app.routes.security_factors.match_counter', return_value=12345):
            r = c.post('/api/v1/auth/mfa/confirm', headers=csrf(c),
                       json={'challenge_token': tokens[0], 'code': '123456'})
            assert r.status_code == 200, r.text
            with maker() as db:
                original = db.scalar(select(User).where(User.username == 'alice')).totp_secret_encrypted
            r = c.post('/api/v1/auth/mfa/confirm', headers=csrf(c),
                       json={'challenge_token': tokens[1], 'code': '123456'})
            assert r.status_code == 401, r.text
        with maker() as db:
            assert db.scalar(select(User).where(User.username == 'alice')).totp_secret_encrypted == original
            assert db.scalar(select(LoginChallenge.id).where(LoginChallenge.purpose == 'totp_setup')) is None
    finally:
        c.close()
