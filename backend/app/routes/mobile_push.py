"""Native push registration. Legacy token-only clients remain unavailable."""
from datetime import datetime, timezone
import json
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from app.routes.security_factors import rp_config
from app.services.mobile_identity import association
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user
from app.models import MobilePushDevice, MobilePushJob, Notification, Message, Mailbox, Session, User
from app.security import encrypt_secret, token_hash
from app.services.auditing import audit
from app.services.mobile_push import MAX_DEVICES, QUEUE_TTL, device_allowed, session_allowed, utc
from app.services import mobile_push_relay as relay

router = APIRouter(prefix='/mobile', tags=['Mobile'])
public = APIRouter()


def native_identity(request: Request):
    try:
        mobile = association(*rp_config())
        # Host is only a discovery constraint, never authentication evidence.
        return mobile if mobile and request.url.hostname == mobile['rp_id'] else None
    except (HTTPException, ValueError):
        return None


@router.get('/capabilities')
def capabilities(request: Request):
    # Keep contract 1 push unavailable; contract 2 uses scoped grants.
    # No provider I/O or credential/session data in public discovery.
    mobile = native_identity(request)
    result = {'contract':1,'passkey':bool(mobile),'push':False,'push_contract':relay.CONTRACT}
    if mobile:
        result.update(passkey_package=mobile['package'], passkey_fingerprint=mobile['fingerprint'])
    return result


@public.get('/.well-known/assetlinks.json')
def assetlinks(request: Request):
    mobile = native_identity(request)
    if not mobile:
        raise HTTPException(404, 'Passkey non disponibile')
    return [{'relation':['delegate_permission/common.get_login_creds'],
             'target':{'namespace':'android_app','package_name':mobile['package'],
                       'sha256_cert_fingerprints':[mobile['fingerprint']]}}]


def require_session(db,request,user):
    session = getattr(request.state,'session',None)
    if (not session or session.user_id != user.id
            or getattr(request.state,'preview',None)
            or not session_allowed(db,user,session,datetime.now(timezone.utc))):
        raise HTTPException(403,'Sessione Android non autorizzata')
    return session


