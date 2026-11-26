from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session as OrmSession
from app.config import get_settings
from app.database import get_db
from app.dependencies import COOKIE_NAME, current_user, only_admin
from app.models import Session, User, LoginChallenge, Passkey, LdapConfiguration, SessionSettings
from app.schemas import LoginIn, PasswordIn, PreferencesIn
from app.security import hash_password, random_token, token_hash, verify_password
from app.serializers import auth_user_out
from app.services.auditing import audit
from app.services.strong_auth import effective_policy, enrolled, fulfilled
from app.services.session_security import MAX_MINUTES, policy as session_policy, metadata, enqueue_login_notice

router = APIRouter(prefix='/auth', tags=['Authentication'])


def create_authenticated_session(db, user, response, *, mfa_pending=False, mfa_verified=False,
                                 mfa_methods=None, remember_requested=False, request=None):
    now = datetime.now(timezone.utc)
    config = session_policy(db, lock=True)
    remembered = bool(remember_requested and config['remember_enabled'] and not mfa_pending and not user.password_change_required)
    duration = MAX_MINUTES if remembered else config['duration_minutes']
    token, csrf = random_token(), random_token()
    login_ip, user_agent = metadata(request, db)
    session = Session(user_id=user.id, token_hash=token_hash(token), csrf_hash=token_hash(csrf),
                      expires_at=now + timedelta(minutes=duration), remembered=remembered,
                      login_ip=login_ip, user_agent=user_agent,
                      mfa_pending=mfa_pending, mfa_verified=mfa_verified, mfa_methods=mfa_methods or [],last_activity_at=now)
    db.add(session)
    db.flush()
    # Ordinary cookies are browser-session cookies; DB expiry is always absolute.
    max_age = duration * 60 if remembered else None
    response.set_cookie(COOKIE_NAME, token, httponly=True, secure=get_settings().cookie_secure,
                        samesite='strict', path='/api', max_age=max_age)
    response.set_cookie('mp_csrf', csrf, httponly=False, secure=get_settings().cookie_secure,
                        samesite='strict', path='/', max_age=max_age)
    if not mfa_pending:
        enqueue_login_notice(db, user, session)
    return csrf


def utc(value: datetime):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


@router.post('/login')
def login(payload: LoginIn, response: Response, request: Request, db: OrmSession = Depends(get_db)):
    login_name = payload.username.strip().lower()
    user = db.scalar(select(User).where(or_(User.email == login_name, User.username == login_name)).with_for_update())
    now = datetime.now(timezone.utc)
    if user and user.locked_until and utc(user.locked_until) > now:
        raise HTTPException(429, 'Accesso temporaneamente sospeso')
    valid_password = False
    cached_auth = False
    if user and user.active and not user.admin_disabled:
        from app.services.installation import mode
        if user.account_source == 'ldap' and mode(db)=='enterprise':
            config = db.get(LdapConfiguration, 1)
            if config and config.enabled and user.ldap_dn:
                from app.services.ldap_cache import authenticate_cached
                valid_password,cached_auth=authenticate_cached(db,config,user,payload.password)
        elif user.account_source == 'local':
            valid_password = verify_password(payload.password, user.password_hash)
    if not user or not user.active or not valid_password:
        if user:
            user.failed_attempts = (user.failed_attempts or 0) + 1
            if user.failed_attempts >= 5:
                user.locked_until = now + timedelta(minutes=15)
                user.failed_attempts = 0
        audit(db, 'auth.login_failed', user if user else None, request=request,
              details={'login': login_name[:120]})
        db.commit()
        raise HTTPException(401, 'Credenziali non valide')
    user.failed_attempts = 0
    user.locked_until = None
    if cached_auth:audit(db,'auth.ldap_cache_used',user,request=request)
    methods = []
    if user.totp_secret_encrypted:
        methods.append('totp')
    if db.scalar(select(Passkey).where(Passkey.user_id == user.id)):
        methods.append('passkey')
    if methods:
        from app.routes.recovery import email_login_eligible
        if email_login_eligible(db,user):methods.append('email')
        methods.sort(key=lambda value: {'passkey':0,'totp':1,'email':2}[value])
        challenge_token = random_token()
        db.add(LoginChallenge(user_id=user.id, token_hash=token_hash(challenge_token),
                              purpose='login', remember_requested=bool(payload.remember_me and session_policy(db)['remember_enabled']),
                              expires_at=now + timedelta(minutes=5)))
        audit(db, 'auth.second_factor_required', user, request=request)
        db.commit()
        return {'mfa_required': True, 'challenge_token': challenge_token, 'methods': methods}
    pending = not fulfilled(effective_policy(db, user), [])
    csrf = create_authenticated_session(db, user, response, mfa_pending=pending,
                                       remember_requested=payload.remember_me, request=request)
    audit(db, 'auth.login', user, request=request, details={'mfa_setup_required': pending})
    db.commit()
    return {'user': {**auth_user_out(db,user), 'mfa_setup_required': pending}, 'csrf_token': csrf}



