"""Account recovery: opaque one-use codes, encrypted delivery, no automatic login.
Password recovery preserves enrolled factors; MFA recovery requires independent
primary proof plus mailbox control and is never available for administrators.
"""
import json
from datetime import datetime,timedelta,timezone
from fastapi import Response, APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,Field
from sqlalchemy import select,delete,update,func,text
from sqlalchemy.orm import Session as DB
from app.database import get_db
from app.dependencies import only_admin
from app.models import User,Session,LoginChallenge,Passkey,ApiToken,SystemMailSettings
from app.security import random_token,token_hash,hash_password,encrypt_secret,verify_password
from app.services.auditing import audit
from app.services.strong_auth import enrolled
from app.services.system_mail import enqueue, policy_lock, current_config
from app.routes.auth import utc
from app.routes.security_factors import verify_account_password

router=APIRouter(tags=['Account recovery'])
PASSWORD='password_recovery'
MFA='mfa_recovery'
EMAIL_LOGIN='email_login'
GENERIC={'ok':True}
INVALID='Verifica di recupero scaduta o non valida'

class PasswordRequest(BaseModel):
    username:str=Field(min_length=1,max_length=254)
class PasswordFinish(BaseModel):
    code:str=Field(min_length=43,max_length=43)
    new_password:str=Field(min_length=10,max_length=200)
class MFARequest(BaseModel):
    challenge_token:str=Field(min_length=43,max_length=43)
class MFAFinish(MFARequest):
    code:str=Field(min_length=43,max_length=43)
    current_password:str=Field(min_length=1,max_length=1024)
class AdminPassword(BaseModel):
    new_password:str=Field(min_length=10,max_length=200)


def lock_user(db,user_id):
    return db.scalar(select(User).where(User.id==user_id).with_for_update().execution_options(populate_existing=True))


def available(db,user):
    from app.services.installation import mode
    return bool(user and user.active and not user.admin_disabled and not user.retired_at and user.email and mode(db)!='pending' and (user.account_source=='local' or mode(db)=='enterprise'))


def password_eligible(db,user):
    return available(db,user) and user.account_source=='local' and not user.mfa_reenroll_required and (user.role!='admin' or bool(enrolled(db,user)))


def mfa_eligible(db,user):
    return available(db,user) and user.role!='admin' and not user.is_owner and not user.recovery_password_reset and bool(enrolled(db,user))


def find_record(db,token,purpose,lock=False):
    query=select(LoginChallenge).where(LoginChallenge.token_hash==token_hash(token),LoginChallenge.purpose==purpose)
    if lock:query=query.with_for_update().execution_options(populate_existing=True)
    record=db.scalar(query)
    if not record or utc(record.expires_at)<=datetime.now(timezone.utc) or record.attempts>=5:return None
    return record


def issue(db,user,purpose,request,login=None):
    # Caller holds the account lock; one active code per account and purpose.
    policy_lock(db)
    config=current_config(db)
    if not config or not config.enabled:return
    now=datetime.now(timezone.utc)
    if db.bind.dialect.name=='postgresql':db.execute(text('SELECT pg_advisory_xact_lock(87204119213029)'))
    # Bound aggregate queue amplification across accounts as well as individual requests.
    if (db.scalar(select(func.count()).select_from(LoginChallenge).where(LoginChallenge.purpose.in_((PASSWORD,MFA,EMAIL_LOGIN)),LoginChallenge.expires_at>now)) or 0)>=100:return
    if db.scalar(select(LoginChallenge.id).where(LoginChallenge.user_id==user.id,LoginChallenge.purpose==purpose,LoginChallenge.expires_at>now).limit(1)):return
    db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==user.id,LoginChallenge.purpose==purpose))
    token=random_token();expires=now+timedelta(minutes=15)
    if login:expires=min(expires,utc(login.expires_at))
    record=LoginChallenge(user_id=user.id,token_hash=token_hash(token),purpose=purpose,
        challenge=json.dumps({'email':user.email,'login_id':login.id if login else None}),expires_at=expires)
    db.add(record);db.flush()
    en=user.locale=='en'
    subject=('XtraPEC: account recovery' if en else 'XtraPEC: recupero account')
    body=(('Enter this one-time code in XtraPEC. Do not share it. If you did not request recovery, ignore this email.' if en else 'Inserisci questo codice monouso in XtraPEC. Non condividerlo. Se non hai richiesto il recupero, ignora questa email.')+'\n\n'+token+'\n')
    if purpose==EMAIL_LOGIN:
        subject='XtraPEC: sign-in code' if en else 'XtraPEC: codice di accesso'
        body=('Enter this one-time sign-in code. Do not share it.' if en else 'Inserisci questo codice di accesso monouso. Non condividerlo.')+'\n\n'+token+'\n'
    enqueue(db,key=f'recovery:{record.id}',address=user.email,subject=subject,body=encrypt_secret(body),kind=purpose,user_id=user.id)
    audit(db,'auth.recovery_requested',user,request=request,details={'purpose':purpose})


def consume_record(db,user,token,purpose):
    row=find_record(db,token,purpose,True)
    if not row or row.user_id!=user.id or json.loads(row.challenge or '{}').get('email')!=user.email:raise HTTPException(401,INVALID)
    return row


def revoke(db,user):
    from app.services.ldap_cache import clear_cache
    clear_cache(user)
    db.execute(delete(Session).where(Session.user_id==user.id))
    db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==user.id))
    db.execute(update(ApiToken).where(ApiToken.created_by_id==user.id,ApiToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))


def reset_password(db,user,password):
    if user.account_source!='local':raise HTTPException(403,'La password LDAP si modifica nella directory')
    user.recovery_password_reset=bool(enrolled(db,user)) or bool(user.recovery_password_reset)
    from app.services.password_policy import validate_password
    user.password_hash=hash_password(validate_password(db,password));user.failed_attempts=0;user.locked_until=None
    revoke(db,user)


