"""TOTP + WebAuthn strong factors. No authenticated session before factor verification.

Passkeys are bound to an explicitly configured HTTPS origin and relying-party ID.
All ceremonies have short-lived, one-use server-side challenges.
"""
import base64
import json
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session as OrmSession
from app.config import get_settings
from app.database import get_db
from app.dependencies import current_user
from app.models import LoginChallenge, Passkey, Session, User, LdapConfiguration
from app.routes.auth import create_authenticated_session, utc
from app.security import decrypt_secret, encrypt_secret, token_hash, random_token, verify_password
from app.services.auditing import audit
from app.services.mfa import generate_totp_secret, match_counter, provisioning_uri
from app.services.mobile_identity import expected_origins
from app.services.strong_auth import effective_policy, fulfilled, enrolled, remaining
from app.services.session_security import enqueue_login_notice
from app.serializers import auth_user_out

router = APIRouter(prefix='/auth', tags=['Strong authentication'])


def verify_account_password(db, user, password):
    if user.account_source == 'ldap':
        config = db.get(LdapConfiguration, 1)
        if not config or not config.enabled or not user.ldap_dn:
            return False
        from app.services.ldap_directory import authenticate
        return authenticate(config,user.ldap_dn,password)
    return verify_password(password,user.password_hash)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()


def unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + '=' * (-len(value) % 4))


def challenge(db, token: str, purpose: str) -> LoginChallenge:
    record = db.scalar(select(LoginChallenge).where(
        LoginChallenge.token_hash == token_hash(token), LoginChallenge.purpose == purpose).with_for_update().execution_options(populate_existing=True))
    if not record or utc(record.expires_at) <= datetime.now(timezone.utc) or record.attempts >= 5:
        raise HTTPException(401, 'Verifica scaduta o non valida')
    return record


def locked_login(db, token):
    row=db.scalar(select(LoginChallenge).where(LoginChallenge.token_hash==token_hash(token),LoginChallenge.purpose=='login'))
    if not row:raise HTTPException(401,'Verifica scaduta o non valida')
    user=db.scalar(select(User).where(User.id==row.user_id).with_for_update().execution_options(populate_existing=True))
    return challenge(db,token,'login'),user


def lock_factor_account(db, request, user, *, removal=False):
    """Serialize factor mutations with login/recovery and refresh authorization."""
    user = db.scalar(select(User).where(User.id == user.id).with_for_update().execution_options(populate_existing=True))
    if not user or not user.active or user.admin_disabled or user.retired_at:
        raise HTTPException(401, 'Utente non disponibile')
    session = db.scalar(select(Session).where(Session.id == request.state.session.id).with_for_update().execution_options(populate_existing=True))
    if (not session or session.user_id != user.id or session.preview_target_id
            or utc(session.expires_at) <= datetime.now(timezone.utc)):
        raise HTTPException(401, 'Sessione scaduta')
    if session.remembered:
        from app.services.session_security import policy
        if not policy(db)['remember_enabled']:
            raise HTTPException(401, 'Sessione scaduta')
    request.state.session = session
    factors = enrolled(db, user)
    verified = set(session.mfa_methods or []) & factors
    policy_name = effective_policy(db, user)
    # First enrollment or completion of a genuinely missing factor is allowed.
    # An older password-only session cannot enroll once a factor exists.
    if factors and (not verified or remaining(policy_name, verified, factors)):
        raise HTTPException(401, 'Accedere di nuovo con un fattore forte prima di modificare MFA o passkey')
    pending = session.mfa_pending or not fulfilled(policy_name, verified)
    if removal and pending:
        raise HTTPException(403, 'Configurare MFA o passkey prima di accedere alle PEC')
    if user.account_source == 'local' and user.password_change_required and not pending:
        raise HTTPException(403, 'Cambio password obbligatorio prima di accedere alle PEC')
    return user, session, verified


def clear_enrollment_challenges(db, user, purposes=('totp_setup', 'passkey_register')):
    db.execute(delete(LoginChallenge).where(
        LoginChallenge.user_id == user.id, LoginChallenge.purpose.in_(purposes)))


def invalid(db, record, message='Codice o passkey non valida'):
    record.attempts = (record.attempts or 0) + 1
    if record.attempts >= 5:
        db.delete(record)
    db.commit()
    raise HTTPException(401, message)


