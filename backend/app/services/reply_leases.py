"""Reply authorization and PostgreSQL-serialized response leases.
The original message row is the serialization point. SQLite is for tests only.
A lease never gives mailbox or message access. No SMTP replay on expiry.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from fastapi import HTTPException
from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select
from app.models import Message, MessageReplyLease, Mailbox, PecReceipt, Session, User
from app.dependencies import mailbox_permissions, may_reply, reply_only, may_claim_unassigned, may_bcc
from app.services.auditing import audit
from app.services.storage import resolve_eml
from app.services.mime import _is_transport, _nested_original
from app.config import get_settings

TTL = 120
INFLIGHT_GRACE = 900

def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

def now(): return datetime.now(timezone.utc)

def locked_message(db, message_id):
    row=db.scalar(select(Message).where(Message.id==message_id).with_for_update().execution_options(populate_existing=True))
    if not row:raise HTTPException(404,'Messaggio non trovato')
    return row

def session_for(db, request, user):
    session=getattr(getattr(request,'state',None),'session',None)
    sid=getattr(session,'id',None)
    row=db.get(Session,sid,populate_existing=True) if isinstance(sid,str) else None
    if not row or row.user_id!=user.id or row.mfa_pending or utc(row.expires_at)<=now():
        raise HTTPException(401,'Sessione scaduta')
    return row

def active_lease(db, lease):
    if not lease:return False
    if lease.sending:return True
    if utc(lease.expires_at)<=now():return False
    session=db.get(Session,lease.session_id)
    owner=db.get(User,lease.user_id)
    return bool(session and owner and owner.active and not owner.admin_disabled and session.user_id==lease.user_id and not session.mfa_pending and utc(session.expires_at)>now())

def metadata(db,messages):
    """Only visible, paginated messages; bulk load owners and sessions."""
    ids=[m.id for m in messages if m.direction in ('inbound', 'outbound')]
    if not ids:return {}
    leases=list(db.scalars(select(MessageReplyLease).where(MessageReplyLease.message_id.in_(ids))))
    if not leases:return {}
    sessions={s.id:s for s in db.scalars(select(Session).where(Session.id.in_({r.session_id for r in leases})))}
    users={u.id:u for u in db.scalars(select(User).where(User.id.in_({r.user_id for r in leases})))}
    result={}; stamp=now()
    for lease in leases:
        sess=sessions.get(lease.session_id); owner=users.get(lease.user_id)
        if not owner:continue
        if lease.sending or (utc(lease.expires_at)>stamp and sess and sess.user_id==owner.id and not sess.mfa_pending and utc(sess.expires_at)>stamp and owner.active and not owner.admin_disabled):
            result[lease.message_id]={'user_id':owner.id,'name':(owner.first_name+' '+owner.last_name).strip() or owner.username,'sending':lease.sending}
    return result

def original_details(message, *, allow_legacy=False,mailbox_address=None):
    """Read stored MIME, verify existing digest; never trust client-supplied sender.

    Full-send users may reply to pre-hash historical EML. This is not an
    integrity attestation and never enables a reply-only grant.
    """
    if not message.eml_sha256 and not allow_legacy:
        raise HTTPException(409,'Verifica mittente non disponibile: manca l’hash EML storico')
    try:
        path=resolve_eml(message.raw_path)
        limit=get_settings().max_message_bytes
        with path.open('rb') as handle:raw=handle.read(limit+1)
        if len(raw)>limit:raise ValueError()
        if message.eml_sha256 and hashlib.sha256(raw).hexdigest()!=message.eml_sha256:raise ValueError()
        from app.services.mime_exact import parse_exact
        parsed=parse_exact(raw)
        nested=_nested_original(parsed)
        if _is_transport(parsed) and nested is None:raise ValueError()
        original=nested if nested is not None else parsed
        headers=original.get_all('From',[])
        if len(headers)!=1:raise ValueError()
        header=headers[0]
        if header.defects or len(header.addresses)!=1:raise ValueError()
        sender=str(TypeAdapter(EmailStr).validate_python(header.addresses[0].addr_spec))
        if message.direction == 'outbound':
            candidates = (address.addr_spec for field in ('To', 'Cc')
                          for recipient in original.get_all(field, []) if not recipient.defects
                          for address in recipient.addresses)
            sender = next((address for address in candidates
                           if address.casefold() != (mailbox_address or sender).casefold()), None)
            if sender is None:
                raise ValueError()
            sender = str(TypeAdapter(EmailStr).validate_python(sender))
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):
        raise HTTPException(409,'Mittente originale non verificabile') from None
    from app.services.threading import identifiers
    ref_headers=original.get_all('Message-ID',[])
    refs=identifiers(ref_headers[0]) if len(ref_headers)==1 else []
    ref=refs[0] if len(refs)==1 else None
    if not ref:raise HTTPException(409,'Identificativo originale non verificabile')
    return sender,ref


def authorize_origin(db,user,box,message_id,*,lock=True):
    from app.routes.messages import permitted
    msg=locked_message(db,message_id) if lock else db.get(Message,message_id)
    if not msg or msg.mailbox_id!=box.id or msg.direction not in ('inbound', 'outbound') or db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id==msg.id)):
        raise HTTPException(403,'Risposta non autorizzata per questo messaggio')
    permitted(db,user,msg)
    allowed = mailbox_permissions(db, user, box)[1] if msg.direction == 'outbound' else may_reply(db,user,box)
    if not allowed:raise HTTPException(403,'Risposta non autorizzata per questo messaggio')
    return msg

def acquire(db,user,request,message_id):
    msg=locked_message(db,message_id);box=db.get(Mailbox,msg.mailbox_id)
    if not box:raise HTTPException(404,'Casella non trovata')
    authorize_origin(db,user,box,msg.id)
    sender,ref=original_details(msg,allow_legacy=mailbox_permissions(db,user,box)[1] and not reply_only(db,user,box), mailbox_address=box.email_address)
    sess=session_for(db,request,user)
    existing=db.get(MessageReplyLease,msg.id,populate_existing=True)
    if active_lease(db,existing):raise HTTPException(409,'Un operatore sta già rispondendo a questa PEC')
    # Auto-claim only if explicitly authorized to read unassigned work.
    from app.services.assignments import assigned_principals,replace_assignments
    before=assigned_principals(db,msg)
    if not before['user_ids'] and not before['group_ids'] and msg.workflow_state=='unmanaged' and may_claim_unassigned(db,user,box):
        replace_assignments(db,box,msg,user_ids=[user.id],group_ids=[])
        audit(db,'message.claimed',user,request=request,mailbox_id=box.id,message_id=msg.id)
    token=secrets.token_urlsafe(32)
    if not existing:existing=MessageReplyLease(message_id=msg.id);db.add(existing)
    existing.user_id=user.id;existing.session_id=sess.id;existing.token_hash=hashlib.sha256(token.encode()).hexdigest();existing.sending=False
    existing.expires_at=min(now()+timedelta(seconds=TTL),utc(sess.expires_at))
    audit(db,'message.reply_locked',user,request=request,mailbox_id=box.id,message_id=msg.id)
    db.commit()
    return {'token':token,'sender':sender,'reference':ref,'ttl':TTL,'integrity_verified':bool(msg.eml_sha256)}

def owns(db, lease, user, request, token):
    if not token or not lease or not isinstance(token,str):return False
    session=session_for(db,request,user)
    return bool(lease.user_id==user.id and lease.session_id==session.id and secrets.compare_digest(lease.token_hash,hashlib.sha256(token.encode()).hexdigest()))

def renew(db,user,request,message_id,token):
    msg=locked_message(db,message_id);box=db.get(Mailbox,msg.mailbox_id);authorize_origin(db,user,box,msg.id)
    lease=db.get(MessageReplyLease,msg.id,populate_existing=True)
    if not owns(db,lease,user,request,token) or lease.sending or not active_lease(db,lease):raise HTTPException(409,'Blocco risposta non più valido')
    lease.expires_at=min(now()+timedelta(seconds=TTL),utc(session_for(db,request,user).expires_at));db.commit()
    return {'ok':True}

def release(db,user,request,message_id,token,*,force=False):
    if force and user.role!='admin':raise HTTPException(403,'Amministratore richiesto')
    msg=locked_message(db,message_id);lease=db.get(MessageReplyLease,msg.id,populate_existing=True)
    if not lease:return {'ok':True}
    if force:
        if user.role!='admin':raise HTTPException(403,'Amministratore richiesto')
        if lease.sending and utc(lease.expires_at)>now():raise HTTPException(409,'Invio in corso: attendere la verifica SMTP')
    elif not owns(db,lease,user,request,token) or lease.sending:
        raise HTTPException(409,'Blocco risposta non più valido')
    db.delete(lease);audit(db,'message.reply_force_unlocked' if force else 'message.reply_unlocked',user,request=request,mailbox_id=msg.mailbox_id,message_id=msg.id);db.commit()
    return {'ok':True}

def claim(db,user,request,message_id):
    msg=locked_message(db,message_id);box=db.get(Mailbox,msg.mailbox_id)
    if not box or not may_claim_unassigned(db,user,box) or msg.direction!='inbound' or msg.workflow_state!='unmanaged':raise HTTPException(403,'Presa in carico non autorizzata')
    from app.services.assignments import assigned_principals,replace_assignments
    prior=assigned_principals(db,msg)
    if prior['user_ids'] or prior['group_ids'] or active_lease(db,db.get(MessageReplyLease,msg.id,populate_existing=True)):raise HTTPException(409,'PEC già assegnata o bloccata')
    replace_assignments(db,box,msg,user_ids=[user.id],group_ids=[])
    audit(db,'message.claimed',user,request=request,mailbox_id=box.id,message_id=msg.id);db.commit()
    return {'ok':True}

def authorize_send(db,box,user,request,to,cc,bcc,in_reply_to,reply_message_id,reply_token):
    """Central check used by direct, draft, bulk and integration SMTP paths."""
    if bcc and not may_bcc(db,user,box):raise HTTPException(403,'CCN non consentito')
    full=mailbox_permissions(db,user,box)[1]
    limited=reply_only(db,user,box)
    if not box.active or not (full or limited):raise HTTPException(403,'Invio PEC non autorizzato')
    if not reply_message_id:
        if limited or (box.mode=='controlled' and in_reply_to):raise HTTPException(403,'Selezionare una PEC visibile a cui rispondere')
        return in_reply_to,None
    original=authorize_origin(db,user,box,reply_message_id)
    sender,reference=original_details(original,allow_legacy=full and not limited, mailbox_address=box.email_address)
    if limited and [str(a).casefold() for a in to]!=[sender.casefold()]:raise HTTPException(403,'Il mittente originale deve essere l’unico destinatario A')
    # Ensure the original remains in To for all replies, not just UI.
    if limited and not to:raise HTTPException(403,'Il mittente originale deve essere l’unico destinatario A')
    lease=db.get(MessageReplyLease,original.id,populate_existing=True)
    if not owns(db,lease,user,request,reply_token) or lease.sending or not active_lease(db,lease):raise HTTPException(409,'Blocco risposta non più valido')
    return reference,lease

def begin_send(lease):
    if lease:
        lease.sending=True;lease.expires_at=now()+timedelta(seconds=INFLIGHT_GRACE)

def finish_send(db,lease_id,token):
    if not lease_id:return
    locked_message(db,lease_id)
    lease=db.get(MessageReplyLease,lease_id,populate_existing=True)
    if lease and token and secrets.compare_digest(lease.token_hash,hashlib.sha256(token.encode()).hexdigest()):db.delete(lease)
