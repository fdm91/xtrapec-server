"""Mode is selected only once after strong authentication of the bootstrap owner.
Enterprise ACLs are retained unchanged. Private ownership uses a constrained direct grant,
never a message assignment or a configurable role. Unbound mailboxes are admin-only.
"""
from fastapi import HTTPException
from sqlalchemy import select,func
from app.models import InstallationMode, Mailbox, MailboxGrant, User, UserEmailPreference, MailboxEmailPreference


def mode(db):
    row=db.get(InstallationMode,1)
    # Existing test fixtures created directly with metadata have no seed row.
    # API/worker startup requires the row in real installations.
    if row is None and db.bind.dialect.name!='sqlite':raise HTTPException(503,'Modalità di installazione non disponibile')
    return row.mode if row else 'enterprise'


def locked_mode(db):
    row=db.scalar(select(InstallationMode).where(InstallationMode.id==1).with_for_update().execution_options(populate_existing=True))
    if not row:raise HTTPException(409,'Modalità di installazione non disponibile')
    return row


def require_enterprise(db):
    if mode(db)!='enterprise':raise HTTPException(403,'Funzione disponibile solo in modalità aziendale')


def bind_private(db, user_id, mailbox_id):
    if locked_mode(db).mode!='private':raise HTTPException(403,'Funzione disponibile solo in modalità privata')
    target=db.get(User,user_id);box=db.get(Mailbox,mailbox_id)
    if not target or target.account_source!='local' or not target.active or target.retired_at or not box or not box.active or box.mode!='shared':
        raise HTTPException(422,'Selezionare una casella personale attiva')
    if db.scalar(select(MailboxGrant.id).where(MailboxGrant.user_id==user_id)) or db.scalar(select(MailboxGrant.id).where(MailboxGrant.mailbox_id==mailbox_id)):
        raise HTTPException(409,'Utente o casella PEC già associati')
    db.add(MailboxGrant(user_id=user_id,mailbox_id=mailbox_id,private_binding=True,can_read=True,can_send=True,can_manage=False,can_bulk_send=False,can_reply_only=False,can_claim_unassigned=False,can_download=True,can_workflow=True))
    db.flush()


def private_scope(user):
    return select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,MailboxGrant.private_binding.is_(True))


def hidden_dashboard(user):
    return select(MailboxEmailPreference.mailbox_id).where(MailboxEmailPreference.user_id==user.id,MailboxEmailPreference.dashboard_visible.is_(False))


def push_allowed(db,user,box=None):
    pref=db.get(UserEmailPreference,user.id)
    if pref is not None and not pref.push_enabled:return False
    if box is not None:
        pref=db.get(MailboxEmailPreference,(user.id,box.id))
        if pref is not None and not (pref.push_enabled and pref.in_app_enabled):return False
    return bool(user.notify_new_mail)


def check_request(db,user,path,method):
    selected=mode(db)
    if selected=='pending':
        if not (path in ('/api/v1/auth/me','/api/v1/auth/logout','/api/v1/auth/password','/api/v1/installation') or path.startswith(('/api/v1/auth/mfa/','/api/v1/auth/passkeys/'))):
            raise HTTPException(403,'Completare la configurazione iniziale')
        return
    if selected!='private':return
    if user.account_source!='local' or (user.role=='admin' and not user.is_owner) or user.role not in ('admin','operator'):
        raise HTTPException(403,'Identità non disponibile in modalità privata')
    rel=path.removeprefix('/api/v1/').strip('/').split('/')
    first=rel[0]
    blocked=(first in ('access-groups','mailbox-roles','ldap','integrations','bulk-campaigns') or
             rel[:2] in (['auth','impersonation'],) or rel[:3]==['auth','policies','groups'] or
             (first=='users' and 'revoke-ldap-cache' in rel) or
             (first=='mailboxes' and any(s in ('grants','group-grants','assignable-principals','operators') for s in rel[1:])) or
             (first=='messages' and any(s in ('assign','assignments','claim','reject-assignment') for s in rel[1:])) or
             (first=='retirement' and rel[1:2]!=['user']) or
             (first=='composition' and len(rel)>2 and rel[1] in ('bcc','signatures') and rel[2]=='group') or
             (first=='contacts' and rel[1:2] in (['shared'],['shared-settings']) and method!='GET'))
    if blocked:raise HTTPException(403,'Funzione disponibile solo in modalità aziendale')
