from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from cryptography.fernet import InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, mailbox_permissions, need_mailbox, only_admin, may_bulk_send
from app.models import Mailbox, MailboxGrant, GroupMailboxGrant, GroupMember, AccessGroup, User
from app.schemas import GrantIn, MailboxIn, MailboxUpdate, ImapDiscoveryIn
from app.security import encrypt_secret, fernet
from app.serializers import grant_out, mailbox_out
from app.services.auditing import audit
from app.services.connections import imap_connect, smtp_connect

from app.services.worker_guard import try_mailbox_transaction_lock


router = APIRouter(prefix='/mailboxes', tags=['Mailboxes'])


def _out(box, permissions):
    return mailbox_out(box, *permissions)


@router.get('')
def list_mailboxes(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.services.installation import mode
    from app.models import MailboxEmailPreference
    private=mode(db)=='private'
    result = []
    for box in db.scalars(select(Mailbox).order_by(Mailbox.name)):
        p = mailbox_permissions(db, user, box)
        if p[0] or p[1] or p[2]:
            item = _out(box, p)
            if user.role=='admin':
                binding=db.scalar(select(MailboxGrant).where(MailboxGrant.mailbox_id==box.id,MailboxGrant.private_binding.is_(True))) if private else None
                pref=db.get(MailboxEmailPreference,(user.id,box.id))
                item.update(private_owner_id=binding.user_id if binding else None,dashboard_visible=pref.dashboard_visible if pref else True,push_enabled=pref.push_enabled if pref else True)
            item['permissions']['bulk_send'] = may_bulk_send(db, user, box)
            from app.dependencies import extra_permission
            item['permissions']['download'] = extra_permission(db,user,box,'download')
            item['permissions']['workflow'] = extra_permission(db,user,box,'workflow')
            from app.dependencies import may_reply,reply_only,may_claim_unassigned,may_bcc
            item['permissions'].update(reply=may_reply(db,user,box),reply_only=reply_only(db,user,box),claim=may_claim_unassigned(db,user,box),bcc=may_bcc(db,user,box))
            item['offline'] = bool(p[0] and box.active and box.consecutive_access_failures >= 3)
            if not p[0]: item['last_error']=None
            result.append(item)
    return result




@router.get('/summary')
def mailbox_summary(user: User = Depends(current_user), db: OrmSession = Depends(get_db), dashboard: bool=False):
    """Counts only visible non-receipt inbound work and confirmed offline accounts."""
    if db.get_bind().dialect.name == "postgresql":
        db.connection().exec_driver_sql("SET LOCAL jit = off")
    from sqlalchemy import func
    from app.models import Message, PecReceipt
    from app.routes.messages import _visibility_query
    visible = _visibility_query(db, user).where(
        Message.direction == 'inbound', Message.workflow_state == 'unmanaged',
        ~Message.id.in_(select(PecReceipt.receipt_message_id)))
    from app.services.installation import hidden_dashboard
    box_query=select(Mailbox).order_by(Mailbox.name)
    if dashboard and user.role=='admin':
        hidden=hidden_dashboard(user)
        box_query=box_query.where(~Mailbox.id.in_(hidden))
        visible=visible.where(~Message.mailbox_id.in_(hidden))
    from app.services.assignments import unassigned_predicate, managed_controlled_scope
    unassigned = db.scalar(select(func.count()).select_from(visible.where(Message.mailbox_id.in_(managed_controlled_scope(db,user)), unassigned_predicate()).subquery())) or 0
    inbound=_visibility_query(db,user).where(Message.direction=='inbound',~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if dashboard and user.role=='admin':inbound=inbound.where(~Message.mailbox_id.in_(hidden))
    counts={}
    for mid,state,n in db.execute(inbound.with_only_columns(Message.mailbox_id,Message.workflow_state,func.count()).group_by(Message.mailbox_id,Message.workflow_state)):
        counts.setdefault(mid,{})[state]=int(n)
    unassigned_counts=dict(db.execute(visible.where(Message.mailbox_id.in_(managed_controlled_scope(db,user)),unassigned_predicate()).with_only_columns(Message.mailbox_id,func.count()).group_by(Message.mailbox_id)).all())
    data = []
    for box in db.scalars(box_query):
        perms = mailbox_permissions(db, user, box)
        if not box.active or not any(perms):
            continue
        c=counts.get(box.id,{})
        count=c.get('unmanaged',0)
        data.append({'mailbox_id': box.id, 'unmanaged': count,'managed':c.get('managed',0),'total':sum(c.values()),'unassigned':int(unassigned_counts.get(box.id,0)) if perms[2] else None,
                     'error': bool(box.last_error) and perms[0],
                     'offline': bool(box.active and perms[0] and box.consecutive_access_failures>=3),
                     'online':bool(perms[0] and __import__('app.routes.operations',fromlist=['mailbox_state']).mailbox_state(box.active,box.last_access_check_at,box.consecutive_access_failures,box.poll_seconds,datetime.now(timezone.utc))=='online'),
                     'last_error': box.last_error if perms[0] else None})
    return {'items': data, 'total_unmanaged': sum(row['unmanaged'] for row in data), 'total_unassigned': unassigned,
            'error_count': sum(bool(row['error']) for row in data), 'offline_count':sum(bool(row['offline']) for row in data)}

@router.post('', status_code=201)
def create_mailbox(payload: MailboxIn, request: Request, user: User = Depends(only_admin),
                   db: OrmSession = Depends(get_db)):
    if db.scalar(select(Mailbox).where(Mailbox.email_address == str(payload.email_address).lower())):
        raise HTTPException(409, 'Casella gia registrata')
    from app.services.installation import mode
    if mode(db)=='private' and payload.mode!='shared':raise HTTPException(422,'Funzione disponibile solo in modalità aziendale')
    _verify_discovery(payload, user)
    fields = payload.model_dump(exclude={'imap_password', 'smtp_password', 'smtp_same_credentials', 'folder_mappings', 'discovery_proof'})
    fields['email_address'] = str(payload.email_address).lower()
    if payload.smtp_same_credentials:
        fields['smtp_username'] = payload.imap_username
    imap_secret = encrypt_secret(payload.imap_password)
    box = Mailbox(**fields,
                  imap_password_encrypted=imap_secret,
                  smtp_password_encrypted=imap_secret if payload.smtp_same_credentials else encrypt_secret(payload.smtp_password))
    db.add(box)
    db.flush()
    if payload.folder_mappings:
        from app.services.folder_mapping import configure_folders
        configure_folders(db, box.id, payload.folder_mappings, policy=payload.initial_sync_policy)
    audit(db, 'mailbox.created', user, request=request, mailbox_id=box.id,
          details={'initial_sync_policy': box.initial_sync_policy,
                   'initial_sync_cutoff_date': (box.initial_sync_cutoff_date.isoformat()
                                                if box.initial_sync_cutoff_date else None)})
    db.commit()
    return _out(box, (True, True, True))


@router.patch('/{box_id}')
def update_mailbox(box_id: str, payload: MailboxUpdate, request: Request,
                   user: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    box = need_mailbox(db, user, box_id, 'manage')
    update = payload.model_dump(exclude_unset=True)
    from app.services.installation import mode
    if mode(db)=='private' and update.get('mode') not in (None,'shared'):raise HTTPException(422,'Funzione disponibile solo in modalità aziendale')
    previous_active=box.active
    share_smtp = bool(update.pop('smtp_same_credentials', False))
    # Once an IMAP UID snapshot exists, switching host/account/folder would reuse the
    # old UID cursor against a different namespace and can silently miss PEC mail.
    identity = ('imap_host', 'imap_username', 'imap_folder', 'imap_port', 'imap_security')
    from app.models import MailboxFolder
    has_snapshot = box.initial_snapshot_uidvalidity or db.scalar(select(MailboxFolder.id).where(MailboxFolder.mailbox_id==box.id, MailboxFolder.initial_snapshot_uidvalidity.is_not(None)).limit(1))
    if has_snapshot and any(
        update.get(key) is not None and update[key] != getattr(box, key)
        for key in identity
    ):
        raise HTTPException(409, 'Impossibile modificare identita IMAP con storico: creare una nuova casella o migrare in modo controllato')
    # A changed IMAP endpoint, credential or reactivation invalidates the last
    # observation. Never label an untested configuration as healthy.
    changed_imap = any(k in update and update[k] is not None and (k=='imap_password' or update[k]!=getattr(box,k,None))
           for k in ('imap_host','imap_username','imap_folder','imap_port','imap_security','imap_password'))
    if changed_imap or (update.get('active') is True and not previous_active):
        _reverify_existing_imap(db, box, update)
    if changed_imap or (update.get('active') is not None and update['active'] != previous_active):
        box.last_access_check_at=None
        box.consecutive_access_failures=0
        box.last_sync_at=None
    for k, v in update.items():
        if v is None:
            continue
        if k in {'imap_password', 'smtp_password'}:
            setattr(box, k + '_encrypted', encrypt_secret(v))
        else:
            setattr(box, k, v)
    if share_smtp:
        box.smtp_username = box.imap_username
        box.smtp_password_encrypted = box.imap_password_encrypted
    audit(db, 'mailbox.updated', user, request=request, mailbox_id=box.id,
          details={'changed_fields': sorted(update) + (['smtp_same_credentials'] if share_smtp else []),
                   **({'active_before':previous_active,'active_after':box.active} if previous_active!=box.active else {})})
    db.commit()
    return _out(box, (True, True, True))


def _reverify_existing_imap(db, box, update):
    from app.models import MailboxFolder
    from app.security import decrypt_secret
    from app.services.connections import imap_connect_credentials
    from app.services.imap_discovery import discover_folders
    def proposed(key):
        return update[key] if update.get(key) is not None else getattr(box, key)
    conn = None
    try:
        password = update.get('imap_password')
        if password is None:
            password = decrypt_secret(box.imap_password_encrypted)
        conn = imap_connect_credentials(proposed('imap_host'), proposed('imap_port'),
                                        proposed('imap_security'), proposed('imap_username'), password)
        folders = discover_folders(conn)
        exact = {f['remote_name'] for f in folders}
        primary = proposed('imap_folder')
        required = {f.remote_name for f in db.scalars(select(MailboxFolder).where(MailboxFolder.mailbox_id == box.id, MailboxFolder.enabled.is_(True)))}
        if any(primary.casefold()==name.casefold() for name in required) or not required <= exact or (primary not in exact and not (primary.casefold() == 'inbox' and any(x.casefold() == 'inbox' for x in exact))):
            raise HTTPException(409, 'Cartelle configurate non confermate dal provider IMAP')
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(502, 'Rilevamento IMAP non riuscito: verificare parametri e accesso') from None
    finally:
        if conn:
            try: conn.logout()
            except Exception: pass


@router.get('/{box_id}/grants')
def list_grants(box_id: str, user: User = Depends(only_admin), db: OrmSession = Depends(get_db),
                paginated: bool = False, q: str = '', offset: int = Query(default=0,ge=0),
                limit: int = Query(default=25,ge=1,le=250)):
    need_mailbox(db, user, box_id, 'manage')
    query = select(MailboxGrant, User).join(User, User.id == MailboxGrant.user_id).where(MailboxGrant.mailbox_id == box_id)
    if q.strip():
        needle = '%' + q.strip()[:120].replace('\\','\\\\').replace('%','\\%').replace('_','\\_') + '%'
        query=query.where(or_(User.username.ilike(needle,escape='\\'),User.email.ilike(needle,escape='\\'),
                              User.first_name.ilike(needle,escape='\\'),User.last_name.ilike(needle,escape='\\')))
    query=query.order_by(User.username)
    if not paginated:
        return [grant_out(g) for g,u in db.execute(query)]
    count=db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows=db.execute(query.limit(limit).offset(min(offset,100000))).all()
    return {'total':count,'items':[{**grant_out(g),'username':u.username,'email':u.email,
              'display_name':f'{u.first_name} {u.last_name}'.strip(),'active':u.active} for g,u in rows]}


@router.get('/{box_id}/group-grants')
def list_group_grants(box_id: str, user: User = Depends(only_admin), db: OrmSession = Depends(get_db),
                      paginated: bool = True, q: str = '', offset: int = Query(default=0,ge=0),
                      limit: int = Query(default=25,ge=1,le=250)):
    """Only groups with explicit grants; searchable before adding new principals."""
    need_mailbox(db, user, box_id, 'manage')
    query=select(GroupMailboxGrant, AccessGroup).join(AccessGroup, AccessGroup.id==GroupMailboxGrant.group_id).where(
        GroupMailboxGrant.mailbox_id==box_id)
    if q.strip():
        needle='%'+q.strip()[:120].replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'
        query=query.where(AccessGroup.name.ilike(needle,escape='\\'))
    query=query.order_by(AccessGroup.name)
    count=db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows=db.execute(query.limit(limit).offset(min(offset,100000))).all() if paginated else db.execute(query).all()
    out=[{'group_id':g.group_id,'mailbox_id':g.mailbox_id,'name':group.name,'source':group.source,
          'active':group.active,'can_read':g.can_read,'can_send':g.can_send,'can_manage':g.can_manage,'can_bulk_send':g.can_bulk_send,'role_id':g.role_id,'can_download':g.can_download,'can_workflow':g.can_workflow,'can_reply_only':g.can_reply_only,'can_claim_unassigned':g.can_claim_unassigned}
         for g,group in rows]
    return {'total':count,'items':out} if paginated else out


@router.get('/{box_id}/grants/{target_user_id}')
def get_user_grant(box_id:str,target_user_id:str,user:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    """Lookup by principal ID: safe on very large directories (no 100-row search cap)."""
    need_mailbox(db,user,box_id,'manage')
    target=db.get(User,target_user_id)
    if not target:
        raise HTTPException(404,'Utente non disponibile')
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.mailbox_id==box_id,MailboxGrant.user_id==target_user_id))
    return grant_out(grant) if grant else {'mailbox_id':box_id,'user_id':target_user_id,
        'can_read':False,'can_send':False,'can_manage':False,'can_bulk_send':False,'granted':False}


@router.delete('/{box_id}/grants/{target_user_id}')
def revoke_grant(box_id:str,target_user_id:str,request:Request,user:User=Depends(only_admin),db:OrmSession=Depends(get_db)):
    need_mailbox(db,user,box_id,'manage')
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.mailbox_id==box_id,MailboxGrant.user_id==target_user_id))
    if grant:
        db.delete(grant)
        audit(db,'mailbox.permissions_removed',user,request=request,mailbox_id=box_id,details={'target_user_id':target_user_id})
        db.commit()
    return {'ok':True}


