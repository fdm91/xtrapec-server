"""Per-mailbox grants for local and LDAP security groups."""
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import only_admin
from app.models import AccessGroup, GroupMember, GroupMailboxGrant, Mailbox, User
from app.services.auditing import audit

router = APIRouter(prefix='/access-groups', tags=['Groups and permissions'])

class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)

class GroupUpdate(BaseModel):
    name: str = Field(min_length=1,max_length=160)

class MemberChange(BaseModel):
    user_id: str

class GroupGrant(BaseModel):
    mailbox_id: str
    can_read: bool = False
    can_send: bool = False
    can_manage: bool = False
    can_bulk_send: bool | None = None
    role_id: str | None = None
    can_download: bool | None = None
    can_workflow: bool | None = None
    can_reply_only: bool = False
    can_claim_unassigned: bool = False

def group_out(db, group):
    members = list(db.scalars(select(GroupMember.user_id).where(GroupMember.group_id == group.id)))
    grants = list(db.scalars(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id == group.id)))
    return {'id': group.id, 'name': group.name, 'source': group.source, 'active': group.active,
            'strong_auth_policy': group.strong_auth_policy,
            'member_ids': members,
            'grants': [{'mailbox_id': x.mailbox_id, 'can_read': x.can_read,
                        'can_send': x.can_send, 'can_manage': x.can_manage, 'can_bulk_send': x.can_bulk_send,'role_id':x.role_id,'can_download':x.can_download,'can_workflow':x.can_workflow,'can_reply_only':x.can_reply_only,'can_claim_unassigned':x.can_claim_unassigned} for x in grants]}

@router.get('')
def list_groups(admin: User = Depends(only_admin), db: OrmSession = Depends(get_db),
                paginated: bool = False, summary: bool = False, q: str = '', offset: int = Query(default=0,ge=0),
                limit: int = Query(default=25,ge=1,le=250)):
    query=select(AccessGroup).where(AccessGroup.retired_at.is_(None))
    if q.strip():
        term='%'+q.strip()[:120].replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
        query=query.where(AccessGroup.name.ilike(term,escape='\\'))
    query=query.order_by(AccessGroup.name)
    if not paginated:
        return [group_out(db,g) for g in db.scalars(query)]
    total=db.scalar(select(func.count()).select_from(query.subquery())) or 0
    if summary:
        count=select(func.count()).select_from(GroupMember).where(GroupMember.group_id==AccessGroup.id).correlate(AccessGroup).scalar_subquery()
        rows=db.execute(query.add_columns(count.label('member_count')).limit(limit).offset(min(offset,100000))).all()
        return {'total':total,'items':[{'id':g.id,'name':g.name,'source':g.source,'active':g.active,'member_count':n} for g,n in rows]}
    return {'total':total,'items':[group_out(db,g) for g in db.scalars(query.limit(limit).offset(min(offset,100000)))]}


