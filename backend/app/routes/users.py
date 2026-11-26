from fastapi import APIRouter, Depends, HTTPException, Request, Query
from typing import Literal
from sqlalchemy import func, or_, select, delete, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.dependencies import only_admin
from app.models import User, Session, LoginChallenge, ApiToken
from app.schemas import UserIn, UserUpdate
from app.security import hash_password
from app.serializers import user_out
from app.services.auditing import audit

router = APIRouter(prefix='/users', tags=['Users'])


@router.get('')
def list_users(admin: User = Depends(only_admin), db: OrmSession = Depends(get_db),
               paginated: bool = False, offset: int = Query(default=0, ge=0),
               limit: int = Query(default=25, ge=1, le=250), q: str = '', include_inactive: bool = True,
               role_filter:Literal['admin','operator','manager','readonly']|None=None,mailbox_id:str|None=None,
               permission:Literal['read','send','manage','download','workflow','reply','claim','bulk']|None=None, mfa_filter:Literal['enabled','disabled']|None=None):
    query = select(User).where(User.retired_at.is_(None))
    if not include_inactive:query=query.where(User.active.is_(True),User.admin_disabled.is_(False))
    if q.strip():
        value = '%' + q.strip()[:120].replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
        query = query.where(or_(User.username.ilike(value, escape='\\'),
                                User.email.ilike(value, escape='\\'),
                                User.first_name.ilike(value, escape='\\'),
                                User.last_name.ilike(value, escape='\\')))
    from app.models import Passkey,Mailbox
    from app.dependencies import mailbox_permissions,extra_permission,may_reply,may_claim_unassigned,may_bulk_send
    from sqlalchemy import exists
    has_mfa=or_(User.totp_secret_encrypted.is_not(None),exists(select(Passkey.id).where(Passkey.user_id==User.id)))
    if mfa_filter:query=query.where(has_mfa if mfa_filter=='enabled' else ~has_mfa)
    if role_filter and role_filter not in ('manager',):query=query.where(User.role==role_filter)
    if role_filter=='manager' or mailbox_id or permission:
        boxes=list(db.scalars(select(Mailbox).where(Mailbox.active.is_(True),*( [Mailbox.id==mailbox_id] if mailbox_id else []))))
        allowed=[]
        for u in db.scalars(query):
            if role_filter=='manager' and u.role=='admin':continue
            for b in boxes:
                r,s,m=mailbox_permissions(db,u,b)
                if role_filter=='manager' and not m:continue
                if permission=='download':ok=extra_permission(db,u,b,'download')
                elif permission=='workflow':ok=extra_permission(db,u,b,'workflow')
                elif permission=='reply':ok=may_reply(db,u,b)
                elif permission=='claim':ok=may_claim_unassigned(db,u,b)
                elif permission=='bulk':ok=may_bulk_send(db,u,b)
                else:ok={'read':r,'send':s,'manage':m}.get(permission,any((r,s,m)))
                if ok:allowed.append(u.id);break
        query=query.where(User.id.in_(allowed))
    if not paginated:
        return [user_out(u) for u in db.scalars(query.order_by(User.username))]
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    users = list(db.scalars(query.order_by(User.username).limit(limit).offset(min(offset, 100000))))
    from datetime import datetime,timezone,timedelta
    from app.routes.auth import utc
    now=datetime.now(timezone.utc)
    activity=dict(db.execute(select(Session.user_id,func.max(Session.last_activity_at)).where(Session.user_id.in_([u.id for u in users]),Session.expires_at>now,Session.mfa_pending.is_(False)).group_by(Session.user_id)).all())
    passkeys=set(db.scalars(select(Passkey.user_id).where(Passkey.user_id.in_([u.id for u in users]))))
    return {'total': total, 'items': [{**user_out(u),'passkey_enabled':u.id in passkeys,'presence': ('offline' if not u.active or u.admin_disabled or u.id not in activity else 'online' if activity[u.id] and now-utc(activity[u.id])<=timedelta(seconds=90) else 'idle')} for u in users]}


