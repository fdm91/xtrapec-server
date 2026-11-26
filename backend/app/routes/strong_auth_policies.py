"""Global, per-user and per-group MFA/passkey requirements with admin lockout guard."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin
from app.models import AccessGroup, StrongAuthSettings, User
from app.services.strong_auth import effective_policy, enrolled, fulfilled
from app.services.auditing import audit

router = APIRouter(prefix='/auth/policies', tags=['Strong authentication policies'])

PolicyName = Literal['optional', 'any', 'totp', 'passkey', 'both']

class PolicyIn(BaseModel):
    policy: PolicyName | None


def require_admin_survivability(db):
    admins = list(db.scalars(select(User).where(User.role=='admin',User.active.is_(True))))
    if admins and not any(fulfilled(effective_policy(db,admin),enrolled(db,admin)) for admin in admins):
        raise HTTPException(409, 'La policy bloccherebbe tutti gli amministratori. Configurare prima i fattori richiesti')


@router.get('')
def read_policy(admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    conf = db.get(StrongAuthSettings,1)
    return {'global_policy': conf.global_policy if conf else 'optional',
            'available_policies': ['optional','any','totp','passkey','both'],
            'effective_self':effective_policy(db,admin)}


@router.put('')
def update_global(data:PolicyIn,request:Request,admin:User=Depends(only_admin),
                  db:OrmSession=Depends(get_db)):
    if data.policy is None:raise HTTPException(422,'La policy globale non può essere ereditata')
    conf=db.get(StrongAuthSettings,1)
    if not conf:
        conf=StrongAuthSettings(id=1)
        db.add(conf)
    old=conf.global_policy
    conf.global_policy=data.policy
    db.flush()
    # 'optional' keeps the longstanding admin MFA floor. Do not block an admin
    # who is still doing initial factor enrollment when no policy is tightened.
    if data.policy not in ('optional','any'):
        require_admin_survivability(db)
    audit(db,'auth.policy_global_changed',admin,request=request,
          details={'previous':old,'next':data.policy})
    db.commit()
    return {'global_policy':conf.global_policy}


@router.get('/users/{user_id}/effective')
def read_user_effective_policy(user_id: str, admin: User = Depends(only_admin),
                               db: OrmSession = Depends(get_db)):
    from app.models import GroupMember
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, 'Utente non trovato')
    settings = db.get(StrongAuthSettings, 1)
    groups = db.scalars(select(AccessGroup).join(GroupMember, GroupMember.group_id == AccessGroup.id)
                        .where(GroupMember.user_id == user_id, AccessGroup.active.is_(True),
                               AccessGroup.strong_auth_policy.is_not(None))).all()
    return {'user_id': user_id, 'effective_policy': effective_policy(db, user),
            'global_policy': settings.global_policy if settings else 'optional',
            'user_policy': user.strong_auth_policy,
            'groups': [{'name': x.name, 'policy': x.strong_auth_policy} for x in groups],
            'admin_floor': bool(user.role == 'admin' or user.mfa_required)}


@router.put('/users/{user_id}')
def update_user_policy(user_id:str,data:PolicyIn,request:Request,
                       admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    target=db.get(User,user_id)
    if not target:
        raise HTTPException(404,'Utente non trovato')
    if target.retired_at:raise HTTPException(404,'Utente non trovato')
    if target.role=='admin':raise HTTPException(403,'Policy MFA individuale non modificabile per amministratori')
    previous=target.strong_auth_policy
    target.strong_auth_policy=data.policy
    db.flush()
    if target.role=='admin' and effective_policy(db,target) in ('totp','passkey','both'):
        require_admin_survivability(db)
    audit(db,'auth.policy_user_changed',admin,request=request,
          details={'target_id':target.id,'previous':previous,'next':target.strong_auth_policy})
    db.commit()
    return {'user_id':target.id,'policy':target.strong_auth_policy,
            'effective_policy':effective_policy(db,target)}


@router.put('/groups/{group_id}')
def update_group_policy(group_id:str,data:PolicyIn,request:Request,
                        admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    group=db.get(AccessGroup,group_id)
    if not group:
        raise HTTPException(404,'Gruppo non trovato')
    if group.retired_at:raise HTTPException(404,'Gruppo non trovato')
    previous=group.strong_auth_policy
    group.strong_auth_policy=data.policy
    db.flush()
    if data.policy in ('totp','passkey','both') or data.policy is None:
        require_admin_survivability(db)
    audit(db,'auth.policy_group_changed',admin,request=request,
          details={'group_id':group.id,'previous':previous,'next':group.strong_auth_policy})
    db.commit()
    return {'group_id':group.id,'policy':group.strong_auth_policy}
