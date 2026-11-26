"""Authenticated first-run selection and private personal mailbox preferences."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel,Field
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import current_user,only_admin,need_mailbox
from app.models import User,Mailbox,MailboxGrant,UserEmailPreference,MailboxEmailPreference
from app.services.installation import mode,locked_mode,bind_private
from app.services.auditing import audit
router=APIRouter(prefix='/installation',tags=['Installation'])
class ModeIn(BaseModel):
    mode:Literal['enterprise','private']
    confirmed:bool
class BindIn(BaseModel):
    mailbox_id:str=Field(min_length=1,max_length=36)
class PrefIn(BaseModel):
    push_enabled:bool
class BoxPrefIn(BaseModel):
    dashboard_visible:bool|None=None
    push_enabled:bool|None=None

@router.get('')
def status(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return {'mode':mode(db)}

@router.post('')
def choose(data:ModeIn,request:Request,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    row=locked_mode(db)
    if row.mode!='pending':raise HTTPException(409,'La modalità di installazione è definitiva')
    if not user.is_owner or not data.confirmed:raise HTTPException(403,'Conferma amministratore principale richiesta')
    from app.services.strong_auth import fulfilled,effective_policy,enrolled
    session=request.state.session
    if session.mfa_pending or not fulfilled(effective_policy(db,user),set(session.mfa_methods or [])&enrolled(db,user)):
        raise HTTPException(403,'Amministratore con autenticazione forte richiesto')
    if db.scalar(select(func.count()).select_from(User))!=1 or db.scalar(select(func.count()).select_from(Mailbox)):
        raise HTTPException(409,'Scelta disponibile solo alla prima installazione')
    row.mode=data.mode
    audit(db,'installation.mode_selected',user,request=request,details={'mode':row.mode})
    db.commit()
    return {'mode':row.mode}

@router.post('/bind-owner')
def bind_owner(data:BindIn,request:Request,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    if not user.is_owner:raise HTTPException(403,'Amministratore richiesto')
    bind_private(db,user.id,data.mailbox_id)
    audit(db,'installation.mailbox_bound',user,request=request,mailbox_id=data.mailbox_id,details={'user_id':user.id})
    db.commit();return {'ok':True}

@router.get('/preferences')
def preferences(user:User=Depends(current_user),db:Session=Depends(get_db)):
    pref=db.get(UserEmailPreference,user.id)
    return {'push_enabled':pref.push_enabled if pref else True}

@router.put('/preferences')
def save_preferences(data:PrefIn,request:Request,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.get(UserEmailPreference,user.id)
    if not row:
        from app.services.system_mail import user_email_choices
        row=UserEmailPreference(user_id=user.id,**user_email_choices(db,user));db.add(row)
    row.push_enabled=data.push_enabled
    audit(db,'user.push_preference',user,request=request,details={'enabled':data.push_enabled});db.commit()
    return data.model_dump()

@router.put('/mailboxes/{box_id}/preferences')
def save_box_preferences(box_id:str,data:BoxPrefIn,request:Request,user:User=Depends(only_admin),db:Session=Depends(get_db)):
    need_mailbox(db,user,box_id,'manage')
    row=db.get(MailboxEmailPreference,(user.id,box_id))
    if not row:row=MailboxEmailPreference(user_id=user.id,mailbox_id=box_id);db.add(row)
    for k,v in data.model_dump(exclude_none=True).items():setattr(row,k,v)
    if data.push_enabled is not None:row.in_app_enabled=data.push_enabled
    audit(db,'user.mailbox_view_preferences',user,request=request,mailbox_id=box_id,details=data.model_dump());db.commit()
    return data.model_dump()