def reset_mfa(db,user):
    user.totp_secret_encrypted=None;user.totp_last_counter=None
    db.execute(delete(Passkey).where(Passkey.user_id==user.id))
    user.mfa_reenroll_required=True;user.recovery_password_reset=False
    revoke(db,user)


@router.post('/auth/recovery/password/request')
def password_request(data:PasswordRequest,request:Request,db:DB=Depends(get_db)):
    name=data.username.strip().lower()
    rows=list(db.scalars(select(User.id).where((User.username==name)|(User.email==name)).limit(2)))
    if len(rows)==1:
        user=lock_user(db,rows[0])
        if password_eligible(db,user):issue(db,user,PASSWORD,request)
    db.commit();return GENERIC


@router.post('/auth/recovery/password/confirm')
def password_confirm(data:PasswordFinish,request:Request,db:DB=Depends(get_db)):
    row=find_record(db,data.code,PASSWORD)
    user=lock_user(db,row.user_id) if row else None
    if not password_eligible(db,user):raise HTTPException(401,INVALID)
    if user.password_change_required and verify_password(data.new_password,user.password_hash):
        raise HTTPException(422,'La nuova password deve essere diversa da quella temporanea')
    consume_record(db,user,data.code,PASSWORD)
    reset_password(db,user,data.new_password)
    user.password_change_required=False  # the account holder chose this password
    audit(db,'auth.password_recovered',user,request=request);db.commit();return GENERIC


@router.post('/auth/recovery/mfa/request')
def mfa_request(data:MFARequest,request:Request,db:DB=Depends(get_db)):
    row=find_record(db,data.challenge_token,'login')
    user=lock_user(db,row.user_id) if row else None
    if mfa_eligible(db,user):
        row=find_record(db,data.challenge_token,'login',True)
        if row and row.user_id==user.id:issue(db,user,MFA,request,login=row)
    db.commit();return GENERIC


@router.post('/auth/recovery/mfa/confirm')
def mfa_confirm(data:MFAFinish,request:Request,db:DB=Depends(get_db)):
    login=find_record(db,data.challenge_token,'login')
    user=lock_user(db,login.user_id) if login else None
    if not mfa_eligible(db,user):raise HTTPException(401,INVALID)
    login=find_record(db,data.challenge_token,'login',True)
    row=consume_record(db,user,data.code,MFA)
    if not login or login.user_id!=user.id or json.loads(row.challenge).get('login_id')!=login.id:raise HTTPException(401,INVALID)
    # LDAP MUST be verified online, never with cached/offline credentials.
    if not verify_account_password(db,user,data.current_password):
        row.attempts+=1;db.commit();raise HTTPException(401,INVALID)
    reset_mfa(db,user)
    audit(db,'auth.mfa_recovered',user,request=request);db.commit();return GENERIC


def admin_target(db,request,admin,target_id,action):
    from app.routes.admin_actions import consume
    consume(db,request,admin,target_id,action)
    target=lock_user(db,target_id)
    if not available(db,target):raise HTTPException(404,'Utente non trovato')
    if target.id==admin.id or target.is_owner or (target.role=='admin' and not admin.is_owner):raise HTTPException(403,'Ripristino amministrativo non autorizzato')
    return target


@router.post('/users/{user_id}/reset-password')
def admin_password(user_id:str,data:AdminPassword,request:Request,admin:User=Depends(only_admin),db:DB=Depends(get_db)):
    target=admin_target(db,request,admin,user_id,'reset-password')
    reset_password(db,target,data.new_password)
    target.password_change_required=True
    audit(db,'auth.admin_password_reset',admin,request=request,details={'target_user_id':target.id});db.commit();return GENERIC


@router.post('/users/{user_id}/reset-mfa')
def admin_mfa(user_id:str,request:Request,admin:User=Depends(only_admin),db:DB=Depends(get_db)):
    target=admin_target(db,request,admin,user_id,'reset-mfa')
    reset_mfa(db,target)
    audit(db,'auth.admin_mfa_reset',admin,request=request,details={'target_user_id':target.id});db.commit();return GENERIC


def email_login_eligible(db,user):
    from app.services.strong_auth import effective_policy
    config=db.get(SystemMailSettings,1)
    return bool(mfa_eligible(db,user) and not user.mfa_reenroll_required and effective_policy(db,user)=='optional' and config and config.enabled)

class EmailLoginFinish(MFARequest):
    code:str=Field(min_length=43,max_length=43)

@router.post('/auth/mfa/email/request')
def email_login_request(data:MFARequest,request:Request,db:DB=Depends(get_db)):
    from app.routes.security_factors import locked_login
    login,user=locked_login(db,data.challenge_token)
    if not email_login_eligible(db,user):raise HTTPException(403,'Codice email non disponibile per questa policy')
    issue(db,user,EMAIL_LOGIN,request,login=login);db.commit();return GENERIC

@router.post('/auth/mfa/email/verify')
def email_login_verify(data:EmailLoginFinish,request:Request,response:Response,db:DB=Depends(get_db)):
    from app.routes.security_factors import locked_login,finish_login,invalid
    login,user=locked_login(db,data.challenge_token)
    if not email_login_eligible(db,user):raise HTTPException(403,'Codice email non disponibile per questa policy')
    record=find_record(db,data.code,EMAIL_LOGIN,True)
    if not record or record.user_id!=user.id or json.loads(record.challenge or '{}')!={'email':user.email,'login_id':login.id}:
        return invalid(db,login,'Codice email non valido o scaduto')
    db.delete(record)
    return finish_login(db,user,login,response,request,'email')