def rp_config():
    settings = get_settings()
    rp_id = settings.webauthn_rp_id.strip().lower()
    origin = settings.webauthn_origin.strip().rstrip('/')
    parsed = urlsplit(origin)
    if not rp_id or not origin or parsed.hostname is None or parsed.scheme not in ('http', 'https'):
        raise HTTPException(409, 'Configurare origin e RP ID per le passkey')
    if parsed.scheme != 'https' and parsed.hostname not in ('localhost', '127.0.0.1'):
        raise HTTPException(409, 'Le passkey richiedono HTTPS')
    if not (parsed.hostname == rp_id or parsed.hostname.endswith('.' + rp_id)):
        raise HTTPException(409, 'Origin e RP ID non corrispondono')
    return rp_id, origin


def has_factor(db, user):
    return bool(user.totp_secret_encrypted or db.scalar(select(Passkey.id).where(Passkey.user_id == user.id)))


def finish_login(db, user, token_record, response, request, method):
    policy = effective_policy(db, user)
    methods = set(token_record.completed_methods or []) | {method}
    # A second challenge is required only when the missing factor is enrolled;
    # otherwise the session remains setup-only until the user enrolls it.
    next_methods = remaining(policy, methods, enrolled(db,user))
    remember_requested = bool(token_record.remember_requested)
    db.delete(token_record)
    if not fulfilled(policy, methods) and next_methods:
        next_token = random_token()
        db.add(LoginChallenge(user_id=user.id, token_hash=token_hash(next_token),
            purpose='login', completed_methods=sorted(methods), remember_requested=remember_requested,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)))
        audit(db, 'auth.additional_factor_required', user, request=request)
        db.commit()
        return {'mfa_required': True, 'challenge_token': next_token, 'methods': next_methods}
    pending = not fulfilled(policy, methods)
    if not pending:user.recovery_password_reset=False
    create_authenticated_session(db, user, response, mfa_pending=pending,
        mfa_verified=True, mfa_methods=sorted(methods), remember_requested=remember_requested, request=request)
    audit(db, 'auth.login', user, request=request, details={'factors': sorted(methods),
        'setup_required': pending})
    db.commit()
    return {'user': {**auth_user_out(db,user),'mfa_setup_required':pending}, 'ok': True}


class BeginTotp(BaseModel):
    current_password: str = Field(min_length=1)


class VerifyTotp(BaseModel):
    challenge_token: str = Field(min_length=32)
    code: str = Field(min_length=6, max_length=6)


class RemoveTotp(BaseModel):
    current_password: str
    code: str


@router.get('/mfa/status')
def mfa_status(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    keys = list(db.scalars(select(Passkey).where(Passkey.user_id == user.id)))
    try:
        rp_id, origin = rp_config()
        available = True
    except HTTPException:
        rp_id, origin, available = '', '', False
    return {'totp_enabled': bool(user.totp_secret_encrypted),
            'mfa_required': effective_policy(db,user) != 'optional',
            'effective_policy':effective_policy(db,user),
            'passkey_enabled': bool(keys), 'passkeys': [
                {'id': x.id, 'label': x.label, 'created_at': x.created_at} for x in keys],
            'passkey_available': available, 'passkey_origin': origin, 'passkey_rp_id': rp_id}


@router.post('/mfa/setup')
def begin_totp(data: BeginTotp, request: Request, user: User = Depends(current_user),
               db: OrmSession = Depends(get_db)):
    user, _, _ = lock_factor_account(db, request, user)
    if user.totp_secret_encrypted:
        raise HTTPException(409, 'MFA gia configurata')
    if not verify_account_password(db, user, data.current_password):
        raise HTTPException(403, 'Password corrente errata')
    token, secret = random_token(), generate_totp_secret()
    record = LoginChallenge(user_id=user.id, token_hash=token_hash(token),
                            purpose='totp_setup', secret_encrypted=encrypt_secret(secret),
                            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5))
    db.add(record)
    db.commit()
    return {'challenge_token': token, 'secret': secret, 'otpauth_uri': provisioning_uri(secret, user.email)}