@router.put('/{box_id}/grants')
def set_grant(box_id: str, payload: GrantIn, request: Request, user: User = Depends(only_admin),
              db: OrmSession = Depends(get_db)):
    need_mailbox(db, user, box_id, 'manage')
    target = db.get(User, payload.user_id)
    if not target or not target.active:
        raise HTTPException(404, 'Utente non disponibile')
    grant = db.scalar(select(MailboxGrant).where(MailboxGrant.mailbox_id == box_id,
                                               MailboxGrant.user_id == payload.user_id))
    if not grant and target.role=='admin':raise HTTPException(409,'L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')
    if not grant:
        grant = MailboxGrant(mailbox_id=box_id, user_id=payload.user_id)
        db.add(grant)
    from app.services.mailbox_roles import apply_grant
    apply_grant(db,grant,payload)
    from app.dependencies import reject_conflicting_grants
    try:reject_conflicting_grants(db,user_ids=[target.id],mailbox_ids=[box_id])
    except HTTPException:db.rollback();raise
    audit(db, 'mailbox.permissions_changed', user, request=request, mailbox_id=box_id,
          details={'target_user_id': payload.user_id, 'read': grant.can_read,
                   'send': grant.can_send, 'manage': grant.can_manage, 'bulk_send': grant.can_bulk_send, 'role_id':grant.role_id,'download':grant.can_download,'workflow':grant.can_workflow})
    db.commit()
    return grant_out(grant)


