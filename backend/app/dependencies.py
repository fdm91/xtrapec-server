import secrets
from datetime import datetime, timezone
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.models import Mailbox, MailboxGrant, GroupMailboxGrant, GroupMember, AccessGroup, Session, User, Passkey
from app.security import token_hash
from app.services.strong_auth import effective_policy, fulfilled, enrolled

COOKIE_NAME = 'mp_session'
UNSAFE_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}


def current_user(request: Request, db: OrmSession = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(401, 'Accesso richiesto')
    session = db.scalar(select(Session).where(Session.token_hash == token_hash(token)))
    if not session or (session.expires_at.replace(tzinfo=timezone.utc) if session.expires_at.tzinfo is None else session.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(401, 'Sessione scaduta')
    if session.remembered:
        from app.services.session_security import policy
        if not policy(db)['remember_enabled']:
            raise HTTPException(401, 'Sessione scaduta')
    user = db.get(User, session.user_id)
    if not user or not user.active or user.admin_disabled:
        raise HTTPException(401, 'Utente non disponibile')
    mfa_pending = session.mfa_pending or not fulfilled(effective_policy(db,user), set(session.mfa_methods or []) & enrolled(db,user))
    if mfa_pending:
        allowed = ('/api/v1/auth/me', '/api/v1/auth/logout', '/api/v1/auth/mfa/',
                   '/api/v1/auth/passkeys/')
        path = request.url.path
        if not any(path == prefix or path.startswith(prefix) for prefix in allowed):
            raise HTTPException(403, 'Configurare MFA o passkey prima di accedere alle PEC')
    # A temporary password never authorizes workspace access. Preserve MFA-first
    # enrollment, then allow only the dedicated password change and logout/me.
    if user.account_source == 'local' and user.password_change_required:
        path = request.url.path
        allowed = path in ('/api/v1/auth/me', '/api/v1/auth/logout', '/api/v1/auth/password')
        if mfa_pending and path.startswith(('/api/v1/auth/mfa/', '/api/v1/auth/passkeys/')):
            allowed = True
        if not allowed:
            raise HTTPException(403, 'Cambio password obbligatorio prima di accedere alle PEC')
    if request.method in UNSAFE_METHODS:
        csrf = request.headers.get('X-CSRF-Token', '')
        if not csrf or not secrets.compare_digest(token_hash(csrf), session.csrf_hash):
            raise HTTPException(403, 'Token CSRF non valido')
    from app.services.installation import check_request
    check_request(db,user,request.url.path,request.method)
    request.state.session = session
    # Resolve the effective identity only after validating the real session and CSRF.
    from app.services.impersonation import effective_identity
    user = effective_identity(db, request, session, user)
    request.state.user = user
    return user


def only_admin(user: User = Depends(current_user)) -> User:
    if user.role != 'admin':
        raise HTTPException(403, 'Amministratore richiesto')
    return user


def mailbox_permissions(db: OrmSession, user: User, box: Mailbox) -> tuple[bool, bool, bool]:
    if not user.active or user.admin_disabled:
        return False, False, False
    if user.role == 'admin':
        return True, True, True
    if not box.active:
        return False, False, False
    from app.services.installation import mode,private_scope
    if mode(db)=='private':
        allowed=bool(db.scalar(private_scope(user).where(MailboxGrant.mailbox_id==box.id)))
        return allowed,allowed and user.role != 'readonly',False
    grant = db.scalar(select(MailboxGrant).where(MailboxGrant.user_id == user.id, MailboxGrant.mailbox_id == box.id))
    group_grants = list(db.scalars(select(GroupMailboxGrant).join(
        GroupMember, GroupMember.group_id == GroupMailboxGrant.group_id).join(
        AccessGroup, AccessGroup.id == GroupMember.group_id).where(
        GroupMember.user_id == user.id, AccessGroup.active.is_(True),
        GroupMailboxGrant.mailbox_id == box.id)))
    all_grants = ([grant] if grant else []) + group_grants
    read = any(g.can_read or g.can_manage for g in all_grants)
    send = any(g.can_send or g.can_manage for g in all_grants) and not any(g.can_reply_only for g in all_grants)
    manage = any(g.can_manage for g in all_grants)
    # Legacy global 'readonly' remains restrictive for existing identities.
    if user.role == 'readonly':
        send = manage = False
    return read, send, manage


def extra_permission(db: OrmSession, user: User, box: Mailbox, capability: str) -> bool:
    """Independent download/workflow rights; NULL means legacy inheritance.
    A grant may allow a capability only on mailboxes it grants read access to.
    Union active group and direct rights; readonly remains a global write ceiling.
    """
    if capability not in ('download','workflow') or not user.active or user.admin_disabled:
        return False
    if not box.active:return False
    if user.role == 'admin':return True
    from app.services.installation import mode
    if capability=='workflow' and user.role=='readonly':return False
    if mode(db)=='private':return mailbox_permissions(db,user,box)[0]
    grants=list(db.scalars(select(MailboxGrant).where(MailboxGrant.user_id==user.id,MailboxGrant.mailbox_id==box.id)))
    grants+=list(db.scalars(select(GroupMailboxGrant).join(GroupMember,GroupMember.group_id==GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),GroupMailboxGrant.mailbox_id==box.id)))
    for grant in grants:
        if not (grant.can_read or grant.can_manage):continue
        value=getattr(grant,'can_'+capability)
        if value is None:value=True if capability=='download' else bool(grant.can_send or grant.can_manage)
        if value:return True
    # Legacy grants could split read and send across different principals.
    # Retain that behaviour only when every participating grant uses legacy inheritance.
    if grants and all(getattr(g,'can_'+capability) is None for g in grants):
        read,send,manage=mailbox_permissions(db,user,box)
        return bool(read and (capability=='download' or send or manage))
    return False


def may_bulk_send(db: OrmSession, user: User, box: Mailbox) -> bool:
    """Distinct campaign privilege; mailbox manage never implies it for operators."""
    if not user.active or user.admin_disabled or user.role == 'readonly' or not box.active:
        return False
    from app.services.installation import mode
    if mode(db)=='private':return False
    if user.role == 'admin':
        return True
    if not mailbox_permissions(db, user, box)[1]:
        return False
    direct = db.scalar(select(MailboxGrant.id).where(
        MailboxGrant.user_id == user.id, MailboxGrant.mailbox_id == box.id,
        MailboxGrant.can_bulk_send.is_(True)))
    if direct:
        return True
    grouped = db.scalar(select(GroupMailboxGrant.id).join(
        GroupMember, GroupMember.group_id == GroupMailboxGrant.group_id).join(
        AccessGroup, AccessGroup.id == GroupMember.group_id).where(
        GroupMember.user_id == user.id, AccessGroup.active.is_(True),
        GroupMailboxGrant.mailbox_id == box.id, GroupMailboxGrant.can_bulk_send.is_(True)))
    return bool(grouped)


def need_bulk_send(db: OrmSession, user: User, box_id: str) -> Mailbox:
    box = db.get(Mailbox, box_id)
    if not box:
        raise HTTPException(404, 'Casella non trovata')
    if not may_bulk_send(db, user, box):
        raise HTTPException(403, 'Permesso invii massivi non disponibile per questa casella')
    return box


def need_mailbox(db: OrmSession, user: User, box_id: str, capability: str = 'read') -> Mailbox:
    box = db.get(Mailbox, box_id)
    if not box:
        raise HTTPException(404, 'Casella non trovata')
    if not box.active and (user.role != 'admin' or capability != 'manage'):
        raise HTTPException(403, 'Casella PEC disabilitata')
    allowed = dict(zip(('read', 'send', 'manage'), mailbox_permissions(db, user, box)))
    if not allowed.get(capability, False):
        raise HTTPException(403, 'Accesso alla casella non consentito')
    return box



def effective_grants(db,user,box):
    grants=list(db.scalars(select(MailboxGrant).where(MailboxGrant.user_id==user.id,MailboxGrant.mailbox_id==box.id)))
    grants+=list(db.scalars(select(GroupMailboxGrant).join(GroupMember,GroupMember.group_id==GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),GroupMailboxGrant.mailbox_id==box.id)))
    return grants


