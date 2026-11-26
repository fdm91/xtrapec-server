"""Fresh, one-use TOTP or WebAuthn proof bound to actor, session and target."""
import json
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, update, delete
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, only_admin
from app.models import LoginChallenge, Passkey, Session, User
from app.security import decrypt_secret, random_token, token_hash
from app.services.auditing import audit
from app.services.impersonation import allowed_target, utc, valid_actor
from app.services.mfa import match_counter
from app.routes.security_factors import b64, unb64, rp_config
from app.services.strong_auth import enrolled

router = APIRouter(prefix='/auth/impersonation', tags=['Administrative visibility preview'])
PURPOSE = 'impersonation'
TTL = timedelta(minutes=15)
CHALLENGE_TTL = timedelta(minutes=5)


class Begin(BaseModel):
    target_id: str = Field(min_length=1, max_length=36)


class Verify(BaseModel):
    challenge_token: str = Field(min_length=32, max_length=128)
    method: str = Field(pattern='^(totp|passkey)$')
    code: str | None = Field(default=None, pattern='^[0-9]{6}$')
    credential: dict | None = None


def locked_session(db, request, actor, *, starting=True):
    session_id=getattr(getattr(request.state,'session',None),'id',None)
    if not session_id:raise HTTPException(403,'Amministratore con autenticazione forte richiesto')
    session = db.scalar(select(Session).where(Session.id == session_id,
        Session.user_id == actor.id).with_for_update().execution_options(populate_existing=True))
    if not session or utc(session.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Sessione scaduta')
    # Re-read the actor under the session lock; never trust a target role supplied by UI.
    db.refresh(actor)
    if not valid_actor(db, actor, session):
        raise HTTPException(403, 'Amministratore con autenticazione forte richiesto')
    if starting and any((session.preview_context, session.preview_target_id, session.preview_expires_at, session.preview_method)):
        raise HTTPException(409, 'Terminare prima la sessione di impersonificazione')
    return session


def target_or_404(db, actor, target_id):
    target = db.get(User, target_id)
    if not allowed_target(target, actor):
        raise HTTPException(404, 'Utente non impersonabile')
    return target


def issue_proof(db,request,actor,session,target,purpose):
    now = datetime.now(timezone.utc)
    # Purge only expired impersonation challenges of this administrator.
    db.execute(delete(LoginChallenge).where(LoginChallenge.bound_session_id == session.id, LoginChallenge.expires_at <= now))
    # Reopening the dialog or changing target does not reset the attempt budget.
    record = db.scalar(select(LoginChallenge).where(LoginChallenge.bound_session_id == session.id).with_for_update())
    if record and utc(record.expires_at) <= now:
        db.delete(record); db.flush(); record = None
    if record and record.attempts >= 5:
        raise HTTPException(429, 'Troppe verifiche: riprovare tra cinque minuti')
    token = random_token()
    if record is None:
        record = LoginChallenge(user_id=actor.id, purpose=purpose, bound_session_id=session.id,
                                token_hash=token_hash(token), expires_at=now + CHALLENGE_TTL)
        db.add(record)
    record.purpose = purpose
    record.completed_methods = []
    record.token_hash = token_hash(token)
    record.target_user_id = target.id
    record.challenge = None
    methods = []
    options = None
    if actor.totp_secret_encrypted:
        methods.append('totp')
    keys = list(db.scalars(select(Passkey).where(Passkey.user_id == actor.id)))
    if keys:
        try:
            rp_id, origin = rp_config()
        except HTTPException:
            pass
        else:
            from webauthn import generate_authentication_options, options_to_json
            from webauthn.helpers.structs import PublicKeyCredentialDescriptor, UserVerificationRequirement
            nonce = secrets.token_bytes(32)
            record.challenge = b64(nonce)
            opts = generate_authentication_options(rp_id=rp_id, challenge=nonce,
                allow_credentials=[PublicKeyCredentialDescriptor(id=unb64(k.credential_id)) for k in keys],
                user_verification=UserVerificationRequirement.REQUIRED)
            options = json.loads(options_to_json(opts))
            methods.append('passkey')
    if not methods:
        raise HTTPException(403, 'Nessun fattore forte disponibile')
    db.commit()
    return {'challenge_token': token, 'methods': methods, 'options': options}


@router.post('/begin')
def begin(data: Begin, request: Request, actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    session = locked_session(db, request, actor)
    target = target_or_404(db, actor, data.target_id)
    return issue_proof(db,request,actor,session,target,PURPOSE)


def fail(db, record, actor, request):
    record.attempts = (record.attempts or 0) + 1
    audit(db, 'auth.impersonation_failed' if record.purpose==PURPOSE else 'auth.admin_action_failed', actor, request=request, details={'target_user_id': record.target_user_id})
    db.commit()
    raise HTTPException(401, 'Codice o passkey non valida')


def verify_factor(db,record,actor,request,data,now):
    if data.method == 'totp':
        if not actor.totp_secret_encrypted or not data.code or data.credential is not None:
            fail(db, record, actor, request)
        counter = match_counter(decrypt_secret(actor.totp_secret_encrypted), data.code, actor.totp_last_counter)
        if counter is None:
            fail(db, record, actor, request)
        result = db.execute(update(User).where(User.id == actor.id,
            User.totp_secret_encrypted == actor.totp_secret_encrypted,
            (User.totp_last_counter.is_(None) | (User.totp_last_counter < counter))).values(totp_last_counter=counter))
        if result.rowcount != 1:
            fail(db, record, actor, request)
    else:
        if not record.challenge or not data.credential or data.code is not None:
            fail(db, record, actor, request)
        key = db.scalar(select(Passkey).where(Passkey.user_id == actor.id,
            Passkey.credential_id == data.credential.get('id')).with_for_update())
        if not key:
            fail(db, record, actor, request)
        rp_id, origin = rp_config()
        from webauthn import verify_authentication_response
        try:
            proof = verify_authentication_response(credential=data.credential,
                expected_challenge=unb64(record.challenge), expected_rp_id=rp_id, expected_origin=origin,
                credential_public_key=unb64(key.credential_public_key), credential_current_sign_count=key.sign_count,
                require_user_verification=True)
        except Exception:
            fail(db, record, actor, request)
        key.sign_count = proof.new_sign_count
        key.last_used_at = now


@router.post('/verify')
def verify(data: Verify, request: Request, actor: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    session = locked_session(db, request, actor)
    record = db.scalar(select(LoginChallenge).where(LoginChallenge.purpose == PURPOSE,
        LoginChallenge.token_hash == token_hash(data.challenge_token), LoginChallenge.user_id == actor.id,
        LoginChallenge.bound_session_id == session.id).with_for_update())
    now = datetime.now(timezone.utc)
    if not record or utc(record.expires_at) <= now or record.attempts >= 5:
        raise HTTPException(401, 'Verifica scaduta o non valida')
    target = target_or_404(db, actor, record.target_user_id)
    verify_factor(db,record,actor,request,data,now)
    session.preview_target_id = target.id
    session.preview_context = record.id
    session.preview_expires_at = min(now + TTL, utc(session.expires_at))
    session.preview_method = data.method
    audit(db, 'auth.impersonation_started', actor, request=request, details={'target_user_id': target.id,
        'target_username': target.username, 'method': data.method, 'expires_at': session.preview_expires_at.isoformat()})
    db.delete(record)
    db.commit()
    return {'ok': True}


@router.post('/stop')
def stop(request: Request, actor: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    session = locked_session(db, request, actor, starting=False)
    preview = getattr(request.state, 'preview', None)
    if preview is None or (session.preview_context or 'invalid') != preview['context']:
        raise HTTPException(409, 'Contesto di impersonificazione cambiato')
    audit(db, 'auth.impersonation_stopped', actor, request=request, details={'method': session.preview_method})
    session.preview_target_id = session.preview_context = session.preview_expires_at = session.preview_method = None
    db.execute(delete(LoginChallenge).where(LoginChallenge.purpose == PURPOSE, LoginChallenge.bound_session_id == session.id))
    db.commit()
    return {'ok': True}
