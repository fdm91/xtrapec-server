from fastapi import APIRouter,Depends,HTTPException,Request
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import select,func,delete
from sqlalchemy.orm import Session as OrmSession
import json
from app.database import get_db
from app.dependencies import current_user,only_admin
from app.models import User,Session,IntegrationSettings,BrowserPushSubscription,BrowserPushJob
from app.security import encrypt_secret,decrypt_secret,token_hash
from datetime import datetime, timezone
from app.services.session_security import workspace_session_allowed
from app.services.auditing import audit
from app.services.browser_push import validate_subscription,generate_keys,validate_endpoint

router=APIRouter(prefix='/browser-push',tags=['Browser push'])

class SettingsIn(BaseModel):
    enabled:bool
    contact:EmailStr

class KeysIn(BaseModel):
    p256dh:str=Field(max_length=120)
    auth:str=Field(max_length=50)

class SubscriptionIn(BaseModel):
    endpoint:str=Field(max_length=4096)
    keys:KeysIn

class EndpointIn(BaseModel):
    endpoint:str=Field(max_length=4096)

@router.get('/settings')
def settings(admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    c=db.get(IntegrationSettings,1)
    return {'enabled':bool(c and c.push_enabled),'contact':c.push_contact if c else ''}

@router.put('/settings')
def save_settings(data:SettingsIn,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    c=db.get(IntegrationSettings,1,with_for_update=True,populate_existing=True)
    if not c:c=IntegrationSettings(id=1);db.add(c)
    if data.enabled and not c.vapid_private_encrypted:c.vapid_private_encrypted,c.vapid_public=generate_keys()
    c.push_contact=str(data.contact);c.push_enabled=data.enabled
    if not data.enabled:db.execute(delete(BrowserPushSubscription))
    audit(db,'push.settings_changed',admin,request=request,details={'enabled':data.enabled});db.commit()
    return {'enabled':c.push_enabled,'contact':c.push_contact}

@router.get('/status')
def status(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    c=db.get(IntegrationSettings,1)
    count=db.scalar(select(func.count()).select_from(BrowserPushSubscription).where(BrowserPushSubscription.session_id==request.state.session.id)) or 0
    from app.services.installation import push_allowed
    enabled=bool(c and c.push_enabled and push_allowed(db,user))
    return {'enabled':enabled,'public_key':c.vapid_public if enabled else None,'registered':bool(count),'prompt_dismissed':bool(user.push_prompt_dismissed)}

@router.post('/dismiss-prompt')
def dismiss_prompt(request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    user.push_prompt_dismissed=True
    audit(db,'push.prompt_dismissed',user,request=request);db.commit()
    return {'ok':True}

@router.post('/subscribe')
def subscribe(data:SubscriptionIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    subscription=validate_subscription(data.endpoint,data.keys.p256dh,data.keys.auth)
    uid,sid=user.id,request.state.session.id
    # Serialize registration with central disable and competing registrations.
    c=db.get(IntegrationSettings,1,with_for_update=True,populate_existing=True)
    user=db.get(User,uid,with_for_update=True,populate_existing=True)
    session=db.get(Session,sid,with_for_update=True,populate_existing=True)
    if not workspace_session_allowed(db,user,session,datetime.now(timezone.utc),'/api/v1/browser-push/subscribe'):
        raise HTTPException(403,'Sessione Web Push non autorizzata')
    from app.services.installation import push_allowed
    if not c or not c.push_enabled or not c.vapid_public or not push_allowed(db,user):raise HTTPException(409,'Web Push disabilitato')
    digest=token_hash(data.endpoint);row=db.scalar(select(BrowserPushSubscription).where(BrowserPushSubscription.endpoint_hash==digest))
    if row and row.user_id!=user.id:
        # Never transfer a different user's subscription: require client unsubscribe/recreate.
        raise HTTPException(409,'Registrazione Web Push già associata a un altro utente')
    if not row:
        count=db.scalar(select(func.count()).select_from(BrowserPushSubscription).where(BrowserPushSubscription.user_id==user.id)) or 0
        if count>=5:raise HTTPException(409,'Limite di cinque dispositivi Web Push')
        row=BrowserPushSubscription(user_id=user.id,endpoint_hash=digest,session_id=request.state.session.id,subscription_encrypted=encrypt_secret(json.dumps(subscription)));db.add(row)
    else:
        try: unchanged=row.session_id==sid and json.loads(decrypt_secret(row.subscription_encrypted))==subscription
        except Exception: unchanged=False
        if not unchanged:
            # Queued work belongs to the old binding, not to the replacement.
            db.execute(delete(BrowserPushJob).where(BrowserPushJob.subscription_id==row.id,BrowserPushJob.status.in_(('pending','attempting'))))
            row.session_id=sid;row.subscription_encrypted=encrypt_secret(json.dumps(subscription))
    audit(db,'push.subscribed',user,request=request);db.commit();return {'ok':True}

@router.post('/unsubscribe')
def unsubscribe(data:EndpointIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    validate_endpoint(data.endpoint)
    db.execute(delete(BrowserPushSubscription).where(BrowserPushSubscription.user_id==user.id,BrowserPushSubscription.endpoint_hash==token_hash(data.endpoint)))
    audit(db,'push.unsubscribed',user,request=request);db.commit();return {'ok':True}