def reply_only(db,user,box):
    return bool(user.role not in ('admin','readonly') and user.active and not user.admin_disabled and box.active
                and any(g.can_reply_only and (g.can_read or g.can_manage) for g in effective_grants(db,user,box)))


def may_reply(db,user,box):
    read,send,_=mailbox_permissions(db,user,box)
    return bool(box.active and read and (send or reply_only(db,user,box)))


def may_claim_unassigned(db,user,box):
    return bool(box.active and box.mode=='controlled' and user.role not in ('admin','readonly') and user.active and not user.admin_disabled
                and any(g.can_claim_unassigned and (g.can_read or g.can_manage) for g in effective_grants(db,user,box)))


def may_bcc(db,user,box):
    # Explicit deny wins, even for administrator/API-token sends on a restricted box.
    if not box.allow_bcc or not user.allow_bcc:return False
    return not bool(db.scalar(select(AccessGroup.id).join(GroupMember,GroupMember.group_id==AccessGroup.id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),AccessGroup.allow_bcc.is_(False)).limit(1)))


def reject_conflicting_grants(db, *, user_ids=None, mailbox_ids=None):
    """Reject new ambiguous manual configurations; LDAP runtime remains deny-first.
    SQL union of direct/group grant bits, no enumeration of messages.
    """
    from sqlalchemy import union_all, func, case, or_, and_
    db.flush()
    direct=select(MailboxGrant.user_id.label('uid'),MailboxGrant.mailbox_id.label('mid'),MailboxGrant.can_reply_only.label('limited'),or_(MailboxGrant.can_send,MailboxGrant.can_manage).label('full'))
    grouped=select(GroupMember.user_id.label('uid'),GroupMailboxGrant.mailbox_id.label('mid'),GroupMailboxGrant.can_reply_only.label('limited'),or_(GroupMailboxGrant.can_send,GroupMailboxGrant.can_manage).label('full')).join(GroupMember,GroupMember.group_id==GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(AccessGroup.active.is_(True))
    scope=union_all(direct,grouped).subquery()
    query=select(scope.c.uid,scope.c.mid).join(User,User.id==scope.c.uid).where(User.role.not_in(('admin','readonly')),User.active.is_(True),User.admin_disabled.is_(False))
    if user_ids is not None:query=query.where(scope.c.uid.in_(user_ids))
    if mailbox_ids is not None:query=query.where(scope.c.mid.in_(mailbox_ids))
    query=query.group_by(scope.c.uid,scope.c.mid).having(func.max(case((scope.c.limited,1),else_=0))==1,func.max(case((scope.c.full,1),else_=0))==1).limit(1)
    if db.execute(query).first():raise HTTPException(409,'Permessi incompatibili tra utente e gruppi: invio completo e sola risposta')