@router.get('/{group_id}')
def group_detail(group_id: str, admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    group=db.get(AccessGroup, group_id)
    if not group:
        raise HTTPException(404,'Gruppo non trovato')
    return group_out(db,group)

@router.post('', status_code=201)
def create_group(data: GroupCreate, request: Request, admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    if not data.name.strip(): raise HTTPException(422,'Nome gruppo non valido')
    group = AccessGroup(name=data.name.strip(), source='local')
    db.add(group); db.flush()
    audit(db,'group.created',admin,request=request,details={'group_id':group.id}); db.commit()
    return group_out(db,group)

@router.patch('/{group_id}')
def update_group(group_id:str,data:GroupUpdate,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    group=db.get(AccessGroup,group_id)
    if not group:raise HTTPException(404,'Gruppo non trovato')
    if group.source!='local':raise HTTPException(409,'Gruppo LDAP gestito dalla directory')
    name=data.name.strip()
    if not name:raise HTTPException(422,'Nome gruppo non valido')
    group.name=name
    audit(db,'group.updated',admin,request=request,details={'group_id':group.id});db.commit()
    return group_out(db,group)

@router.get('/{group_id}/members')
def list_members(group_id:str,offset:int=Query(0,ge=0),limit:int=Query(25,ge=1,le=250),admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    if not db.get(AccessGroup,group_id):raise HTTPException(404,'Gruppo non trovato')
    q=select(User).join(GroupMember,GroupMember.user_id==User.id).where(GroupMember.group_id==group_id)
    total=db.scalar(select(func.count()).select_from(q.subquery())) or 0
    return {'total':total,'items':[{'id':u.id,'username':u.username,'name':(' '.join([u.first_name or '',u.last_name or '']).strip() or u.username),'email':u.email} for u in db.scalars(q.order_by(User.username,User.id).offset(offset).limit(limit))]}

@router.put('/{group_id}/members/{user_id}')
def add_member(group_id: str,user_id: str,request: Request,admin: User=Depends(only_admin),db: OrmSession=Depends(get_db)):
    group=db.get(AccessGroup,group_id); user=db.get(User,user_id)
    if not group or not user or not user.active: raise HTTPException(404,'Utente o gruppo non trovato')
    if group.source != 'local': raise HTTPException(409,'Appartenenza LDAP gestita dalla directory')
    member=db.scalar(select(GroupMember).where(GroupMember.group_id==group_id,GroupMember.user_id==user_id))
    if not member and user.role=='admin':raise HTTPException(409,'L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')
    if not member: db.add(GroupMember(group_id=group_id,user_id=user_id))
    from app.dependencies import reject_conflicting_grants
    try:reject_conflicting_grants(db,user_ids=[user_id])
    except HTTPException:db.rollback();raise
    audit(db,'group.member_added',admin,request=request,details={'group_id':group_id,'user_id':user_id});db.commit()
    return {'ok':True}

@router.delete('/{group_id}/members/{user_id}')
def remove_member(group_id:str,user_id:str,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    group=db.get(AccessGroup,group_id)
    if not group: raise HTTPException(404,'Gruppo non trovato')
    if group.source!='local': raise HTTPException(409,'Appartenenza LDAP gestita dalla directory')
    member=db.scalar(select(GroupMember).where(GroupMember.group_id==group_id,GroupMember.user_id==user_id))
    if member: db.delete(member)
    audit(db,'group.member_removed',admin,request=request,details={'group_id':group_id,'user_id':user_id});db.commit()
    return {'ok':True}

@router.put('/{group_id}/mailboxes')
def set_group_grant(group_id:str,data:GroupGrant,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    group=db.get(AccessGroup,group_id)
    if not group or not db.get(Mailbox,data.mailbox_id): raise HTTPException(404,'Gruppo o casella non trovato')
    grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group_id,GroupMailboxGrant.mailbox_id==data.mailbox_id))
    if not grant: grant=GroupMailboxGrant(group_id=group_id,mailbox_id=data.mailbox_id);db.add(grant)
    from app.services.mailbox_roles import apply_grant
    apply_grant(db,grant,data)
    from app.dependencies import reject_conflicting_grants
    try:reject_conflicting_grants(db,mailbox_ids=[data.mailbox_id])
    except HTTPException:db.rollback();raise
    audit(db,'group.mailbox_permissions_changed',admin,request=request,mailbox_id=data.mailbox_id,
          details={'group_id':group_id,'read':grant.can_read,'send':grant.can_send,'manage':grant.can_manage,'bulk_send':grant.can_bulk_send,'role_id':grant.role_id,'download':grant.can_download,'workflow':grant.can_workflow})
    db.commit();return group_out(db,group)

@router.delete('/{group_id}/mailboxes/{mailbox_id}')
def remove_group_grant(group_id:str,mailbox_id:str,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group_id,GroupMailboxGrant.mailbox_id==mailbox_id))
    if grant: db.delete(grant)
    audit(db,'group.mailbox_permissions_removed',admin,request=request,mailbox_id=mailbox_id,details={'group_id':group_id})
    db.commit();return {'ok':True}
