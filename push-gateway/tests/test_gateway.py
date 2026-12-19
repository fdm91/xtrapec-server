"""Synthetic provider only. No live Firebase calls or secrets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
import inspect
import time
from unittest.mock import Mock, MagicMock
from threading import BoundedSemaphore
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from gateway.api import create_app
from gateway.config import Config
from gateway.store import Store, Fault, opaque, digest, CHALLENGE_TTL, GRANT_TTL
from gateway.provider import Provider

TOKEN='synthetic_fcm_token:'+'A'*100
ATTEST='synthetic.test.'+'A'*40


class FakeProvider:
    def __init__(self):
        self.up=True;self.used=set();self.sent=[];self.result='accepted'
    def start(self):pass
    def stop(self):pass
    def ready(self):return self.up
    def attest(self,token):
        if token in self.used:raise Fault(401,'app_not_verified')
        self.used.add(token)
    def send(self,token,data,challenge=False):
        self.sent.append((token,dict(data),challenge))
        return self.result


@pytest.fixture
def env(tmp_path):
    cfg=Config('xtrapec-example-test','1:123456789012:android:0123456789abcdef',
               'it.xtrapec.android.test','test',tmp_path/'unused',Fernet.generate_key(),
               tmp_path/'registry.sqlite3',True,True)
    now=[int(time.time())]
    store=Store(cfg.database,cfg.key,'test-identity',clock=lambda:now[0])
    fb=FakeProvider()
    with TestClient(create_app(cfg,store,fb)) as client:
        yield client,store,fb,now,cfg


def begin(client,binding,attest=ATTEST,token=TOKEN):
    return client.post('/v1/enroll/start',headers={'X-Firebase-AppCheck':attest},
                       json={'contract':2,'binding':binding,'token':token})


def confirm(client,binding,cid,nonce,attest=ATTEST+'b'):
    return client.post('/v1/enroll/confirm',headers={'X-Firebase-AppCheck':attest},
                       json={'contract':2,'binding':binding,'challenge_id':cid,'nonce':nonce})


def enroll(env,binding=None,token=TOKEN,suffix=''):
    c,store,fb,now,cfg=env
    binding=binding or opaque()
    response=begin(c,binding,ATTEST+suffix,token)
    assert response.status_code==202,response.text
    data=response.json()
    assert set(data)=={'contract','challenge_id','expires_at'}
    target,payload,challenge=fb.sent[-1]
    assert target==token and challenge
    assert payload['binding']==binding and payload['challenge_id']==data['challenge_id']
    assert payload['nonce'] not in response.text
    result=confirm(c,binding,data['challenge_id'],payload['nonce'],ATTEST+'b'+suffix)
    assert result.status_code==201,result.text
    return result.json()['grant'],binding,result.json()['expires_at']


def call(c,path,grant,binding,**extra):
    return c.post(path,headers={'Authorization':'Bearer '+grant},
                  json={'contract':2,'binding':binding,**extra})


def test_status_readiness_and_no_store(env):
    c,s,p,n,cfg=env
    assert c.get('/v1/status').json()=={'contract':2,'ready':True}
    p.up=False
    assert c.get('/v1/status').json()=={'contract':2,'ready':False}
    assert begin(c,opaque()).status_code==503
    assert c.get('/healthz').status_code==200
    assert c.get('/v1/status').headers['cache-control']=='no-store'
    assert c.get('/docs').status_code==404
    assert c.get('/docs').headers['cache-control']=='no-store'


def test_delivery_contract_encrypted_and_scoped(env):
    c,s,p,n,cfg=env
    grant,binding,expires=enroll(env)
    assert expires==n[0]+GRANT_TTL
    with s.connect() as db:
        row=db.execute('SELECT hash,token_hash,token_cipher FROM grants').fetchone()
        assert row[0]==digest(grant) and row[1]!=TOKEN and TOKEN.encode() not in row[2]
        assert s.cipher.decrypt(row[2]).decode()==TOKEN
        assert db.execute('SELECT count(*) FROM pending').fetchone()==(0,)
    r=call(c,'/v1/grants/verify',grant,binding)
    assert r.json()=={'contract':2,'valid':True,'expires_at':expires}
    assert call(c,'/v1/deliver',grant,opaque()).status_code==404
    assert call(c,'/v1/deliver',opaque(),binding).status_code==404
    assert call(c,'/v1/deliver',grant,binding,token='other').status_code==422
    assert call(c,'/v1/deliver',grant,binding,title='custom').status_code==422
    assert len(p.sent)==1
    r=call(c,'/v1/deliver',grant,binding)
    assert r.status_code==202 and r.json()=={'contract':2,'accepted':True}
    assert p.sent[-1]==(TOKEN,{'type':'xtrapec','binding':binding},False)
    assert call(c,'/v1/deliver',grant,binding).status_code==429
    assert len(p.sent)==2
    n[0]+=16
    assert call(c,'/v1/deliver',grant,binding).status_code==202


def test_nonce_only_in_fcm_no_replay_or_cross_binding(env):
    c,s,p,n,cfg=env
    binding=opaque()
    r=begin(c,binding)
    assert r.status_code==202
    cid=r.json()['challenge_id']; nonce=p.sent[-1][1]['nonce']
    assert begin(c,binding).status_code==401
    assert confirm(c,binding,cid,opaque(),ATTEST+'1').status_code==401
    assert confirm(c,opaque(),cid,nonce,ATTEST+'2').status_code==401
    assert confirm(c,binding,cid,nonce,ATTEST+'3').status_code==201
    assert confirm(c,binding,cid,nonce,ATTEST+'4').status_code==401


def test_expired_challenge_never_mints_grant(env):
    c,s,p,n,cfg=env
    binding=opaque();r=begin(c,binding)
    nonce=p.sent[-1][1]['nonce']
    n[0]+=CHALLENGE_TTL
    assert confirm(c,binding,r.json()['challenge_id'],nonce).status_code==401


def test_rotation_only_after_possession_and_old_grant_revoked(env):
    c,s,p,n,cfg=env
    old,binding,_=enroll(env)
    new_binding=opaque()
    r=begin(c,new_binding,ATTEST+'1')
    assert r.status_code==202
    assert call(c,'/v1/grants/verify',old,binding).status_code==200
    nonce=p.sent[-1][1]['nonce']
    new=confirm(c,new_binding,r.json()['challenge_id'],nonce,ATTEST+'2').json()['grant']
    assert call(c,'/v1/deliver',old,binding).json()=={'contract':2,'code':'grant_revoked'}
    assert call(c,'/v1/grants/verify',new,new_binding).status_code==200
    s.provider_revoked(old,binding)
    assert call(c,'/v1/grants/verify',new,new_binding).status_code==200


def test_revocation_even_when_provider_down(env):
    c,s,p,n,cfg=env
    grant,binding,_=enroll(env)
    p.up=False
    assert call(c,'/v1/grants/revoke',grant,binding).json()=={'contract':2,'revoked':True}
    assert call(c,'/v1/grants/revoke',grant,binding).status_code==200
    p.up=True
    assert call(c,'/v1/deliver',grant,binding).status_code==410
    with s.connect() as db:
        assert db.execute('SELECT token_cipher,token_hash,revoked FROM grants').fetchone()==(None,None,1)


def test_provider_unknown_no_retry_no_revocation(env):
    c,s,p,n,cfg=env
    grant,binding,_=enroll(env)
    p.result='unknown'
    assert call(c,'/v1/deliver',grant,binding).json()=={'contract':2,'code':'delivery_unknown'}
    assert call(c,'/v1/grants/verify',grant,binding).status_code==200
    assert call(c,'/v1/deliver',grant,binding).status_code==429
    assert len(p.sent)==2
    n[0]+=16;p.result='revoked'
    assert call(c,'/v1/deliver',grant,binding).json()=={'contract':2,'code':'grant_revoked'}
    assert call(c,'/v1/grants/verify',grant,binding).status_code==410


def test_challenge_failure_abandons_pending(env):
    c,s,p,n,cfg=env
    p.result='unknown';binding=opaque()
    assert begin(c,binding).status_code==503
    with s.connect() as db:
        assert db.execute('SELECT count(*) FROM pending').fetchone()==(0,)
        assert db.execute('SELECT count(*) FROM grants').fetchone()==(0,)


def test_concurrent_confirm_and_claim_are_atomic(env):
    c,s,p,n,cfg=env
    binding=opaque()
    cid,nonce,_=s.start(TOKEN,binding)
    def try_confirm(_):
        try:return s.confirm(cid,nonce,binding)[0]
        except Fault:return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(try_confirm,range(16)))
    grants=[g for g in results if g]
    assert len(grants)==1
    def try_claim(_):
        try:return s.claim(grants[0],binding)
        except Fault:return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(try_claim,range(16))).count(TOKEN)==1


def test_reopen_preserves_coalescing_and_identity_mismatch(env):
    c,s,p,n,cfg=env
    grant,binding,_=enroll(env)
    assert s.claim(grant,binding)==TOKEN
    reopened=Store(cfg.database,cfg.key,'test-identity',clock=lambda:n[0])
    with pytest.raises(Fault) as e:reopened.claim(grant,binding)
    assert e.value.status==429
    with pytest.raises(ValueError):Store(cfg.database,Fernet.generate_key(),'test-identity')
    with pytest.raises(ValueError):Store(cfg.database,cfg.key,'different-project')


def test_malformed_bodies_never_echo_credentials(env):
    c,s,p,n,cfg=env
    r=c.post('/v1/deliver',headers={'Authorization':'Bearer '+ATTEST},json={'contract':True,'binding':ATTEST})
    assert r.status_code==422 and ATTEST not in r.text
    r=c.post('/v1/deliver',headers={'Content-Type':'application/json'},content=b'{"contract":2,"contract":2}')
    assert r.status_code==422
    assert c.post('/v1/deliver',headers={'Content-Type':'application/json'},content=b'x'*8193).status_code==413
    assert c.post('/v1/deliver',content=b'not JSON').status_code==415
    assert not p.sent


def test_gateway_respects_backend_adapter_contract(env,monkeypatch):
    # The real installation-side adapter is used with a local synthetic transport.
    import importlib.util
    import sys
    from types import ModuleType

    c, _, _, _, cfg = env
    settings = SimpleNamespace(
        mobile_push_gateway_enabled=False,
        mobile_push_gateway_url='https://gateway.example.invalid',
        mobile_push_gateway_project=cfg.project,
        mobile_push_gateway_app_id=cfg.app_id,
        mobile_push_gateway_client_api_key='synthetic-client-api-key',
    )
    config = ModuleType('app.config')
    config.get_settings = lambda: settings
    path = Path(__file__).resolve().parents[2] / 'backend/app/services/mobile_push_relay.py'
    spec = importlib.util.spec_from_file_location('relay', path)
    relay = importlib.util.module_from_spec(spec)
    with monkeypatch.context() as imports:
        imports.setitem(sys.modules, 'app.config', config)
        spec.loader.exec_module(relay)

    def transport(origin, path, operation, payload, headers):
        assert origin == settings.mobile_push_gateway_url
        response = c.request('GET' if operation == 'status' else 'POST',
                             path, json=payload, headers=headers)
        return response.status_code, response.json()

    grant, binding, expiry = enroll(env)
    monkeypatch.setattr(relay, '_pinned_request', transport)
    assert relay.ready() is False
    settings.mobile_push_gateway_enabled = True
    assert relay.ready()
    assert int(relay.verify_grant(grant,binding).timestamp())==expiry
    assert relay.deliver(grant,binding)==relay.Outcome.ACCEPTED
    call(c,'/v1/grants/revoke',grant,binding)
    assert relay.deliver(grant,binding)==relay.Outcome.REVOKED


@pytest.mark.parametrize('claims',[{}, {'sub':'other','already_consumed':False},
                                  {'sub':'expected','already_consumed':True},
                                  {'sub':'expected'}])
def test_sdk_attestation_fail_closed(monkeypatch,claims):
    obj=Provider.__new__(Provider);obj.slots=BoundedSemaphore(8);obj.cfg=SimpleNamespace(app_id='expected');obj.app=object()
    from gateway import provider
    verify=Mock(return_value=claims);monkeypatch.setattr(provider.app_check,'verify_token',verify)
    with pytest.raises(Fault) as e:obj.attest(ATTEST)
    assert e.value.status==401
    verify.assert_called_once_with(ATTEST,app=obj.app,consume=True)


def test_fcm_http_v1_exact_payload_no_redirect_or_retry(monkeypatch):
    from gateway import provider
    obj=Provider.__new__(Provider);obj.slots=BoundedSemaphore(8)
    obj.cfg=SimpleNamespace(package='it.xtrapec.android.test',project='xtrapec-example-test')
    obj.endpoint='https://fcm.googleapis.com/v1/projects/xtrapec-example-test/messages:send'
    obj._access=lambda:'synthetic-oauth'
    session=MagicMock()
    active=session.__enter__.return_value
    response=active.post.return_value.__enter__.return_value
    response.status_code=200;response.raw.read.return_value=b'{"name":"projects/xtrapec-example-test/messages/1"}'
    monkeypatch.setattr(provider.requests,'Session',lambda:session)
    binding=opaque()
    assert obj.send(TOKEN,{'type':'xtrapec','binding':binding})=='accepted'
    args,kwargs=active.post.call_args
    assert args==(obj.endpoint,) and kwargs['allow_redirects'] is False and kwargs['verify'] is True
    assert kwargs['json']=={'message':{'token':TOKEN,'data':{'type':'xtrapec','binding':binding},
      'android':{'priority':'HIGH','ttl':'60s','collapse_key':'xtrapec','restricted_package_name':obj.cfg.package}}}
    response.status_code=404;response.raw.read.return_value=b'{"error":{"details":[]}}'
    assert obj.send(TOKEN,{'type':'xtrapec','binding':binding})=='unknown'
    response.raw.read.return_value=b'{"error":{"details":[{"@type":"type.googleapis.com/google.firebase.fcm.v1.FcmError","errorCode":"UNREGISTERED"}]}}'
    assert obj.send(TOKEN,{'type':'xtrapec','binding':binding})=='revoked'
    assert active.post.call_count==3
    with pytest.raises(ValueError):obj.send(TOKEN,{'type':'xtrapec','binding':binding,'title':'bad'})


def test_real_sdk_has_consume():
    from firebase_admin import app_check
    assert 'consume' in inspect.signature(app_check.verify_token).parameters
