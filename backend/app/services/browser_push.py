"""Opt-in Web Push with bounded provider allowlist, generic payload and session reauthorization."""
import base64
import json
from datetime import datetime,timedelta,timezone
from urllib.parse import urlsplit
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from fastapi import HTTPException
from sqlalchemy import select,update,delete
from app.models import BrowserPushSubscription,BrowserPushJob,IntegrationSettings,Session,User,Notification,Mailbox,Message
from app.security import encrypt_secret,decrypt_secret
from app.dependencies import mailbox_permissions

# Exact hosts (no attacker-controlled subdomain, arbitrary URLs, ports or redirects).
PROVIDERS={'fcm.googleapis.com':('/fcm/send/','/wp/'), 'updates.push.services.mozilla.com':('/wpush/','/push/'), 'web.push.apple.com':('/',)}


def validate_endpoint(endpoint):
    try:
        url=urlsplit(endpoint)
        if (len(endpoint)>4096 or any(ord(c)<=32 or ord(c)>=127 for c in endpoint) or url.scheme!='https' or url.netloc!=url.hostname or url.hostname not in PROVIDERS or url.query or url.fragment or '\\' in url.path or any(part in ('.','..') for part in url.path.split('/')) or '%2e' in url.path.lower() or '%5c' in url.path.lower() or not any(url.path.startswith(p) and len(url.path)>len(p) for p in PROVIDERS[url.hostname])):
            raise ValueError()
    except (ValueError,TypeError):
        raise HTTPException(422,'Endpoint Web Push non supportato') from None
    return endpoint


def decode_key(value,size):
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+',value): raise ValueError('invalid base64url')
    raw=base64.b64decode(value+'='*((-len(value))%4),altchars=b'-_',validate=True)
    if len(raw)!=size: raise ValueError('invalid key length')
    return raw


def validate_subscription(endpoint,p256dh,auth):
    validate_endpoint(endpoint)
    try:
        point=decode_key(p256dh,65);decode_key(auth,16)
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(),point)
    except ValueError: raise HTTPException(422,'Chiavi Web Push non valide') from None
    return {'endpoint':endpoint,'keys':{'p256dh':p256dh,'auth':auth}}


def generate_keys():
    private=ec.generate_private_key(ec.SECP256R1())
    der=private.private_bytes(serialization.Encoding.DER,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())
    public=private.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)
    enc=lambda raw:base64.urlsafe_b64encode(raw).decode().rstrip('=')
    return encrypt_secret(enc(der)),enc(public)


def aware(v):
    return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


def authorized(db,sub,user,box,message,kind='new_mail'):
    if not user or not user.active or user.admin_disabled or not box or not box.active or (kind in ('new_mail','assigned') and (not message or message.mailbox_id!=box.id)): return False
    from app.services.notifications import in_app_allowed
    if not in_app_allowed(db,user,box.id,kind):return False
    session=db.get(Session,sub.session_id)
    if not session or session.user_id!=user.id or session.mfa_pending or aware(session.expires_at)<=datetime.now(timezone.utc): return False
    from app.services.strong_auth import effective_policy,fulfilled,enrolled
    if not fulfilled(effective_policy(db,user),set(session.mfa_methods or [])&enrolled(db,user)): return False
    read,_,manage=mailbox_permissions(db,user,box)
    if not read: return False
    if kind in ('sync_error','quota'):return True
    from app.routes.messages import may_view_message
    if not may_view_message(db,user,message):return False
    if box.mode=='controlled' and not manage:
        from app.services.assignments import is_assigned
        return is_assigned(db,message,user)
    return True


def authorized_platform(db,sub,user):
    if not user or not user.active or user.admin_disabled or user.retired_at or user.role!='admin':return False
    session=db.get(Session,sub.session_id)
    if not session or session.user_id!=user.id or session.mfa_pending or aware(session.expires_at)<=datetime.now(timezone.utc):return False
    from app.services.strong_auth import effective_policy,fulfilled,enrolled
    return fulfilled(effective_policy(db,user),set(session.mfa_methods or [])&enrolled(db,user))


def eligible_subscriptions(db,user,box,kind,message):
    config=db.get(IntegrationSettings,1)
    if kind not in ('new_mail','assigned','sync_error','quota') or not config or not config.push_enabled or not config.vapid_private_encrypted: return []
    return [s for s in db.scalars(select(BrowserPushSubscription).where(BrowserPushSubscription.user_id==user.id).limit(5)) if authorized(db,s,user,box,message,kind)]


def enqueue_push(db,notification,subs):
    for sub in subs:
        db.add(BrowserPushJob(subscription_id=sub.id,notification_id=notification.id))


def send_push(config,subscription,locale):
    import requests
    from pywebpush import webpush
    class SafeSession(requests.Session):
        def request(self,method,url,**kwargs):
            validate_endpoint(url)
            kwargs['allow_redirects']=False
            return super().request(method,url,**kwargs)
    validate_endpoint(subscription['endpoint'])
    with SafeSession() as session:
        session.trust_env=False
        response=webpush(subscription_info=subscription,data=json.dumps({'locale':'en' if locale=='en' else 'it'}),vapid_private_key=decrypt_secret(config.vapid_private_encrypted),vapid_claims={'sub':'mailto:'+config.push_contact},ttl=60,timeout=8,requests_session=session)
        if response.status_code not in (200,201,202): raise RuntimeError('Push not accepted')


def process_push(db,limit=3):
    now=datetime.now(timezone.utc)
    db.execute(delete(BrowserPushJob).where(BrowserPushJob.created_at<now-timedelta(days=1)))
    db.execute(update(BrowserPushJob).where(BrowserPushJob.status=='pending',BrowserPushJob.created_at<now-timedelta(minutes=5)).values(status='expired'))
    db.commit()
    config=db.get(IntegrationSettings,1)
    if not config or not config.push_enabled or not config.vapid_private_encrypted:return 0
    sent=0
    for job in db.scalars(select(BrowserPushJob).where(BrowserPushJob.status=='pending').order_by(BrowserPushJob.created_at).limit(limit)).all():
        sub=db.get(BrowserPushSubscription,job.subscription_id);n=db.get(Notification,job.notification_id)
        user=db.get(User,sub.user_id) if sub else None
        box=db.get(Mailbox,n.mailbox_id) if n else None
        msg=db.get(Message,n.message_id) if n and n.message_id else None
        if not sub or not n or n.user_id!=sub.user_id or n.read_at or not (authorized_platform(db,sub,user) if n.kind in ('audit_integrity_alert','initial_sync_report') and n.mailbox_id is None and n.message_id is None else n.kind in ('new_mail','assigned','sync_error','quota') and authorized(db,sub,user,box,msg,n.kind)):
            job.status='suppressed';db.commit();continue
        # Mark before network I/O; failed/ambiguous requests are never retried.
        job.status='attempting';db.commit()
        try:
            send_push(config,json.loads(decrypt_secret(sub.subscription_encrypted)),user.locale)
            job.status='sent';sent+=1
        except Exception as exc:
            job.status='unknown'
            response=getattr(exc,'response',None)
            if getattr(response,'status_code',None) in (404,410):
                db.delete(sub);db.commit();continue
        db.commit()
    return sent