@router.post('', status_code=201)
def create_user(payload: UserIn, request: Request, admin: User = Depends(only_admin),
                db: OrmSession = Depends(get_db)):
    from app.services.installation import mode,bind_private
    private=mode(db)=='private'
    if private and not payload.private_mailbox_id:raise HTTPException(422,'Selezionare una casella personale attiva')
    if not private and payload.private_mailbox_id:raise HTTPException(422,'Funzione disponibile solo in modalità privata')
    username, email = payload.username.strip().lower(), str(payload.email).lower()
    if username.startswith('retired-'):raise HTTPException(422,'Username riservato')
    conflicts=list(db.scalars(select(User).where(or_(User.username==username,User.email==email)).order_by(User.id).with_for_update()))
    if any(not x.retired_at or x.active for x in conflicts):raise HTTPException(409,'Username o email gia presente')
    from app.services.retired_users import scrub
    for old in conflicts:scrub(db,old)
    from app.services.password_policy import validate_password
    validate_password(db,payload.password)
    user = User(username=username, email=email, first_name=payload.first_name,
                last_name=payload.last_name, role='operator',
                password_hash=hash_password(payload.password),password_change_required=True,profile=payload.profile.model_dump(mode='json'))
    db.add(user)
    try:db.flush()
    except IntegrityError:
        db.rollback();raise HTTPException(409,'Username o email gia presente')
    if private:bind_private(db,user.id,payload.private_mailbox_id)
    audit(db, 'user.created', admin, request=request, details={'target_user_id': user.id, 'role': user.role, 'default_mailbox_access': 'private' if private else 'none', 'private_mailbox_id': payload.private_mailbox_id})
    db.commit()
    return user_out(user)


@router.patch('/{user_id}')
def update_user(user_id: str, payload: UserUpdate, request: Request,
                admin: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    target = db.get(User,user_id)
    if not target:
        raise HTTPException(404, 'Utente non trovato')
    if target.retired_at:raise HTTPException(409,'Identità eliminata dallo spazio di lavoro')
    changes = payload.model_dump(exclude_unset=True,mode='json')
    from app.services.installation import mode
    if mode(db)=='private' and changes.get('role') not in (None,target.role):raise HTTPException(403,'Funzione disponibile solo in modalità aziendale')
    if target.is_owner and (changes.get('active') is False or (changes.get('role') is not None and changes['role'] != 'admin')):
        raise HTTPException(409, 'Il ruolo e lo stato dell amministratore principale sono protetti')
    if changes.get('active') is False and target.id==admin.id:
        raise HTTPException(409,'Amministratore protetto')
    if changes.get('active') is False:
        from app.routes.admin_actions import consume
        consume(db,request,admin,user_id,'deactivate')
    target = db.scalar(select(User).where(User.id==user_id).with_for_update().execution_options(populate_existing=True))
    if not target or target.retired_at:raise HTTPException(409,'Identità eliminata dallo spazio di lavoro')
    if changes.get('active') is False and target.is_owner:raise HTTPException(409,'Amministratore protetto')
    if changes.get('active') is False and target.role=='admin' and not admin.is_owner:raise HTTPException(403,'Operazione amministrativa non autorizzata')
    if target.role == 'admin' and (changes.get('active') is False or changes.get('role', 'admin') != 'admin'):
        others = db.scalar(select(func.count()).select_from(User).where(
            User.role == 'admin', User.active.is_(True), User.id != user_id))
        if not others:
            raise HTTPException(409, 'Impossibile rimuovere l ultimo amministratore attivo')
    if target.account_source == 'ldap' and any(k in changes for k in ('first_name', 'last_name', 'username', 'email', 'profile')):
        raise HTTPException(409, 'Anagrafica LDAP gestita dalla directory')
    if 'username' in changes and changes['username'] is not None:
        changes['username'] = changes['username'].strip().lower()
    if 'email' in changes and changes['email'] is not None:
        changes['email'] = str(changes['email']).strip().lower()
    if any(v is None for v in changes.values()):
        raise HTTPException(422, 'I campi modificati non possono essere null')
    if 'role' in changes and changes['role'] not in ('admin','operator') and changes['role'] != target.role:
        raise HTTPException(422,'Ruolo globale non valido')
    previous_role=target.role
    if 'active' in changes:target.admin_disabled=not changes['active']
    for k,v in changes.items():setattr(target,k,v)
    if changes.get('active') is False or ('role' in changes and changes['role']!=previous_role):
        from app.services.ldap_cache import clear_cache
        clear_cache(target)
        db.execute(delete(Session).where(Session.user_id==target.id))
        db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==target.id))
        from datetime import datetime,timezone
        db.execute(update(ApiToken).where(ApiToken.created_by_id==target.id,ApiToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
    try:
        db.flush()
        if target.active and ('role' in changes or 'active' in changes):
            from app.dependencies import reject_conflicting_grants
            reject_conflicting_grants(db,user_ids=[target.id])
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, 'Username o email gia presente')
    audit(db, 'user.updated', admin, request=request,
          details={'target_user_id': target.id, 'changed_fields': sorted(changes)})
    db.commit()
    return user_out(target)


@router.post('/{user_id}/revoke-ldap-cache')
def revoke_ldap_cache(user_id:str,request:Request,admin:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    target=db.scalar(select(User).where(User.id==user_id).with_for_update())
    if not target:raise HTTPException(404,'Utente non trovato')
    from app.services.ldap_cache import clear_cache
    clear_cache(target)
    db.execute(delete(Session).where(Session.user_id==user_id))
    db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==user_id))
    audit(db,'user.ldap_cache_revoked',admin,request=request,details={'target_user_id':user_id});db.commit();return {'ok':True}