@router.post('/mfa/confirm')
def confirm_totp(data: VerifyTotp, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    user, session, verified = lock_factor_account(db, request, user)
    record = challenge(db, data.challenge_token, 'totp_setup')
    if record.user_id != user.id or not record.secret_encrypted:
        raise HTTPException(403, 'Accesso negato')
    if user.totp_secret_encrypted:
        raise HTTPException(409, 'MFA gia configurata')
    secret = decrypt_secret(record.secret_encrypted)
    counter = match_counter(secret, data.code)
    if counter is None:
        invalid(db, record)
    user.totp_secret_encrypted = encrypt_secret(secret)
    user.totp_last_counter = counter
    was_pending = session.mfa_pending
    current = verified | {'totp'}
    request.state.session.mfa_methods = sorted(current)
    request.state.session.mfa_pending = not fulfilled(effective_policy(db,user), current)
    request.state.session.mfa_verified = True
    if not session.mfa_pending:user.mfa_reenroll_required=False
    if was_pending and not session.mfa_pending:
        enqueue_login_notice(db, user, session)
    clear_enrollment_challenges(db, user, ('totp_setup',))
    audit(db, 'auth.totp_enabled', user, request=request)
    db.commit()
    return {'ok': True, 'user': {**auth_user_out(db,user), 'mfa_setup_required': request.state.session.mfa_pending}}


@router.post('/mfa/login')
def login_totp(data: VerifyTotp, request: Request, response: Response,
               db: OrmSession = Depends(get_db)):
    record,user = locked_login(db,data.challenge_token)
    if not user or not user.active or user.admin_disabled or not user.totp_secret_encrypted:
        raise HTTPException(401, 'Fattore non disponibile')
    counter = match_counter(decrypt_secret(user.totp_secret_encrypted), data.code, user.totp_last_counter)
    if counter is None:
        invalid(db, record)
    # Atomic compare-and-swap against OTP replay (across parallel requests).
    result = db.execute(update(User).where(User.id == user.id,
        (User.totp_last_counter.is_(None) | (User.totp_last_counter < counter))).values(totp_last_counter=counter))
    if result.rowcount != 1:
        invalid(db, record)
    return finish_login(db, user, record, response, request, 'totp')


@router.post('/mfa/disable')
def disable_totp(data: RemoveTotp, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    user, _, _ = lock_factor_account(db, request, user, removal=True)
    policy = effective_policy(db,user)
    if not fulfilled(policy, enrolled(db,user) - {'totp'}):
        raise HTTPException(409, 'Gli amministratori devono conservare almeno un fattore forte')
    if not user.totp_secret_encrypted or not verify_account_password(db, user, data.current_password):
        raise HTTPException(403, 'Verifica non valida')
    counter = match_counter(decrypt_secret(user.totp_secret_encrypted), data.code, user.totp_last_counter)
    if counter is None:
        raise HTTPException(403, 'Codice non valido')
    from app.services.ldap_cache import clear_cache
    clear_cache(user)
    user.totp_secret_encrypted = None
    user.totp_last_counter = None
    clear_enrollment_challenges(db, user)
    audit(db, 'auth.totp_disabled', user, request=request)
    db.commit()
    return {'ok': True}


class ChallengeToken(BaseModel):
    challenge_token: str


class RegistrationBegin(BaseModel):
    label: str = Field(default='Passkey', min_length=1, max_length=100)


class RegistrationFinish(BaseModel):
    challenge_token: str
    credential: dict
    label: str = Field(default='Passkey', min_length=1, max_length=100)


class AuthenticationFinish(BaseModel):
    challenge_token: str
    credential: dict


class RemovePasskey(BaseModel):
    current_password: str


@router.post('/passkeys/register/options')
def registration_options(request: Request, user: User = Depends(current_user),
                         db: OrmSession = Depends(get_db)):
    user, _, _ = lock_factor_account(db, request, user)
    rp_id, origin = rp_config()
    from webauthn import generate_registration_options, options_to_json
    from webauthn.helpers.structs import PublicKeyCredentialDescriptor, AuthenticatorSelectionCriteria, UserVerificationRequirement
    keys = list(db.scalars(select(Passkey).where(Passkey.user_id == user.id)))
    nonce, token = secrets.token_bytes(32), random_token()
    options = generate_registration_options(
        rp_id=rp_id, rp_name='XtraPEC', user_id=user.id.encode(), user_name=user.username,
        user_display_name=f'{user.first_name} {user.last_name}'.strip() or user.username,
        challenge=nonce,
        exclude_credentials=[PublicKeyCredentialDescriptor(id=unb64(x.credential_id)) for x in keys],
        authenticator_selection=AuthenticatorSelectionCriteria(user_verification=UserVerificationRequirement.REQUIRED))
    db.add(LoginChallenge(user_id=user.id, token_hash=token_hash(token),
                          purpose='passkey_register', challenge=b64(nonce),
                          expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)))
    db.commit()
    return {'challenge_token': token, 'options': json.loads(options_to_json(options))}


@router.post('/passkeys/register/verify')
def registration_verify(data: RegistrationFinish, request: Request,
                        user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    user, session, verified = lock_factor_account(db, request, user)
    record = challenge(db, data.challenge_token, 'passkey_register')
    if record.user_id != user.id or not record.challenge:
        raise HTTPException(403, 'Accesso negato')
    rp_id, origin = rp_config()
    from webauthn import verify_registration_response
    try:
        proof = verify_registration_response(
            credential=data.credential, expected_challenge=unb64(record.challenge),
            expected_rp_id=rp_id, expected_origin=expected_origins(rp_id, origin), require_user_verification=True)
    except Exception:
        invalid(db, record)
    credential_id = b64(proof.credential_id)
    if db.scalar(select(Passkey).where(Passkey.credential_id == credential_id)):
        raise HTTPException(409, 'Passkey gia registrata')
    db.add(Passkey(user_id=user.id, label=data.label, credential_id=credential_id,
                   credential_public_key=b64(proof.credential_public_key), sign_count=proof.sign_count))
    was_pending = session.mfa_pending
    current = verified | {'passkey'}
    request.state.session.mfa_methods = sorted(current)
    request.state.session.mfa_pending = not fulfilled(effective_policy(db,user), current)
    request.state.session.mfa_verified = True
    if not session.mfa_pending:user.mfa_reenroll_required=False
    if was_pending and not session.mfa_pending:
        enqueue_login_notice(db, user, session)
    db.delete(record)
    audit(db, 'auth.passkey_registered', user, request=request)
    db.commit()
    return {'ok': True, 'user': {**auth_user_out(db,user),'mfa_setup_required':request.state.session.mfa_pending}}


@router.post('/passkeys/login/options')
def authentication_options(data: ChallengeToken, db: OrmSession = Depends(get_db)):
    record = challenge(db, data.challenge_token, 'login')
    keys = list(db.scalars(select(Passkey).where(Passkey.user_id == record.user_id)))
    if not keys:
        raise HTTPException(409, 'Passkey non disponibile')
    rp_id, origin = rp_config()
    from webauthn import generate_authentication_options, options_to_json
    from webauthn.helpers.structs import PublicKeyCredentialDescriptor, UserVerificationRequirement
    nonce = secrets.token_bytes(32)
    record.challenge = b64(nonce)
    db.commit()
    options = generate_authentication_options(rp_id=rp_id, challenge=nonce,
        allow_credentials=[PublicKeyCredentialDescriptor(id=unb64(x.credential_id)) for x in keys],
        user_verification=UserVerificationRequirement.REQUIRED)
    return {'options': json.loads(options_to_json(options))}


@router.post('/passkeys/login/verify')
def authentication_verify(data: AuthenticationFinish, request: Request, response: Response,
                          db: OrmSession = Depends(get_db)):
    record,user = locked_login(db,data.challenge_token)
    if not user or not user.active or user.admin_disabled or not record.challenge:
        raise HTTPException(401, 'Passkey non disponibile')
    raw_id = data.credential.get('id')
    key = db.scalar(select(Passkey).where(Passkey.user_id == user.id, Passkey.credential_id == raw_id))
    if not key:
        invalid(db, record)
    rp_id, origin = rp_config()
    from webauthn import verify_authentication_response
    try:
        proof = verify_authentication_response(credential=data.credential,
            expected_challenge=unb64(record.challenge), expected_rp_id=rp_id,
            expected_origin=expected_origins(rp_id, origin), credential_public_key=unb64(key.credential_public_key),
            credential_current_sign_count=key.sign_count, require_user_verification=True)
    except Exception:
        invalid(db, record)
    key.sign_count = proof.new_sign_count
    key.last_used_at = datetime.now(timezone.utc)
    return finish_login(db, user, record, response, request, 'passkey')


@router.delete('/passkeys/{key_id}')
def remove_passkey(key_id: str, data: RemovePasskey, request: Request,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    user, _, _ = lock_factor_account(db, request, user, removal=True)
    key = db.get(Passkey, key_id, populate_existing=True)
    if not key or key.user_id != user.id:
        raise HTTPException(404, 'Passkey non trovata')
    if not verify_account_password(db, user, data.current_password):
        raise HTTPException(403, 'Password corrente errata')
    others = db.scalars(select(Passkey.id).where(Passkey.user_id == user.id, Passkey.id != key_id)).first()
    if not fulfilled(effective_policy(db,user), (enrolled(db,user) - {'passkey'}) if not others else enrolled(db,user)):
        raise HTTPException(409, 'E richiesto almeno un fattore forte')
    from app.services.ldap_cache import clear_cache
    clear_cache(user)
    db.delete(key)
    clear_enrollment_challenges(db, user)
    audit(db, 'auth.passkey_removed', user, request=request, details={'passkey_id': key.id})
    db.commit()
    return {'ok': True}
