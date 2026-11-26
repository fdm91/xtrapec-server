"""Synthetic test helper: actual TOTP step-up, never a mocked guard."""
import time
from datetime import datetime,timedelta,timezone
from starlette.requests import Request
from app.models import Session
from app.security import encrypt_secret,random_token,token_hash
from app.services.mfa import generate_totp_secret,code_for_counter
from app.routes import admin_actions

def request(session,proof=None):
    headers=[] if proof is None else [(b'x-xtrapec-admin-proof',proof.encode())]
    r=Request({'type':'http','method':'POST','path':'/api/v1/admin-test','headers':headers,'client':('127.0.0.1',1234),'scheme':'https','server':('test.example.org',443)})
    r.state.session=session
    return r

def setup_actor(db,actor):
    secret=generate_totp_secret();actor.totp_secret_encrypted=encrypt_secret(secret);actor.totp_last_counter=None
    session=Session(user_id=actor.id,token_hash=token_hash(random_token()),csrf_hash=token_hash(random_token()),mfa_methods=['totp'],mfa_pending=False,mfa_verified=True,expires_at=datetime.now(timezone.utc)+timedelta(hours=1))
    db.add(session);db.commit()
    return session,secret

def authorize(db,actor,target_id,action):
    session,secret=setup_actor(db,actor)
    r=request(session);c=admin_actions.begin(admin_actions.BeginAction(target_id=target_id,action=action),r,actor,db)
    p=admin_actions.verify(admin_actions.VerifyAction(target_id=target_id,action=action,challenge_token=c['challenge_token'],method='totp',code=code_for_counter(secret,int(time.time())//30)),r,actor,db)
    return request(session,p['proof'])
