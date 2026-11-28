"""Firebase Admin SDK for consumed App Check; HTTP v1 for one bounded FCM attempt."""
from contextlib import contextmanager
import json
import logging
from threading import Event, Lock, Thread, BoundedSemaphore
from datetime import datetime, timezone
import requests
import firebase_admin
from firebase_admin import app_check, credentials
from google.auth.transport.requests import Request as GoogleRequest
from jwt.exceptions import InvalidTokenError
from gateway.store import Fault

LOG = logging.getLogger('xtrapec.push')
SCOPE = 'https://www.googleapis.com/auth/firebase.messaging'


class Provider:
    def __init__(self, cfg):
        info=json.loads(cfg.credentials_file.read_bytes())
        if (info.get('type')!='service_account' or info.get('project_id')!=cfg.project
                or info.get('token_uri')!='https://oauth2.googleapis.com/token'
                or info.get('universe_domain','googleapis.com')!='googleapis.com'):
            raise ValueError('invalid service account identity')
        self.cfg=cfg
        cert=credentials.Certificate(info)
        self.app=firebase_admin.initialize_app(cert,{'projectId':cfg.project,'httpTimeout':4},name='xtrapec-push')
        self.oauth=cert.get_credential().with_scopes([SCOPE])
        self.endpoint='https://fcm.googleapis.com/v1/projects/'+cfg.project+'/messages:send'
        self.stop_event=Event()
        self.token_lock=Lock()
        self.token=None
        self.expiry=0
        self.slots=BoundedSemaphore(8)
        self.thread=None
        # Provider HTTP debug logs can contain credentials. Keep only fixed local events.
        for name in ('firebase_admin','google.auth','urllib3','requests','google.api_core','httpx','httpcore'):
            logging.getLogger(name).setLevel(logging.CRITICAL)

    def start(self):
        self.thread=Thread(target=self._refresh_loop,name='push-oauth',daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:self.thread.join(timeout=5)

    def _refresh_loop(self):
        while not self.stop_event.is_set():
            try:
                if not self._access(minimum=120):
                    with requests.Session() as session:
                        session.trust_env=False
                        request=GoogleRequest(session=session)
                        def bounded(*args,**kwargs):
                            kwargs['timeout']=4
                            return request(*args,**kwargs)
                        self.oauth.refresh(bounded)
                    expiry=self.oauth.expiry
                    if expiry is None or not self.oauth.token:
                        raise ValueError('missing OAuth lifetime')
                    if expiry.tzinfo is None:expiry=expiry.replace(tzinfo=timezone.utc)
                    with self.token_lock:
                        self.token,self.expiry=self.oauth.token,expiry.timestamp()
            except Exception:
                with self.token_lock:self.token,self.expiry=None,0
                LOG.warning('Firebase credential preflight unavailable')
            self.stop_event.wait(20)

    def _access(self, minimum=15):
        with self.token_lock:
            if self.expiry>datetime.now(timezone.utc).timestamp()+minimum:
                return self.token
            return None

    def ready(self):
        return bool(self._access())

    @contextmanager
    def slot(self):
        if not self.slots.acquire(blocking=False):
            raise Fault(429,'rate_limited')
        try:yield
        finally:self.slots.release()

    def attest(self, token):
        with self.slot():
            try:
                claims=app_check.verify_token(token,app=self.app,consume=True)
            except (ValueError,InvalidTokenError):
                raise Fault(401,'app_not_verified') from None
            except Exception:
                raise Fault(503,'attestation_unavailable') from None
            # SDK validates signature, issuer, expiration and project audience.
            # Missing consume response is fail-closed, not ordinary token acceptance.
            if not isinstance(claims,dict) or claims.get('sub')!=self.cfg.app_id or claims.get('already_consumed') is not False:
                raise Fault(401,'app_not_verified')

    def send(self, token, data, challenge=False):
        # Only the two internal message shapes are supported; no caller-supplied title/body.
        expected={'type','binding','challenge_id','nonce'} if challenge else {'type','binding'}
        if set(data)!=expected or data['type']!=('xtrapec_enroll' if challenge else 'xtrapec'):
            raise ValueError('internal push shape')
        access=self._access()
        if not access:raise Fault(503,'provider_unavailable')
        message={'token':token,'data':data,'android':{
            'priority':'HIGH' if not challenge else 'NORMAL',
            'ttl':'120s' if challenge else '60s',
            'collapse_key':'xtrapec_enroll' if challenge else 'xtrapec',
            'restricted_package_name':self.cfg.package,
        }}
        with self.slot():
            try:
                with requests.Session() as session:
                    session.trust_env=False
                    with session.post(self.endpoint,headers={'Authorization':'Bearer '+access,'Accept':'application/json'},
                                      json={'message':message},timeout=(1.5,2.0),verify=True,
                                      allow_redirects=False,stream=True) as response:
                        raw=response.raw.read(8193,decode_content=True)
                        if len(raw)>8192:raise ValueError('oversized response')
                        body=json.loads(raw)
                        if not isinstance(body,dict):raise ValueError('invalid response')
                        name=body.get('name')
                        if response.status_code==200 and isinstance(name,str) and name.startswith('projects/'+self.cfg.project+'/messages/'):
                            return 'accepted'
                        err=body.get('error')
                        details=err.get('details',[]) if isinstance(err,dict) else []
                        if response.status_code==404 and isinstance(details,list) and any(
                            isinstance(item,dict) and item.get('@type')=='type.googleapis.com/google.firebase.fcm.v1.FcmError'
                            and item.get('errorCode')=='UNREGISTERED' for item in details):
                            return 'revoked'
                        # Do not retry (unknown outcome), do not revoke for generic 404/400/403.
                        if response.status_code in (401,403):
                            # Do not clear the credential on a device-specific sender error; log no payload.
                            LOG.warning('Firebase send authorization rejected')
                        return 'unknown'
            except (requests.RequestException,OSError,ValueError,TypeError):
                return 'unknown'
