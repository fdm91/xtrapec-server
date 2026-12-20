"""Persistent drafts with bounded files, isolated to their owner."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy import select, update, func, Text, or_
from sqlalchemy.orm import Session as OrmSession
from app.database import get_db
from app.dependencies import current_user, need_mailbox, mailbox_permissions,may_reply
from app.models import Draft, DraftAttachment, User, Mailbox, Message, uuidstr
from app.schemas import DraftIn, AttachmentIn
from app.services.auditing import audit
from app.services.outgoing import decode_attachment, send_outbound, MAX_ATTACHMENTS_TOTAL, MAX_FILES
from app.services.storage import resolve_eml, store_draft_file

router = APIRouter(prefix='/drafts', tags=['Drafts'])


def out(db, draft,user=None):
    from app.models import AccessGroup,Mailbox
    from app.services.draft_sharing import can_edit
    from app.services.installation import mode
    shared_group_id = None if mode(db) == 'private' else draft.shared_group_id
    group=db.get(AccessGroup,shared_group_id) if shared_group_id else None
    files = list(db.scalars(select(DraftAttachment).where(DraftAttachment.draft_id == draft.id)))
    return {'id': draft.id, 'owner_id': draft.owner_id, 'mailbox_id': draft.mailbox_id,
            'to': draft.recipients, 'cc': draft.cc, 'bcc': draft.bcc,
            'subject': draft.subject, 'body': draft.body_text, 'body_html':draft.body_html,'forward_message_id':draft.forward_message_id,'in_reply_to': draft.in_reply_to,
            'status': draft.status, 'updated_at': draft.updated_at,'reply_message_id':draft.reply_message_id,'reply_mode':draft.reply_mode,'signature_id':draft.signature_id,'shared_group_id':shared_group_id,'shared_group_name':group.name if group else None,
            'can_edit':bool(user and can_edit(db,user,db.get(Mailbox,draft.mailbox_id),draft)), 'can_delete':bool(user and draft.owner_id==user.id),
            'attachments': [{'id': x.id, 'filename': x.filename, 'content_type': x.content_type,
                             'size_bytes': x.size_bytes} for x in files]}


def owned(db, draft_id, user):
    from app.models import Mailbox,Message
    from app.routes.messages import permitted
    from app.services.draft_sharing import check_share
    draft = db.get(Draft, draft_id)
    if not draft:raise HTTPException(404,'Bozza non trovata')
    from app.services.installation import mode
    if mode(db) == 'private' and draft.owner_id != user.id:
        raise HTTPException(404,'Bozza non trovata')
    msg=db.get(Message,draft.reply_message_id) if draft.reply_message_id else None
    try:
        if draft.owner_id!=user.id and (not draft.shared_group_id or not msg):
            raise HTTPException(404,'Bozza non trovata')
        box=need_mailbox(db,user,draft.mailbox_id,'read' if draft.reply_message_id else 'send')
        if draft.owner_id!=user.id:
            check_share(db,user,box,msg,draft.shared_group_id)
        if draft.forward_message_id:
            from app.services.assignments import validate_forward
            validate_forward(db,user,box,draft.forward_message_id,draft.reply_message_id)
        if draft.reply_message_id:
            if not msg or msg.mailbox_id!=box.id:raise HTTPException(403,'Bozza non disponibile')
            permitted(db,user,msg)
    except HTTPException:
        if draft.owner_id!=user.id:raise HTTPException(404,'Bozza non trovata') from None
        raise
    return draft


def _draft_revision(draft):
    timestamp = draft.updated_at
    if timestamp is not None and timestamp.tzinfo is None:
        # SQLite development fixtures return naive UTC; PostgreSQL is aware.
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return (draft.status, draft.owner_id, draft.mailbox_id, draft.reply_message_id,
            draft.forward_message_id, draft.shared_group_id, timestamp)


def _lock_draft_for_mutation(db, draft, user):
    # All writers take the origin/lease lock first (if any), then the draft
    # row. Refresh under lock to reject concurrent edits, sharing changes,
    # attachment changes, deletes or a competing send before any side effect.
    revision = _draft_revision(draft)
    current = db.scalar(select(Draft).where(Draft.id == draft.id)
                        .with_for_update().execution_options(populate_existing=True))
    if current is None or current.status != 'draft' or _draft_revision(current) != revision:
        raise HTTPException(409, 'Bozza non disponibile')
    return owned(db, current.id, user)


@router.get('/share-groups/{message_id}')
def draft_share_groups(message_id:str,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.models import Message,Mailbox
    from app.services.reply_leases import authorize_origin
    from app.services.draft_sharing import eligible_groups
    msg=db.get(Message,message_id)
    if not msg:raise HTTPException(404,'Messaggio non trovato')
    box=need_mailbox(db,user,msg.mailbox_id)
    authorize_origin(db,user,box,msg.id,lock=False)
    return [{'id':g.id,'name':g.name} for g in eligible_groups(db,user,box,msg)]


@router.get('')
def list_drafts(paginated: bool = False, offset: int = Query(default=0, ge=0),
                limit: int = Query(default=25, ge=1, le=250),
                mailbox_id: str | None = None, q: str | None = None,
                attachments: str | None = None,
                user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.routes.messages import _visibility_query
    from app.models import AccessGroup,GroupMember,GroupMailboxGrant,Message,MessageGroupAssignee
    from sqlalchemy import and_
    boxes=list(db.scalars(select(Mailbox).where(Mailbox.active.is_(True))))
    full_ids=[b.id for b in boxes if mailbox_permissions(db,user,b)[1]]
    read_ids=[b.id for b in boxes if mailbox_permissions(db,user,b)[0]]
    visible=_visibility_query(db,user).with_only_columns(Message.id)
    group_scope=select(GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMailboxGrant.group_id).join(GroupMember,GroupMember.group_id==AccessGroup.id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),GroupMailboxGrant.mailbox_id==Draft.mailbox_id,or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)),or_(Draft.mailbox_id.in_(select(Mailbox.id).where(Mailbox.mode=='shared')),GroupMailboxGrant.can_manage.is_(True),GroupMailboxGrant.group_id.in_(select(MessageGroupAssignee.group_id).where(MessageGroupAssignee.message_id==Draft.reply_message_id).correlate(Draft)))).correlate(Draft)
    query=select(Draft).where(Draft.status=='draft',or_(
        and_(Draft.owner_id==user.id,Draft.reply_message_id.is_(None),Draft.mailbox_id.in_(full_ids),or_(Draft.forward_message_id.is_(None),Draft.forward_message_id.in_(visible))),
        and_(Draft.reply_message_id.in_(visible),Draft.mailbox_id.in_(read_ids),or_(Draft.owner_id==user.id,Draft.shared_group_id.in_(group_scope)))))
    from app.services.installation import mode
    if mode(db) == 'private':
        query = query.where(Draft.owner_id == user.id)
    if mailbox_id:
        query = query.where(Draft.mailbox_id == mailbox_id)
    if attachments == 'with':
        query = query.where(Draft.id.in_(select(DraftAttachment.draft_id)))
    elif attachments == 'without':
        query = query.where(~Draft.id.in_(select(DraftAttachment.draft_id)))
    elif attachments:
        raise HTTPException(422, 'Filtro allegati non valido')
    if q and q.strip():
        from app.services.search import bounded_matches,contains
        query=query.where(bounded_matches(db,query,Draft,[Draft.subject,Draft.recipients],lambda a,b:contains(a,q[:150]) or contains(b,q[:150])))
    if not paginated:
        return [out(db, row,user) for row in db.scalars(query.order_by(Draft.updated_at.desc()).limit(200))]
    count = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Draft.updated_at.desc()).offset(min(offset,100000)).limit(limit))
    return {'total': count, 'items': [out(db, row,user) for row in rows]}


@router.get('/{draft_id}')
def get_draft(draft_id: str, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    return out(db, owned(db, draft_id, user),user)


def fill(draft, payload):
    draft.recipients = [str(x) for x in payload.to]
    draft.cc = [str(x) for x in payload.cc]
    draft.bcc = [str(x) for x in payload.bcc]
    draft.subject = payload.subject
    from app.services.signatures import normalize_body
    draft.body_text,draft.body_html = normalize_body(payload.body,payload.body_html)
    draft.forward_message_id=payload.forward_message_id
    draft.in_reply_to = payload.in_reply_to
    if not payload.reply_message_id or 'reply_mode' in payload.model_fields_set or draft.reply_message_id != payload.reply_message_id:
        draft.reply_mode = payload.reply_mode
    draft.reply_message_id = payload.reply_message_id
    draft.signature_id=payload.signature_id
    draft.shared_group_id=payload.shared_group_id
    draft.updated_at = datetime.now(timezone.utc)


@router.post('', status_code=201)
def create_draft(data: DraftIn, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    box=need_mailbox(db,user,data.mailbox_id,'read' if data.reply_message_id else 'send')
    from app.services.reply_leases import authorize_send
    reference,_=authorize_send(db,box,user,request,data.to,data.cc,data.bcc,data.in_reply_to,data.reply_message_id,data.reply_token)
    from app.services.signatures import selected_signature
    selected_signature(db,user,box,data.signature_id)
    from app.services.assignments import validate_forward
    validate_forward(db,user,box,data.forward_message_id,data.reply_message_id)
    from app.models import Message
    from app.services.draft_sharing import check_share
    check_share(db,user,box,db.get(Message,data.reply_message_id) if data.reply_message_id else None,data.shared_group_id)
    data.in_reply_to=reference
    if data.client_draft_id:
        # Serialize retry of a client-generated ID, scoped to the authenticated owner.
        db.scalar(select(User).where(User.id==user.id).with_for_update())
        prior=db.get(Draft,str(data.client_draft_id))
        if prior:
            if prior.owner_id!=user.id or prior.status!='draft' or prior.mailbox_id!=data.mailbox_id or prior.reply_message_id!=data.reply_message_id or prior.forward_message_id!=data.forward_message_id:raise HTTPException(409,'Bozza non disponibile')
            return out(db,prior,user)
    row = Draft(mailbox_id=data.mailbox_id, owner_id=user.id, **({'id':str(data.client_draft_id)} if data.client_draft_id else {}))
    fill(row, data)
    db.add(row)
    db.flush()
    audit(db, 'draft.created', user, request=request, mailbox_id=row.mailbox_id,
          details={'draft_id': row.id})
    db.commit()
    return out(db, row,user)


@router.put('/{draft_id}')
def update_draft(draft_id: str, data: DraftIn, request: Request,
                 user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    row = owned(db, draft_id, user)
    if row.status != 'draft':
        raise HTTPException(409, 'Bozza gia in invio o inviata')
    if row.owner_id!=user.id and row.shared_group_id!=data.shared_group_id:raise HTTPException(403,'Solo il proprietario può cambiare la condivisione')
    if row.reply_message_id and (row.reply_message_id!=data.reply_message_id or row.mailbox_id!=data.mailbox_id):raise HTTPException(409,'Origine della risposta non modificabile')
    if row.forward_message_id!=data.forward_message_id:raise HTTPException(409,'Origine dell’inoltro non modificabile')
    box=need_mailbox(db,user,data.mailbox_id,'read' if data.reply_message_id else 'send')
    from app.services.reply_leases import authorize_send
    reference,_=authorize_send(db,box,user,request,data.to,data.cc,data.bcc,data.in_reply_to,data.reply_message_id,data.reply_token)
    from app.services.signatures import selected_signature
    selected_signature(db,user,box,data.signature_id)
    from app.services.assignments import validate_forward
    validate_forward(db,user,box,data.forward_message_id,data.reply_message_id)
    from app.models import Message
    from app.services.draft_sharing import check_share
    check_share(db,user,box,db.get(Message,data.reply_message_id) if data.reply_message_id else None,data.shared_group_id)
    row = _lock_draft_for_mutation(db, row, user)
    if row.owner_id!=user.id and row.shared_group_id!=data.shared_group_id:raise HTTPException(403,'Solo il proprietario può cambiare la condivisione')
    if row.reply_message_id and (row.reply_message_id!=data.reply_message_id or row.mailbox_id!=data.mailbox_id):raise HTTPException(409,'Origine della risposta non modificabile')
    if row.forward_message_id!=data.forward_message_id:raise HTTPException(409,'Origine dell’inoltro non modificabile')
    data.in_reply_to=reference
    row.mailbox_id = data.mailbox_id
    fill(row, data)
    audit(db, 'draft.updated', user, request=request, mailbox_id=row.mailbox_id,
          details={'draft_id': row.id})
    db.commit()
    return out(db, row,user)


@router.post('/{draft_id}/attachments', status_code=201)
def add_attachment(draft_id: str, data: AttachmentIn, request: Request,
                   user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    row = owned(db, draft_id, user)
    from app.services.draft_sharing import require_attachment_edit
    require_attachment_edit(db,user,request,row)
    row = _lock_draft_for_mutation(db, row, user)
    files = list(db.scalars(select(DraftAttachment).where(DraftAttachment.draft_id == draft_id)))
    filename, media_type, content = decode_attachment(data)
    from app.services.antivirus import require_clean
    require_clean(content)
    if data.client_digest:
        import hashlib
        for existing in files:
            if existing.filename==filename and existing.content_type==media_type and existing.size_bytes==len(content):
                if hashlib.sha256(resolve_eml(existing.stored_path).read_bytes()).digest()==hashlib.sha256(content).digest():
                    return {'id':existing.id,'filename':existing.filename,'size_bytes':existing.size_bytes}
    if len(files) >= MAX_FILES or sum(x.size_bytes for x in files) + len(content) > MAX_ATTACHMENTS_TOTAL:
        raise HTTPException(413, 'Limite di 5 allegati / 100 MB')
    attachment_id = uuidstr()
    path = store_draft_file(draft_id, attachment_id, content)
    item = DraftAttachment(id=attachment_id, draft_id=draft_id, filename=filename,
                           content_type=media_type, size_bytes=len(content), stored_path=path)
    db.add(item)
    row.updated_at = datetime.now(timezone.utc)
    audit(db, 'draft.attachment_added', user, request=request, mailbox_id=row.mailbox_id,
          details={'draft_id': draft_id, 'filename': filename, 'size_bytes': len(content)})
    db.commit()
    return {'id': item.id, 'filename': item.filename, 'size_bytes': item.size_bytes}


@router.delete('/{draft_id}/attachments/{attachment_id}')
def remove_attachment(draft_id: str, attachment_id: str, request: Request,
                      user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    draft = owned(db, draft_id, user)
    from app.services.draft_sharing import require_attachment_edit
    require_attachment_edit(db,user,request,draft)
    draft = _lock_draft_for_mutation(db, draft, user)
    item = db.get(DraftAttachment, attachment_id)
    if not item or item.draft_id != draft_id:
        raise HTTPException(404, 'Allegato non trovato')
    path = item.stored_path
    db.delete(item)
    draft.updated_at = datetime.now(timezone.utc)
    audit(db, 'draft.attachment_deleted', user, request=request, mailbox_id=draft.mailbox_id,
          details={'draft_id': draft_id, 'attachment_id': attachment_id})
    db.commit()
    try:
        resolve_eml(path).unlink(missing_ok=True)
    except FileNotFoundError:
        pass
    return {'ok': True}


@router.delete('/{draft_id}')
def delete_draft(draft_id: str, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    draft = owned(db, draft_id, user)
    if draft.owner_id!=user.id:raise HTTPException(403,'Solo il proprietario può eliminare la bozza')
    if draft.reply_message_id:
        from app.services.reply_leases import locked_message,active_lease
        from app.models import MessageReplyLease
        locked_message(db,draft.reply_message_id)
        if active_lease(db,db.get(MessageReplyLease,draft.reply_message_id,populate_existing=True)):raise HTTPException(409,'PEC già assegnata o bloccata')
    draft = _lock_draft_for_mutation(db, draft, user)
    files = list(db.scalars(select(DraftAttachment).where(DraftAttachment.draft_id == draft_id)))
    # ORM bulk delete because SQLite test databases may have FK pragma off.
    for item in files:
        db.delete(item)
    db.delete(draft)
    audit(db, 'draft.deleted', user, request=request, mailbox_id=draft.mailbox_id,
          details={'draft_id': draft_id})
    db.commit()
    for item in files:
        try:
            resolve_eml(item.stored_path).unlink(missing_ok=True)
        except FileNotFoundError:
            pass
    return {'ok': True}


from pydantic import BaseModel,Field
class DraftSendIn(BaseModel):
    reply_token:str|None=Field(default=None,max_length=128)

@router.post('/{draft_id}/send', status_code=201)
def send_draft(draft_id: str, request: Request, user: User = Depends(current_user),
               db: OrmSession = Depends(get_db),data:DraftSendIn|None=None):
    draft = owned(db, draft_id, user)
    box = need_mailbox(db, user, draft.mailbox_id, 'read' if draft.reply_message_id else 'send')
    from app.services.reply_leases import authorize_send
    reply_token=data.reply_token if data else None
    reference,_=authorize_send(db,box,user,request,draft.recipients,draft.cc,draft.bcc,draft.in_reply_to,draft.reply_message_id,reply_token)
    if not box.active:
        raise HTTPException(409, 'Casella disattivata')
    draft = _lock_draft_for_mutation(db, draft, user)
    files_db = list(db.scalars(select(DraftAttachment).where(DraftAttachment.draft_id == draft_id)))
    files = [(f.filename, f.content_type, resolve_eml(f.stored_path).read_bytes()) for f in files_db]
    from app.services.signatures import selected_signature,rendered_body
    from app.services.assignments import validate_forward
    validate_forward(db,user,box,draft.forward_message_id,draft.reply_message_id)
    plain,html=rendered_body(draft.body_text,selected_signature(db,user,box,draft.signature_id),draft.body_html,user=user)
    # Validate before claiming the draft as sending; never retry automatically.
    from app.services.outgoing import build_message
    build_message(box.email_address, draft.recipients, draft.cc, draft.subject, plain,
                  draft.in_reply_to, files,html)
    claimed = db.execute(update(Draft).where(Draft.id == draft_id, Draft.status == 'draft')
                         .values(status='sending')).rowcount
    if not claimed:
        db.rollback()
        raise HTTPException(409, 'Bozza gia in elaborazione')
    db.commit()
    try:
        result = send_outbound(db, box, user, request, to=draft.recipients, cc=draft.cc,
                               bcc=draft.bcc, subject=draft.subject, body=draft.body_text,
                               in_reply_to=reference, files=files,reply_message_id=draft.reply_message_id,reply_token=reply_token,signature_id=draft.signature_id,body_html=draft.body_html,forward_message_id=draft.forward_message_id,reply_mode=draft.reply_mode)
    except Exception:
        # The sending claim was already committed. Roll back a failed DB
        # transaction before persisting the conservative uncertain outcome.
        db.rollback()
        draft.status = 'uncertain'
        db.commit()
        raise
    draft.status = 'sent'
    draft.updated_at = datetime.now(timezone.utc)
    audit(db, 'draft.sent', user, request=request, mailbox_id=box.id,
          details={'draft_id': draft.id, 'message_id': result['id']})
    db.commit()
    return result