@router.get('/push-status')
@relay.configured
def push_status(request:Request,response:Response,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    require_session(db,request,user)
    db.rollback()  # Release the session read transaction before checking readiness.
    response.headers['Cache-Control'] = 'private, no-store'
    ready = relay.ready() and relay.identity() == relay.live_identity(db)
    result = {'contract':relay.CONTRACT,'push':ready}
    if ready and relay.ORIGIN is None: result.update(relay.configuration())
    return result



@router.get('/notification-previews')
@relay.configured
def notification_previews(request: Request, response: Response,
                          user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    """Fetch recent authorized new-mail previews for this authenticated device.

    The generic FCM wakeup remains unchanged. Never accept a device or user
    selector from the caller, and never cache the expanded PEC metadata.
    """
    response.headers['Cache-Control'] = 'private, no-store'
    session = require_session(db, request, user)
    if not relay.enabled():
        return {'items': []}
    now = datetime.now(timezone.utc)
    device = db.scalar(select(MobilePushDevice).where(
        MobilePushDevice.user_id == user.id, MobilePushDevice.session_id == session.id))
    if not device or device.gateway_id != relay.identity() or utc(device.expires_at) <= now:
        return {'items': []}
    jobs = db.scalars(select(MobilePushJob).join(Notification,
        Notification.id == MobilePushJob.notification_id).where(
        MobilePushJob.device_id == device.id,
        MobilePushJob.status.in_(('attempting', 'accepted')),
        MobilePushJob.created_at >= now - QUEUE_TTL,
        Notification.user_id == user.id, Notification.in_app_visible.is_(True),
        Notification.read_at.is_(None), Notification.kind == 'new_mail'
    ).order_by(MobilePushJob.created_at.desc(), MobilePushJob.id.desc()).limit(10)).all()
    from app.services.notifications import new_mail_copy
    from app.routes.notifications import visible
    items = []
    for job in jobs:
        note = db.get(Notification, job.notification_id)
        if not note or note.user_id != user.id or note.read_at or not visible(db, user, note):
            continue
        box = db.get(Mailbox, note.mailbox_id) if note.mailbox_id else None
        msg = db.get(Message, note.message_id) if note.message_id else None
        if not box or not msg or msg.mailbox_id != box.id:
            continue
        if not device_allowed(db, device, user, box, note.kind, msg, now):
            continue
        title, body = new_mail_copy(msg, user.locale)
        items.append({'id': note.id, 'title': title, 'body': body})
    return {'items': items}


def unique_registration_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


async def grant_input(request:Request):
    # No FastAPI/Pydantic echo of bearer credentials in validation errors.
    raw = bytearray()
    try:
        async for part in request.stream():
            if len(raw)+len(part)>2048:
                raise HTTPException(413,'Registrazione Android troppo grande')
            raw.extend(part)
        body=json.loads(raw, object_pairs_hook=unique_registration_fields)
        if (not isinstance(body,dict) or set(body)!={'contract','grant','binding'}
                or type(body['contract']) is not int or body['contract']!=relay.CONTRACT
                or not relay.valid_grant(body['grant'],body['binding'])):
            raise ValueError()
        return body['grant'],body['binding']
    except (ValueError,TypeError,UnicodeError,RecursionError):
        raise HTTPException(422,'Registrazione Android non valida') from None
    finally:
        raw[:] = b'\0'*len(raw)


@router.put('/devices/current')
@relay.configured
def register(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db),
             credentials=Depends(grant_input)):
    session=require_session(db,request,user)
    if not relay.enabled():
        raise HTTPException(503,'Servizio push Android non disponibile')
    uid,sid=user.id,session.id
    gateway_id=relay.identity()
    grant,binding=credentials
    db.rollback()  # No local transaction or row locks during gateway I/O.
    # Verify the gateway grant before any row locks. Never accept arbitrary FCM tokens.
    try:
        expiry=relay.verify_grant(grant,binding)
    except relay.InvalidGrant:
        raise HTTPException(422,'Registrazione Android non valida') from None
    except relay.RelayUnavailable:
        raise HTTPException(503,'Servizio push Android non disponibile') from None
    # Serialize per-user limit and refresh auth state after verification.
    locked_user=db.scalar(select(User).where(User.id==uid).with_for_update().execution_options(populate_existing=True))
    session=db.scalar(select(Session).where(Session.id==sid).with_for_update().execution_options(populate_existing=True))
    now=datetime.now(timezone.utc)
    if not session_allowed(db,locked_user,session,now):
        raise HTTPException(403,'Sessione Android non autorizzata')
    expiry=min(expiry,utc(session.expires_at))
    if expiry<=now:
        raise HTTPException(422,'Registrazione Android non valida')
    if gateway_id is None or gateway_id != relay.live_identity(db):
        raise HTTPException(503,'Configurazione gateway modificata')
    digest=token_hash(grant)
    db.execute(delete(MobilePushDevice).where(MobilePushDevice.user_id==uid, (MobilePushDevice.gateway_id.is_(None) | (MobilePushDevice.gateway_id != gateway_id))).execution_options(synchronize_session=False))
    db.execute(delete(MobilePushDevice).where(MobilePushDevice.user_id==uid,MobilePushDevice.expires_at<=now).execution_options(synchronize_session=False))
    other=db.scalar(select(MobilePushDevice).where(MobilePushDevice.grant_hash==digest))
    if other and (other.user_id!=uid or other.session_id!=sid or other.binding!=binding):
        raise HTTPException(409,'Registrazione Android già associata')
    old=db.scalar(select(MobilePushDevice).where(MobilePushDevice.session_id==sid))
    if old and other and old.id==other.id:
        old.expires_at=expiry
    else:
        if old:
            db.delete(old); db.flush()
        count=db.scalar(select(func.count()).select_from(MobilePushDevice).where(MobilePushDevice.user_id==uid)) or 0
        if count>=MAX_DEVICES:
            raise HTTPException(409,'Limite dispositivi Android raggiunto')
        db.add(MobilePushDevice(user_id=uid,session_id=sid,grant_hash=digest,
            grant_encrypted=encrypt_secret(grant),binding=binding,expires_at=expiry,gateway_id=gateway_id))
    try:
        audit(db,'mobile.push_registered',locked_user,request=request)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,'Registrazione Android già associata') from None
    return {'binding':binding,'expires_at':expiry.isoformat()}


@router.delete('/devices/current')
def unregister(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    session=require_session(db,request,user)
    db.execute(delete(MobilePushDevice).where(MobilePushDevice.user_id==user.id,MobilePushDevice.session_id==session.id))
    audit(db,'mobile.push_unregistered',user,request=request)
    db.commit()
    return {'ok':True}