@router.get('/me')
def me(request: Request, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    session = request.state.session
    preview = getattr(request.state, 'preview', None)
    if preview is not None:
        # Do not run target login policy or mutate the actual administrator session.
        return {'user': {**auth_user_out(db,user, private=False), 'mfa_setup_required': False}, 'preview': preview}
    policy = effective_policy(db, user)
    if not fulfilled(policy, set(session.mfa_methods or []) & enrolled(db,user)):
        if fulfilled(policy, enrolled(db,user)):
            # Existing cookies predate the new requirement: reauthenticate.
            raise HTTPException(401, 'Effettuare di nuovo il login con i fattori richiesti')
        session.mfa_pending = True
        db.commit()
    return {'user': {**auth_user_out(db,user), 'mfa_setup_required': bool(session.mfa_pending)}}


@router.post('/logout')
def logout(request: Request, response: Response, user: User = Depends(current_user),
           db: OrmSession = Depends(get_db)):
    db.execute(delete(LoginChallenge).where(LoginChallenge.purpose == 'impersonation', LoginChallenge.bound_session_id == request.state.session.id))
    db.delete(request.state.session)
    audit(db, 'auth.logout', user, request=request)
    db.commit()
    response.delete_cookie(COOKIE_NAME, path='/api', secure=get_settings().cookie_secure, samesite='strict')
    response.delete_cookie('mp_csrf', path='/', secure=get_settings().cookie_secure, samesite='strict')
    return {'ok': True}


@router.patch('/preferences')
def preferences(payload: PreferencesIn, request: Request, user: User = Depends(current_user),
                db: OrmSession = Depends(get_db)):
    user.locale, user.theme = payload.locale, payload.theme
    audit(db, 'user.preferences', user, request=request, details={'locale': user.locale, 'theme': user.theme})
    db.commit()
    return auth_user_out(db,user)


@router.post('/password')
def password(payload: PasswordIn, request: Request, user: User = Depends(current_user),
             db: OrmSession = Depends(get_db)):
    if user.account_source != 'local':
        raise HTTPException(403, 'La password LDAP si modifica nella directory')
    # Serialize with administrative resets and invalidate stale sessions.
    user = db.scalar(select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True))
    session = db.get(Session, request.state.session.id, populate_existing=True)
    if not user or not user.active or user.admin_disabled or not session or session.user_id!=user.id or utc(session.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Sessione scaduta')
    if user.account_source != 'local':
        raise HTTPException(403, 'La password LDAP si modifica nella directory')
    if session.mfa_pending or not fulfilled(effective_policy(db,user), set(session.mfa_methods or []) & enrolled(db,user)):
        raise HTTPException(403, 'Configurare MFA o passkey prima di accedere alle PEC')
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(400, 'Password corrente errata')
    if user.password_change_required and verify_password(payload.new_password, user.password_hash):
        raise HTTPException(422, 'La nuova password deve essere diversa da quella temporanea')
    from app.services.password_policy import validate_password
    user.password_hash = hash_password(validate_password(db,payload.new_password))
    user.password_change_required = False
    for session in db.scalars(select(Session).where(Session.user_id == user.id)):
        if session.id != request.state.session.id:
            db.delete(session)
    db.execute(delete(LoginChallenge).where(LoginChallenge.user_id == user.id))
    audit(db, 'user.password_changed', user, request=request)
    db.commit()
    return {'ok': True}


class SessionPolicyIn(BaseModel):
    duration_minutes: int = Field(ge=1, le=MAX_MINUTES, strict=True)
    remember_enabled: bool = False
    remember_default: bool = False

    @model_validator(mode='after')
    def validate_default(self):
        if self.remember_default and not self.remember_enabled:
            raise ValueError('Remember default requires remember enabled')
        return self


@router.get('/login-options')
def login_options(response: Response, db: OrmSession = Depends(get_db)):
    config = session_policy(db)
    response.headers['Cache-Control'] = 'no-store'
    return {k: config[k] for k in ('remember_enabled', 'remember_default')}


@router.get('/session-policy')
def get_session_policy(admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    return session_policy(db)


@router.put('/session-policy')
def update_session_policy(data: SessionPolicyIn, request: Request,
                          admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    previous = session_policy(db, lock=True)
    row = db.get(SessionSettings, 1)
    if row is None:
        row = SessionSettings(id=1)
        db.add(row)
    for key, value in data.model_dump().items():
        setattr(row, key, value)
    # Disabling remember invalidates existing remembered sessions; the new TTL
    # is prospective for ordinary sessions to avoid surprise mass logouts.
    revoked = 0
    if not data.remember_enabled:
        revoked = db.execute(delete(Session).where(Session.remembered.is_(True))).rowcount
    audit(db, 'auth.session_policy_changed', admin, request=request,
          details={'previous': previous, 'next': data.model_dump(), 'revoked_remembered': revoked})
    db.commit()
    return session_policy(db)


@router.get('/sessions')
def list_sessions(request: Request, limit: int = Query(50, ge=1, le=100),
                  offset: int = Query(0, ge=0), user: User = Depends(current_user),
                  db: OrmSession = Depends(get_db)):
    conditions = [Session.user_id == user.id, Session.expires_at > datetime.now(timezone.utc)]
    if not session_policy(db)['remember_enabled']:
        conditions.append(Session.remembered.is_(False))
    rows = db.scalars(select(Session).where(*conditions).order_by(Session.created_at.desc(), Session.id.desc()).offset(offset).limit(limit)).all()
    total = db.scalar(select(func.count()).select_from(Session).where(*conditions))
    required_policy, factors = effective_policy(db, user), enrolled(db, user)
    return {'total': total, 'items': [{'id': row.id, 'current': row.id == request.state.session.id,
              'created_at': utc(row.created_at), 'expires_at': utc(row.expires_at),
              'remembered': row.remembered, 'setup_only': bool(row.mfa_pending or not fulfilled(required_policy, set(row.mfa_methods or []) & factors)),
              'login_ip': row.login_ip, 'user_agent': row.user_agent} for row in rows]}


@router.post('/sessions/revoke-others')
def revoke_other_sessions(request: Request, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    count = db.execute(delete(Session).where(Session.user_id == user.id, Session.id != request.state.session.id)).rowcount
    db.execute(delete(LoginChallenge).where(LoginChallenge.user_id == user.id, LoginChallenge.purpose == 'login'))
    audit(db, 'auth.sessions_revoked', user, request=request, details={'count': count})
    db.commit()
    return {'ok': True, 'revoked': count}


@router.delete('/sessions/{session_id}')
def revoke_session(session_id: str, request: Request, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if session_id == request.state.session.id:
        raise HTTPException(409, 'Usa Esci per terminare la sessione corrente')
    result = db.execute(delete(Session).where(Session.id == session_id, Session.user_id == user.id))
    if result.rowcount != 1:
        raise HTTPException(404, 'Sessione non trovata')
    audit(db, 'auth.session_revoked', user, request=request, details={'session_id': session_id})
    db.commit()
    return {'ok': True}


from app.services.password_policy import Policy as PasswordPolicyIn, policy as password_policy

@router.get('/password-policy')
def get_password_policy(db: OrmSession = Depends(get_db)):
    return password_policy(db).model_dump()

@router.put('/password-policy')
def update_password_policy(data: PasswordPolicyIn, request: Request, admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    from app.models import PasswordPolicy
    row=db.scalar(select(PasswordPolicy).where(PasswordPolicy.id==1).with_for_update())
    if row is None:
        row=PasswordPolicy(id=1);db.add(row)
    for k,v in data.model_dump().items():setattr(row,k,v)
    audit(db,'auth.password_policy_changed',admin,request=request,details=data.model_dump())
    db.commit()
    return data.model_dump()

@router.post('/presence')
def presence(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    if getattr(request.state,'preview',None):return {'ok':True}
    session=request.state.session
    now=datetime.now(timezone.utc)
    if not session.last_activity_at or now-utc(session.last_activity_at)>timedelta(seconds=30):
        session.last_activity_at=now;db.commit()
    return {'ok':True}