@router.post('/{box_id}/sync')
def request_sync(box_id: str, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    if not try_mailbox_transaction_lock(db, box_id):
        raise HTTPException(409, 'Sincronizzazione in corso: riprovare')
    box = need_mailbox(db, user, box_id, 'manage')
    if not box.active:raise HTTPException(403,'Casella PEC disabilitata')
    box.last_sync_at = None
    audit(db, 'mailbox.sync_requested', user, request=request, mailbox_id=box.id)
    db.commit()
    return {'ok': True, 'message': 'Sincronizzazione richiesta al worker'}


@router.post('/{box_id}/test')
def test_connections(box_id: str, request: Request, user: User = Depends(only_admin),
                     db: OrmSession = Depends(get_db)):
    box = need_mailbox(db, user, box_id, 'manage')
    result = {'imap': False, 'smtp': False}
    errors = {}
    try:
        conn = imap_connect(box)
        try:
            conn.select(box.imap_folder, readonly=True)
            result['imap'] = True
        finally:
            conn.logout()
    except Exception as exc:
        errors['imap'] = type(exc).__name__
    try:
        conn = smtp_connect(box)
        try:
            result['smtp'] = True
        finally:
            conn.quit()
    except Exception as exc:
        errors['smtp'] = type(exc).__name__
    audit(db, 'mailbox.connection_test', user, request=request, mailbox_id=box.id,
          details={**result, 'errors': errors})
    db.commit()
    return {**result, 'errors': errors}


@router.get('/{box_id}/operators')
def list_operators(box_id: str, user: User = Depends(current_user),
                   db: OrmSession = Depends(get_db)):
    """Only active users with read access to this mailbox can be assignees."""
    box = need_mailbox(db, user, box_id, 'manage')
    from app.serializers import user_out
    return [user_out(u, private=False) for u in db.scalars(select(User).where(User.active.is_(True),
                                                           User.role != 'admin').order_by(User.username))
            if mailbox_permissions(db, u, box)[0]]


@router.get('/{box_id}/quota')
def mailbox_quota(box_id: str, user: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    """Live read-only quota check, persisted for dashboard and alert dedup."""
    from app.services.quota_monitor import refresh_quota, snapshot_out
    from app.models import SystemMailSettings
    box = need_mailbox(db, user, box_id, 'manage')
    settings = db.get(SystemMailSettings, 1)
    threshold = settings.quota_threshold_percent if settings else 90
    return snapshot_out(refresh_quota(db, box), threshold)


@router.post('/quota/refresh')
def refresh_quotas(request: Request, user: User = Depends(only_admin),
                   db: OrmSession = Depends(get_db)):
    """Queue fresh IMAP QUOTA checks; one worker handles the provider safely."""
    from app.services.quota_monitor import request_quota_checks
    boxes = db.scalars(select(Mailbox).where(Mailbox.active.is_(True)).order_by(Mailbox.name)).all()
    scheduled = request_quota_checks(db, boxes)
    audit(db, 'mailbox.quota_refresh_requested', user, request=request,
          details={'mailbox_count': len(boxes), 'scheduled': scheduled})
    db.commit()
    return {'scheduled': scheduled, 'total': len(boxes), 'status': 'queued'}


@router.get('/quota/visible')
def visible_quota(user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    """Read-only IMAP quota snapshots for authorised mailbox cards; no network calls."""
    from app.models import MailboxQuotaSnapshot, SystemMailSettings
    from app.services.quota_monitor import snapshot_out
    settings = db.get(SystemMailSettings, 1)
    threshold = settings.quota_threshold_percent if settings else 90
    return [{'mailbox_id': box.id, 'name': box.name,
             **snapshot_out(db.get(MailboxQuotaSnapshot, box.id), threshold)}
            for box in db.scalars(select(Mailbox).order_by(Mailbox.name))
            if mailbox_permissions(db, user, box)[0]]


@router.get('/quota/summary')
def quota_summary(user: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    from app.models import MailboxQuotaSnapshot, SystemMailSettings
    from app.services.quota_monitor import snapshot_out
    settings = db.get(SystemMailSettings, 1)
    threshold = settings.quota_threshold_percent if settings else 90
    boxes = db.scalars(select(Mailbox).order_by(Mailbox.name)).all()
    return [{'mailbox_id': box.id, 'name': box.name,
             **snapshot_out(db.get(MailboxQuotaSnapshot, box.id), threshold)} for box in boxes]

@router.get('/{box_id}/assignable-principals')
def assignable_principals(box_id: str, kind: str = 'user', q: str = '', limit: int = Query(default=25, ge=1, le=100),
                          offset: int = Query(default=0, ge=0, le=100000),
                          user: User = Depends(current_user), db: OrmSession = Depends(get_db), purpose: str = 'assignment'):
    """Principal picker for mailbox managers: all filters run server-side."""
    box = need_mailbox(db, user, box_id, 'manage')
    if kind not in {'user','group'}:
        raise HTTPException(422, 'Tipo assegnatario non valido')
    if purpose not in {'assignment','signature'}:
        raise HTTPException(422, 'Tipo assegnatario non valido')
    def picker_grant(model):
        if purpose == 'signature':
            return or_(model.can_send.is_(True),model.can_reply_only.is_(True),model.can_manage.is_(True))
        return or_(model.can_read.is_(True),model.can_manage.is_(True))
    q = q.strip()[:120].replace('\\','\\\\').replace('%','\\%').replace('_','\\_')
    pat = f'%{q}%'
    if kind == 'group':
        query = select(AccessGroup).join(GroupMailboxGrant, GroupMailboxGrant.group_id == AccessGroup.id).where(
            GroupMailboxGrant.mailbox_id == box.id, AccessGroup.active.is_(True),
            picker_grant(GroupMailboxGrant))
        if q:
            query = query.where(AccessGroup.name.ilike(pat, escape='\\'))
        count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = db.scalars(query.order_by(AccessGroup.name).offset(offset).limit(limit)).all()
        return {'total': count, 'items': [{'id': x.id, 'name': x.name,
            'source': x.source, 'active': x.active} for x in rows]}
    direct = select(MailboxGrant.user_id).where(MailboxGrant.mailbox_id == box.id,
        picker_grant(MailboxGrant))
    via_group = select(GroupMember.user_id).join(
        AccessGroup, AccessGroup.id == GroupMember.group_id).join(
        GroupMailboxGrant, GroupMailboxGrant.group_id == GroupMember.group_id).where(
        GroupMailboxGrant.mailbox_id == box.id,AccessGroup.active.is_(True),
        picker_grant(GroupMailboxGrant))
    query = select(User).where(User.active.is_(True), User.admin_disabled.is_(False),
        or_(User.id.in_(direct), User.id.in_(via_group), User.role=='admin'))
    if q:
        query = query.where(or_(User.username.ilike(pat,escape='\\'),User.email.ilike(pat,escape='\\'),
                                User.first_name.ilike(pat,escape='\\'),User.last_name.ilike(pat,escape='\\')))
    count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(User.username).offset(offset).limit(limit)).all()
    from app.serializers import user_out
    return {'total': count, 'items': [user_out(x, private=False) for x in rows]}


@router.post('/imap/discover')
def discover_new_account(payload: ImapDiscoveryIn, admin: User = Depends(only_admin)):
    """LIST-only preview before creating a mailbox. Credentials are not saved."""
    from app.services.connections import imap_connect_credentials
    from app.services.imap_discovery import discover_folders
    conn = None
    try:
        conn = imap_connect_credentials(payload.imap_host, payload.imap_port,
                 payload.imap_security, payload.imap_username, payload.imap_password)
        return discover_folders(conn)
    except Exception:
        raise HTTPException(502, 'Rilevamento IMAP non riuscito: verificare parametri e accesso') from None
    finally:
        if conn:
            try: conn.logout()
            except Exception: pass


def _connection_fingerprint(payload):
    from app.config import get_settings
    values = [payload.imap_host, payload.imap_port, payload.imap_security,
              payload.imap_username, payload.imap_password]
    return hmac.new(get_settings().app_encryption_key.strip().encode(),
                    b'xtrapec-imap-discovery-v1\0' + json.dumps(values).encode(),
                    hashlib.sha256).hexdigest()


def _issue_discovery(payload, user, folders):
    claims = {'purpose': 'mailbox-create-v1', 'user': user.id,
              'connection': _connection_fingerprint(payload),
              'folders': [row['remote_name'] for row in folders]}
    return fernet().encrypt(json.dumps(claims).encode()).decode()


def _verify_discovery(payload, user):
    try:
        claims = json.loads(fernet().decrypt(payload.discovery_proof.encode(), ttl=600))
        if (claims['purpose'] != 'mailbox-create-v1' or claims['user'] != user.id
                or not hmac.compare_digest(claims['connection'], _connection_fingerprint(payload))):
            raise ValueError('invalid proof')
        names = set(claims['folders'])
        if (payload.imap_folder.casefold() != 'inbox' or payload.imap_folder not in names
                or any(m.remote_name not in names for m in payload.folder_mappings)):
            raise ValueError('invalid mapping')
    except (ValueError, TypeError, KeyError, UnicodeError, InvalidToken):
        raise HTTPException(422, 'Rileva e conferma nuovamente le cartelle IMAP') from None


@router.post('/imap/discover-confirmable')
def discover_confirmable_account(payload: ImapDiscoveryIn, admin: User = Depends(only_admin)):
    folders = discover_new_account(payload, admin)
    if not any(row['remote_name'].casefold() == 'inbox' for row in folders):
        raise HTTPException(422, 'Rileva e conferma nuovamente le cartelle IMAP')
    return {'folders': folders, 'discovery_proof': _issue_discovery(payload, admin, folders)}
