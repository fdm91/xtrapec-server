"""One-use step-up proof for sensitive user administration. No new database schema."""
from datetime import datetime,timedelta,timezone
from typing import Literal
from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,Field
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin
from app.models import LoginChallenge,User
from app.routes.impersonation import Verify,locked_session,issue_proof,verify_factor
from app.services.impersonation import utc
from app.services.strong_auth import enrolled
from app.security import random_token,token_hash
from app.services.auditing import audit

router=APIRouter(prefix='/auth/admin-actions',tags=['Administrative step-up'])
Action=Literal['reset-password','reset-mfa','deactivate','retire']
PURPOSES={a:'admin_'+a.replace('-','_') for a in ('reset-password','reset-mfa','deactivate','retire')}
VERIFIED='admin_verified'

class BeginAction(BaseModel):
    target_id:str=Field(min_length=1,max_length=36)
    action:Action

class VerifyAction(Verify):
    action:Action
    target_id:str=Field(min_length=1,max_length=36)

def check_target(db,actor,target_id,action):
    target=db.get(User,target_id,populate_existing=True)
    if not target or target.retired_at:raise HTTPException(404,'Utente non trovato')
    if target.id==actor.id or target.is_owner or (target.role=='admin' and not actor.is_owner):raise HTTPException(403,'Operazione amministrativa non autorizzata')
    if action.startswith('reset-') and (not target.active or target.admin_disabled):raise HTTPException(403,'Utente non disponibile')
    if action=='reset-password' and target.account_source!='local':raise HTTPException(403,'La password LDAP si modifica nella directory')
    return target

@router.post('/begin')
def begin(data:BeginAction,request:Request,actor:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    session=locked_session(db,request,actor)
    target=check_target(db,actor,data.target_id,data.action)
    return issue_proof(db,request,actor,session,target,PURPOSES[data.action])

@router.post('/verify')
def verify(data:VerifyAction,request:Request,actor:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    session=locked_session(db,request,actor)
    check_target(db,actor,data.target_id,data.action)
    now=datetime.now(timezone.utc)
    row=db.scalar(select(LoginChallenge).where(LoginChallenge.purpose==PURPOSES[data.action],LoginChallenge.bound_session_id==session.id,LoginChallenge.user_id==actor.id,LoginChallenge.target_user_id==data.target_id,LoginChallenge.token_hash==token_hash(data.challenge_token)).with_for_update())
    if not row or utc(row.expires_at)<=now or row.attempts>=5:raise HTTPException(401,'Verifica scaduta o non valida')
    verify_factor(db,row,actor,request,data,now)
    token=random_token();row.token_hash=token_hash(token);row.purpose=VERIFIED
    row.challenge=data.action;row.completed_methods=[data.method]
    row.expires_at=min(utc(row.expires_at),utc(session.expires_at),now+timedelta(seconds=90))
    audit(db,'auth.admin_action_verified',actor,request=request,details={'target_user_id':data.target_id,'action':data.action,'method':data.method})
    db.commit();return {'proof':token}

def consume(db,request,actor,target_id,action):
    # No recent-login fallback and no email MFA. Consume atomically with the mutation.
    token=request.headers.get('X-XtraPEC-Admin-Proof','')
    if not isinstance(token,str) or not 32<=len(token)<=128:raise HTTPException(403,'Verifica MFA amministrativa richiesta')
    session=locked_session(db,request,actor)
    check_target(db,actor,target_id,action)
    row=db.scalar(select(LoginChallenge).where(LoginChallenge.purpose==VERIFIED,LoginChallenge.bound_session_id==session.id,LoginChallenge.user_id==actor.id,LoginChallenge.target_user_id==target_id,LoginChallenge.token_hash==token_hash(token)).with_for_update())
    if not row or row.challenge!=action or utc(row.expires_at)<=datetime.now(timezone.utc) or not set(row.completed_methods or []) & enrolled(db,actor):raise HTTPException(403,'Verifica MFA amministrativa richiesta')
    db.delete(row)
    db.flush()
