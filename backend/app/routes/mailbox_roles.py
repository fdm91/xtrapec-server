from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin
from app.models import User, MailboxRole, MailboxGrant, GroupMailboxGrant
from app.services.auditing import audit
from app.services.mailbox_roles import PRESETS, normalize, role_out, refresh_linked_grants

router=APIRouter(prefix='/mailbox-roles',tags=['Mailbox roles'])

class RoleIn(BaseModel):
    name: str=Field(min_length=1,max_length=120)
    can_read: bool=False
    can_send: bool=False
    can_manage: bool=False
    can_bulk_send: bool=False
    can_download: bool=False
    can_workflow: bool=False
    can_reply_only: bool=False
    can_claim_unassigned: bool=False

@router.get('')
def list_roles(admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    return [{'id':key,'builtin':True,**value} for key,value in PRESETS.items()]+[role_out(r) for r in db.scalars(select(MailboxRole).where(MailboxRole.id.not_in(tuple(PRESETS))).order_by(MailboxRole.name))]

def save_role(db,role,data,admin,request,action):
    name=data.name.strip()
    if not name or name.casefold() in {x['name'].casefold() for x in PRESETS.values()}:
        raise HTTPException(422,'Nome ruolo PEC non valido')
    role.name=name
    for k,v in normalize(data.model_dump()).items():setattr(role,k,v)
    try:
        db.flush();refresh_linked_grants(db,role)
        from app.dependencies import reject_conflicting_grants
        try:reject_conflicting_grants(db)
        except HTTPException:db.rollback();raise
        audit(db,action,admin,request=request,details={'role_id':role.id,'rights':normalize(data.model_dump())});db.commit()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Nome ruolo PEC gia presente') from None
    return role_out(role)

@router.post('',status_code=201)
def create_role(data:RoleIn,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    if (db.scalar(select(func.count()).select_from(MailboxRole).where(MailboxRole.id.not_in(tuple(PRESETS)))) or 0)>=250:
        raise HTTPException(409,'Limite ruoli PEC raggiunto')
    role=MailboxRole(name=data.name.strip());db.add(role)
    return save_role(db,role,data,admin,request,'role.created')

@router.put('/{role_id}')
def update_role(role_id:str,data:RoleIn,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    if role_id in PRESETS:raise HTTPException(409,'Ruolo PEC predefinito non modificabile')
    role=db.scalar(select(MailboxRole).where(MailboxRole.id==role_id).with_for_update())
    if not role:raise HTTPException(404,'Ruolo PEC non trovato')
    return save_role(db,role,data,admin,request,'role.updated')

@router.delete('/{role_id}')
def delete_role(role_id:str,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    if role_id in PRESETS:raise HTTPException(409,'Ruolo PEC predefinito non modificabile')
    role=db.scalar(select(MailboxRole).where(MailboxRole.id==role_id).with_for_update())
    if not role:raise HTTPException(404,'Ruolo PEC non trovato')
    if any(db.scalar(select(model.id).where(model.role_id==role_id).limit(1)) for model in (MailboxGrant,GroupMailboxGrant)):
        raise HTTPException(409,'Ruolo PEC ancora assegnato')
    audit(db,'role.deleted',admin,request=request,details={'role_id':role.id});db.delete(role);db.commit();return {'ok':True}
