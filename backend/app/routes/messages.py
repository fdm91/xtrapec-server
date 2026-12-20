from datetime import datetime, timezone
from uuid import UUID
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
import smtplib
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import EmailStr, BaseModel, Field, field_validator
from starlette.background import BackgroundTask
from sqlalchemy import Text, and_, or_, select, func, true, literal, union_all, tuple_
from sqlalchemy.orm import Session as OrmSession, defer
from app.database import get_db
from app.dependencies import current_user, only_admin, mailbox_permissions, need_mailbox, extra_permission, may_claim_unassigned
from app.models import Mailbox, MailboxGrant, GroupMailboxGrant, GroupMember, AccessGroup, Message, User, AuditEvent, Label, MessageLabel, PecReceipt, LabelMailbox, MessageAssignee, MessageGroupAssignee, MessageComment, MessageCommentRead
from app.schemas import AssignIn, AssignmentsIn, SendIn, StateIn, BatchActionIn, BulkDownloadIn
from app.serializers import message_out, current_message_outputs
from app.services.auditing import audit
from app.services.antivirus import verdict, require_access
from app.services.connections import smtp_connect
from app.services.mime import attachments, attachment_bytes, get_display_message
from app.services.storage import resolve_eml, store_eml

router = APIRouter(prefix='/messages', tags=['Messages'])


def permitted(db: OrmSession, user: User, msg: Message, capability='read') -> Mailbox:
    box = need_mailbox(db, user, msg.mailbox_id, capability)
    if not box.active: raise HTTPException(403, 'Casella PEC disabilitata')
    if capability == 'read' and box.mode == 'controlled':
        if not db.scalar(_visibility_query(db,user).with_only_columns(Message.id).where(Message.id==msg.id).limit(1)):
            raise HTTPException(403, 'Messaggio non assegnato')
    return box


def _visibility_query(db, user):
    """Canonical SQL scope for lists, counts, detail, threads and notifications.

    Keep outer read scope indexed by mailbox. For controlled receipts, authorize
    against the linked outbound message, not the receipt's own assignment.
    """
    from sqlalchemy.orm import aliased
    query=select(Message).where(Message.mailbox_id.in_(select(Mailbox.id).where(Mailbox.active.is_(True))))
    if not user.active or user.admin_disabled or user.retired_at is not None:return query.where(False)
    if user.role=='admin':return query
    from app.services.installation import mode,private_scope
    if mode(db)=='private':return query.where(Message.mailbox_id.in_(private_scope(user)))
    groups=select(GroupMember.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(
        GroupMember.user_id==user.id,AccessGroup.active.is_(True),AccessGroup.retired_at.is_(None))
    direct_read=select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,or_(MailboxGrant.can_read.is_(True),MailboxGrant.can_manage.is_(True)))
    group_read=select(GroupMailboxGrant.mailbox_id).where(GroupMailboxGrant.group_id.in_(groups),or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))
    direct_manage=select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,MailboxGrant.can_manage.is_(True))
    group_manage=select(GroupMailboxGrant.mailbox_id).where(GroupMailboxGrant.group_id.in_(groups),GroupMailboxGrant.can_manage.is_(True))
    manage=or_(Mailbox.id.in_(direct_manage),Mailbox.id.in_(group_manage)) if user.role!='readonly' else False
    def assigned_or_author(row):
        direct=select(MessageAssignee.id).where(MessageAssignee.message_id==row.id,MessageAssignee.user_id==user.id).correlate(row).exists()
        grouped=select(MessageGroupAssignee.id).join(GroupMailboxGrant,GroupMailboxGrant.group_id==MessageGroupAssignee.group_id).where(
            MessageGroupAssignee.message_id==row.id,MessageGroupAssignee.group_id.in_(groups),
            GroupMailboxGrant.mailbox_id==row.mailbox_id,or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True))).correlate(row).exists()
        return or_(row.created_by_id==user.id,row.assigned_to_user_id==user.id,direct,grouped)
    from app.services.assignments import unassigned_predicate
    claim_direct=select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id==user.id,MailboxGrant.can_read.is_(True),MailboxGrant.can_claim_unassigned.is_(True))
    claim_group=select(GroupMailboxGrant.mailbox_id).where(GroupMailboxGrant.group_id.in_(groups),GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_claim_unassigned.is_(True))
    claimable=and_(Message.direction=='inbound',Message.workflow_state=='unmanaged',unassigned_predicate(),or_(Mailbox.id.in_(claim_direct),Mailbox.id.in_(claim_group))) if user.role!='readonly' else False
    receipt=select(PecReceipt.id).where(PecReceipt.receipt_message_id==Message.id).correlate(Message).exists()
    sent=aliased(Message)
    linked=select(PecReceipt.id).join(sent,sent.id==PecReceipt.outbound_message_id).where(
        PecReceipt.receipt_message_id==Message.id,sent.direction=='outbound',sent.mailbox_id==Message.mailbox_id,assigned_or_author(sent)).correlate(Message).exists()
    return query.join(Mailbox,Message.mailbox_id==Mailbox.id).where(
        or_(Mailbox.id.in_(direct_read),Mailbox.id.in_(group_read)),
        or_(Mailbox.mode=='shared',manage,and_(~receipt,or_(assigned_or_author(Message),claimable)),linked))


def may_view_message(db,user,msg):
    return bool(msg and db.scalar(_visibility_query(db,user).with_only_columns(Message.id).where(Message.id==msg.id).limit(1)))


@router.get('/statistics')
def statistics(user:User=Depends(current_user),db:OrmSession=Depends(get_db),from_date:str|None=None,to_date:str|None=None):
    from datetime import timedelta,date,time
    from app.services.installation import hidden_dashboard
    if db.get_bind().dialect.name == 'postgresql':
        db.connection().exec_driver_sql('SET LOCAL jit = off')
    today=datetime.now(timezone.utc).date()
    try:
        end=date.fromisoformat(to_date) if to_date else today
        begin=date.fromisoformat(from_date) if from_date else end-timedelta(days=6)
        span=(end-begin).days+1
        if not 1<=span<=366:raise ValueError()
        start=datetime.combine(begin,time.min,tzinfo=timezone.utc)
        stop=datetime.combine(end+timedelta(days=1),time.min,tzinfo=timezone.utc)
    except (ValueError,OverflowError):raise HTTPException(422,'Intervallo statistiche non valido (massimo 366 giorni)')
    q=_visibility_query(db,user).where(Message.received_at>=start,Message.received_at<stop,~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if user.role=='admin':q=q.where(~Message.mailbox_id.in_(hidden_dashboard(user)))
    day=func.date(func.timezone('UTC',Message.received_at)) if db.bind.dialect.name=='postgresql' else func.date(Message.received_at)
    if db.get_bind().dialect.name == 'postgresql':
        from sqlalchemy import tuple_
        # One authorized scan; grouping sets retain the original independent totals.
        # mailbox_id is non-null on stored messages; a NULL here identifies day grouping.
        result=db.execute(q.with_only_columns(day,Message.mailbox_id,Message.direction,func.count())
            .group_by(func.grouping_sets(tuple_(day,Message.direction),tuple_(Message.mailbox_id,Message.direction)))).all()
        rows=[(d,direction,n) for d,box_id,direction,n in result if box_id is None]
        grouped=[(box_id,direction,n) for d,box_id,direction,n in result if box_id is not None]
    else:
        rows=db.execute(q.with_only_columns(day,Message.direction,func.count()).group_by(day,Message.direction)).all()
        grouped=db.execute(q.with_only_columns(Message.mailbox_id,Message.direction,func.count()).group_by(Message.mailbox_id,Message.direction)).all()
    data={(str(d),direction):int(n) for d,direction,n in rows}
    counts={}
    for box_id,direction,n in grouped:
        counts.setdefault(box_id,{'received':0,'sent':0})['received' if direction=='inbound' else 'sent']=int(n)
    names=dict(db.execute(select(Mailbox.id,Mailbox.name).where(Mailbox.id.in_(counts))).all())
    return {'days':[{'day':(begin+timedelta(days=i)).isoformat(),'received':data.get(((begin+timedelta(days=i)).isoformat(),'inbound'),0),'sent':data.get(((begin+timedelta(days=i)).isoformat(),'outbound'),0)} for i in range(span)],'mailboxes':[{'id':k,'name':names.get(k,k),**v} for k,v in counts.items()]}


# Deep offset: reuse one exact ACL/filter scan for total and page keys.
# Avoid this materialization for the usual first page and keyset traversal.
DEEP_OFFSET_THRESHOLD = 10000


def _deep_offset_page(db, query, limit, offset):
    keys = (query.with_only_columns(Message.id, Message.received_at, maintain_column_froms=True)
            .cte('authorized_keys').prefix_with('MATERIALIZED', dialect='postgresql'))
    total = select(func.count().label('total')).select_from(keys).subquery()
    page = (select(keys.c.id, keys.c.received_at)
            .order_by(keys.c.received_at.desc(), keys.c.id.desc())
            .limit(limit + 1).offset(offset).subquery())
    # The total aggregate returns exactly one row even when no page exists.
    # LEFT JOIN therefore preserves the exact total beyond the last page.
    rows = db.execute(select(Message, total.c.total).select_from(total)
        .outerjoin(page, true()).outerjoin(Message, Message.id == page.c.id)
        .options(defer(Message.body_text), defer(Message.raw_path))
        .order_by(page.c.received_at.desc(), page.c.id.desc())).all()
    return rows[0][1], [message for message, _ in rows if message is not None]


@router.get('')
def list_messages(mailbox_id: str | None = None, direction: str | None = None,
                  state: str | None = None, q: str | None = None, limit: int = 50, offset: int = 0,
                  delivery_status: str | None = None, include_receipts: bool = False,
                  from_date: str | None = None, to_date: str | None = None,
                  read_filter: str | None = None, label_id: str | None = None,
                  label_state: str | None = None, sender: str | None = None,
                  recipient: str | None = None, subject: str | None = None,
                  source: str | None = None, contact_email: EmailStr | None = None, dashboard: bool = False,
                  search_mode: str | None = None, cursor: str | None = None,
                  user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if db.get_bind().dialect.name == 'postgresql':
        db.connection().exec_driver_sql('SET LOCAL jit = off')
    limit = min(max(limit, 1), 250)
    offset = min(max(offset, 0), 1000000)
    query = _visibility_query(db, user)
    if mailbox_id:
        need_mailbox(db, user, mailbox_id)
        query = query.where(Message.mailbox_id == mailbox_id)
    if user.role=='admin' and (dashboard or direction in ('inbound','outbound')):
        from app.services.installation import hidden_dashboard
        query=query.where(~Message.mailbox_id.in_(hidden_dashboard(user)))
    if contact_email:
        from app.services.search import contact_predicate
        query = query.where(contact_predicate(str(contact_email), db.bind.dialect.name),
                            ~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if direction in {'inbound', 'outbound'}:
        query = query.where(Message.direction == direction)
    if state == 'unassigned':
        from app.services.installation import require_enterprise
        require_enterprise(db)
        from app.services.assignments import unassigned_predicate, managed_controlled_scope
        query = query.where(Message.direction == 'inbound', Message.workflow_state == 'unmanaged',
                            Message.mailbox_id.in_(managed_controlled_scope(db,user)), unassigned_predicate(),
                            ~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if state in {'unmanaged', 'managed', 'spam'}:
        query = query.where(Message.workflow_state == state, ~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if direction == 'outbound' and delivery_status:
        if delivery_status not in {'sending','submitted','accepted','delivered','partial','delivery_error','error','unknown','imported'}:
            raise HTTPException(422, 'Filtro stato consegna non valido')
        query = query.where(Message.delivery_status == delivery_status)
    if label_id:
        if len(label_id) > 36:
            raise HTTPException(422, 'Filtro etichetta non valido')
        query = query.where(Message.id.in_(select(MessageLabel.message_id).where(
            MessageLabel.label_id == label_id)))
    if label_state == 'with':
        query = query.where(Message.id.in_(select(MessageLabel.message_id)))
    elif label_state == 'without':
        query = query.where(~Message.id.in_(select(MessageLabel.message_id)))
    elif label_state:
        raise HTTPException(422, 'Filtro etichette non valido')
    if source == 'xtrapec':
        query = query.where(Message.direction == 'outbound', Message.created_by_id.is_not(None))
    elif source == 'provider':
        query = query.where(Message.direction == 'outbound', Message.created_by_id.is_(None))
    elif source:
        raise HTTPException(422, 'Filtro origine invio non valido')
    if direction == 'inbound' and not include_receipts:
        # Only system receipts with recognized daticert.xml, including
        # uncorrelated historical receipts, are hidden by default.
        query = query.where(~Message.id.in_(select(PecReceipt.receipt_message_id)))
    if read_filter:
        raise HTTPException(422, 'Filtro lettura rimosso: usare lo stato di gestione')
    if from_date or to_date:
        from datetime import date, time, timedelta
        from zoneinfo import ZoneInfo
        tz = ZoneInfo('Europe/Rome')
        try:
            start = datetime.combine(date.fromisoformat(from_date), time.min, tzinfo=tz) if from_date else None
            end = datetime.combine(date.fromisoformat(to_date) + timedelta(days=1), time.min, tzinfo=tz) if to_date else None
        except ValueError:
            raise HTTPException(422, 'Intervallo date non valido')
        if start:
            query = query.where(Message.received_at >= start.astimezone(timezone.utc))
        if end:
            query = query.where(Message.received_at < end.astimezone(timezone.utc))
    if search_mode not in (None,'','contains','fulltext'):
        raise HTTPException(422, 'Modalità ricerca non valida')
    from app.services.search import bounded_matches,contains,word_predicate
    query_text=(q or '').strip()[:200]
    if query_text and search_mode=='fulltext':
        query=query.where(word_predicate(query_text,db.get_bind().dialect.name))
        query_text=''
    if any((sender and sender.strip(),recipient and recipient.strip(),subject and subject.strip(),query_text)):
        query=query.where(bounded_matches(db,query,Message,[Message.sender,Message.recipients,Message.subject,Message.body_text],lambda a,b,c,d:
            (not sender or contains(a,sender[:150])) and (not recipient or contains(b,recipient[:150])) and (not subject or contains(c,subject[:150])) and (not query_text or any(contains(x,query_text) for x in (a,b,c,d)))))
    if db.get_bind().dialect.name == 'postgresql' and not cursor and offset >= DEEP_OFFSET_THRESHOLD:
        count, messages = _deep_offset_page(db, query, limit, offset)
    else:
        count = db.scalar(query.with_only_columns(func.count(),maintain_column_froms=True))
        if cursor:
            from app.services.search import cursor_predicate
            try: query=query.where(cursor_predicate(cursor))
            except ValueError: raise HTTPException(422,'Cursore non valido')
            offset=0
        # Late materialization: authorize and page narrow keys first, in the same SQL statement.
        page = (query.with_only_columns(Message.id, Message.received_at, maintain_column_froms=True)
            .order_by(Message.received_at.desc(), Message.id.desc()).limit(limit+1).offset(offset).subquery())
        messages = list(db.scalars(select(Message).join(page, Message.id == page.c.id)
            .options(defer(Message.body_text), defer(Message.raw_path))
            .order_by(page.c.received_at.desc(), page.c.id.desc())))
    from app.services.search import encode_cursor
    next_cursor=encode_cursor(messages[limit-1]) if len(messages)>limit else None
    messages=messages[:limit]
    ids = [m.id for m in messages]
    receipt_ids = set(db.scalars(select(PecReceipt.receipt_message_id).where(PecReceipt.receipt_message_id.in_(ids)))) if ids else set()
    label_rows = list(db.execute(select(MessageLabel.message_id,Label.id,Label.name,Label.color).join(
        Label, Label.id == MessageLabel.label_id).where(MessageLabel.message_id.in_(ids)))) if ids else []
    grouped_labels = {}
    for mid,lid,lname,color in label_rows:
        grouped_labels.setdefault(mid,[]).append({'id':lid,'name':lname,'color':color})
    creator_ids = {m.created_by_id for m in messages if m.created_by_id}
    creator_names = {u.id: (u.first_name + ' ' + u.last_name).strip() or u.username
                     for u in db.scalars(select(User).where(User.id.in_(creator_ids)))} if creator_ids else {}
    from app.services.assignments import assignment_metadata
    assignments = assignment_metadata(db, messages)
    from app.services.reply_leases import metadata as reply_metadata
    locks=reply_metadata(db,messages)
    from app.services.assignments import rejection_metadata, assignment_rejections
    rejectable=rejection_metadata(db,user,messages,assignments,receipt_ids,locks)
    rejected=assignment_rejections(db,user,messages,assignments,receipt_ids)
    from app.services.installation import mode
    discussion_ids = [m.id for m in messages if m.direction == 'inbound' and m.id not in receipt_ids]
    unread = dict(db.execute(select(MessageComment.message_id, func.count()).where(
        MessageComment.message_id.in_(discussion_ids), unread_comment(user.id)
    ).group_by(MessageComment.message_id)).all()) if discussion_ids and mode(db) == 'enterprise' else {}
    return {'total': count, 'next_cursor':next_cursor, 'items': [{**message_out(m), 'unread_comments': unread.get(m.id, 0), **(assignments.get(m.id,{}) if m.id not in receipt_ids else {}), 'reply_lock':locks.get(m.id), 'can_reject_assignment':m.id in rejectable, **({'assignment_rejection':rejected[m.id]} if m.id in rejected else {}), 'sent_by_name': creator_names.get(m.created_by_id), 'is_receipt': m.id in receipt_ids, 'labels': grouped_labels.get(m.id,[]), 'workflow_state': None if m.id in receipt_ids or m.direction == 'outbound' else m.workflow_state} for m in messages]}


def normalize_conversation_subject(subject: str) -> str:
    """Presentation-aware subject comparison, never modifies stored EML headers."""
    from app.services.pec_crypto import normalize_subject
    return normalize_subject(subject)


@router.get('/{message_id}/conversation')
def message_conversation(message_id: str, limit: int = 100, offset: int = 0,
                         user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    """Find matching subject in BOTH directions without exceeding caller ACL.

    Caps candidate rows; for huge mailboxes a later indexed thread model is needed.
    """
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    # Use RFC metadata when present. Traversal is ACL-filtered at every hop;
    # no hidden message is used to bridge threads. Subject-only historical
    # results are explicitly labelled as heuristic, never RFC evidence.
    from app.services.pec_crypto import blind,normalize_id
    if msg.rfc_thread_id or msg.rfc_message_id:
        known = {v for v in (msg.rfc_thread_id,msg.rfc_message_id) if v}
        seen = {msg.id:msg}
        truncated = False
        for _ in range(12):
            rows = list(db.scalars(_visibility_query(db,user).where(
                Message.mailbox_id == msg.mailbox_id,
                ~Message.id.in_(select(PecReceipt.receipt_message_id)),
                or_(Message.thread_blind.in_([blind('rfc',normalize_id(v)) for v in known]),Message.rfc_blind.in_([blind('rfc',normalize_id(v)) for v in known])))
                .order_by(Message.received_at.desc(),Message.id.desc()).limit(501)))
            for row in rows:
                seen[row.id] = row
            if len(seen) > 500:
                truncated = True
                break
            added = {v for row in rows for v in (row.rfc_message_id,row.rfc_thread_id) if v} - known
            if not added:
                break
            known.update(added)
        else:
            truncated = True
        ordered = sorted(seen.values(),key=lambda row:(row.received_at,row.id),reverse=True)[:500]
        start=max(0,offset)
        return {'total':len(ordered),'items':current_message_outputs(db,ordered[start:start+min(max(limit,1),250)]),
                'truncated':truncated,'method':'rfc'}
    subject = normalize_conversation_subject(msg.subject)
    if not subject or len(subject) < 3:
        return {'total': 1, 'items': current_message_outputs(db,[msg]), 'truncated': False, 'method':'subject_fallback'}
    candidates = db.scalars(_visibility_query(db, user).where(
        Message.mailbox_id == msg.mailbox_id,
        Message.subject_blind==blind('subject',subject))
        .order_by(Message.received_at.desc(), Message.id.desc()).limit(501)).all()
    matches = [m for m in candidates if normalize_conversation_subject(m.subject) == subject]
    return {'total': len(matches), 'items': current_message_outputs(db,matches[max(offset,0):max(offset,0)+min(max(limit,1),250)]),
            'truncated': len(candidates) > 500, 'method':'subject_fallback'}


@router.get('/{message_id}')
def get_message(message_id: str, request: Request, user: User = Depends(current_user),
                db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    audit(db, 'message.read', user, request=request, mailbox_id=msg.mailbox_id, message_id=msg.id)
    db.commit()
    files = []
    display = {}
    scan_state = verdict(db,msg)
    if msg.raw_path and scan_state in ('disabled','clean'):
        try:
            raw = resolve_eml(msg.raw_path).read_bytes()
            if scan_state == 'clean':
                from hashlib import sha256
                if sha256(raw).hexdigest() != msg.eml_sha256:
                    scan_state = 'error'
                    raise ValueError('Original digest changed')
            display = get_display_message(raw, include_html=True)
            if msg.source_kind == 'native' and msg.eml_sha256 and display.get('transport_state') == 'recognized_unverified':
                from app.services.receipt_signature import verify_receipt_trust
                if verify_receipt_trust(resolve_eml(msg.raw_path), expected_sha256=msg.eml_sha256,
                                        envelope=True) == 'chain_crl_current_valid':
                    display['transport_state'] = 'verified'
            files = [{'index': idx, 'filename': (part.get_filename() or f'allegato-{idx+1}')[:255],
                      'content_type': part.get_content_type()}
                     for idx, part in enumerate(attachments(raw))]
        except (FileNotFoundError, OSError, ValueError):
            if scan_state != 'disabled':
                scan_state = 'error'
                display, files = {}, []
    is_receipt = bool(db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id == msg.id)))
    from app.services.assignments import assigned_principals, assignment_metadata
    from app.services.reply_leases import metadata as reply_metadata
    from app.services.assignments import rejection_metadata, assignment_rejections
    assignment_rows=assignment_metadata(db,[msg]);locks=reply_metadata(db,[msg])
    rejectable=rejection_metadata(db,user,[msg],assignment_rows,{msg.id} if is_receipt else set(),locks)
    rejected=assignment_rejections(db,user,[msg],assignment_rows,{msg.id} if is_receipt else set())
    return {**message_out(msg), **({'assignment_rejection':rejected[msg.id]} if msg.id in rejected else {}), 'can_reject_assignment':msg.id in rejectable, 'rfc_message_id':msg.rfc_message_id, 'reply_lock':locks.get(msg.id), **assigned_principals(db, msg), **(assignment_rows.get(msg.id,{}) if not is_receipt else {}), 'is_receipt': is_receipt, 'workflow_state': None if is_receipt or msg.direction == 'outbound' else msg.workflow_state,
            'sent_by_name': ((getattr(db.get(User, msg.created_by_id), 'first_name', '') + ' ' + getattr(db.get(User, msg.created_by_id), 'last_name', '')).strip() or db.get(User, msg.created_by_id).username) if msg.created_by_id and db.get(User, msg.created_by_id) else None, 'antivirus_state': scan_state, 'body_text': display.get('body_text', msg.body_text) if scan_state in ('disabled','clean') else None, 'body_html': display.get('body_html'),
            'original_subject': display.get('original_subject'),
            'original_sender': display.get('original_sender'),
            'original_recipients': display.get('original_recipients', []),
            'original_cc': display.get('original_cc', []),
            'is_pec_transport': display.get('is_pec_transport', False),
            'transport_state': (display.get('transport_state', msg.transport_state) if msg.source_kind == 'native' else 'unknown'),
            'attachments': files}


@router.post('/{message_id}/antivirus/text-preview')
def quarantined_text_preview(message_id: str, request: Request,
                             user: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    from fastapi.responses import JSONResponse
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    if verdict(db, msg) != 'detected':
        raise HTTPException(409, 'Anteprima non disponibile')
    audit(db, 'message.antivirus_text_preview', user, request=request,
          mailbox_id=msg.mailbox_id, message_id=msg.id)
    db.commit()
    return JSONResponse({'text': (msg.body_text or '')[:100_000]}, headers={'Cache-Control': 'no-store'})


@router.post('/{message_id}/antivirus/rescan')
def rescan_message(message_id: str, request: Request,
                   user: User = Depends(only_admin), db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    from app.services.antivirus import rescan
    state = rescan(db, msg)
    audit(db, 'message.antivirus_rescan', user, request=request, mailbox_id=msg.mailbox_id, message_id=msg.id,
          details={'state': state})
    db.commit()
    return {'state': state}


@router.post('/export/eml.zip')
def download_selected_eml(payload: BulkDownloadIn, request: Request,
                          user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    """Export selected original EMLs. Validate the entire selection BEFORE writing a ZIP.

    Files are streamed into an on-disk temporary ZIP (not held in RAM). The
    archive is deleted after response transmission; no provider IMAP flags or
    original EML files are changed. Reject all if one message is unauthorized.
    """
    from pathlib import Path
    from tempfile import NamedTemporaryFile
    from zipfile import ZipFile, ZIP_DEFLATED

    max_uncompressed = 100 * 1024 * 1024  # 100 MiB per request, max 50 messages
    items = []
    total = 0
    for mid in payload.message_ids:
        msg = db.get(Message, mid)
        if msg is None:
            raise HTTPException(404, 'Uno o piu messaggi non esistono')
        box=permitted(db,user,msg)
        if not extra_permission(db,user,box,'download'):raise HTTPException(403,'Download PEC non autorizzato')
        try:
            path = resolve_eml(msg.raw_path)
            size = path.stat().st_size
        except (FileNotFoundError, OSError, TypeError):
            raise HTTPException(404, 'Uno o piu EML non sono disponibili')
        if not path.is_file():
            raise HTTPException(404, 'Uno o piu EML non sono disponibili')
        total += size
        if total > max_uncompressed:
            raise HTTPException(413, 'Archivio EML superiore al limite di 100 MiB')
        require_access(db,msg)
        items.append((msg, path))

    # Tempfile uses mode 0600; only expected local EML paths are included.
    with NamedTemporaryFile(prefix='xtrapec-eml-', suffix='.zip', delete=False) as tmp:
        path = Path(tmp.name)
    try:
        with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
            for index, (msg, eml_path) in enumerate(items, start=1):
                raw = eml_path.read_bytes()
                require_access(db,msg,raw)
                archive.writestr(f'{index:03d}-{msg.id}.eml',raw)
        for msg, _ in items:
            audit(db, 'message.download_eml', user, request=request,
                  mailbox_id=msg.mailbox_id, message_id=msg.id,
                  details={'bulk': True})
        audit(db, 'message.download_eml_zip', user, request=request,
              details={'message_count': len(items), 'uncompressed_bytes': total})
        db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        db.rollback()
        raise
    return FileResponse(path, media_type='application/zip', filename='XtraPEC-PEC-selezionate.zip',
                        background=BackgroundTask(path.unlink, missing_ok=True),
                        headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store'})


@router.get('/{message_id}/eml')
def download_eml(message_id: str, request: Request, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    box=permitted(db, user, msg)
    if not extra_permission(db,user,box,'download'):raise HTTPException(403,'Download PEC non autorizzato')
    try:
        path = resolve_eml(msg.raw_path)
    except FileNotFoundError:
        raise HTTPException(404, 'EML non disponibile')
    audit(db, 'message.download_eml', user, request=request, mailbox_id=msg.mailbox_id, message_id=msg.id)
    db.commit()
    require_access(db,msg)
    raw = path.read_bytes()
    require_access(db,msg,raw)
    return Response(raw,media_type='message/rfc822',headers={'Content-Disposition':f'attachment; filename="{msg.id}.eml"','Cache-Control':'no-store'})


@router.get('/{message_id}/attachments/{index}')
def download_attachment(message_id: str, index: int, request: Request,
                        user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    box=permitted(db, user, msg)
    if not extra_permission(db,user,box,'download'):raise HTTPException(403,'Download PEC non autorizzato')
    try:
        require_access(db,msg)
        raw = resolve_eml(msg.raw_path).read_bytes()
        require_access(db,msg,raw)
        parts = attachments(raw)
    except FileNotFoundError:
        raise HTTPException(404, 'EML non disponibile')
    if index < 0 or index >= len(parts):
        raise HTTPException(404, 'Allegato non trovato')
    part = parts[index]
    try: content = attachment_bytes(part)
    except ValueError: raise HTTPException(422,'RFC822 originale non estraibile')
    name = (part.get_filename() or f'allegato-{index+1}').replace('/', '_').replace('\\', '_')[:200]
    audit(db, 'message.download_attachment', user, request=request,
          mailbox_id=msg.mailbox_id, message_id=msg.id, details={'index': index, 'filename': name})
    db.commit()
    from urllib.parse import quote
    return Response(content=content, media_type='application/octet-stream',
                    headers={'Content-Disposition': f"attachment; filename*=UTF-8''{quote(name)}",
                             'X-Content-Type-Options': 'nosniff'})


@router.patch('/{message_id}/assign')
def assign(message_id: str, payload: AssignIn, request: Request,
           user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    """Legacy single-user assignment endpoint kept for older clients."""
    try:
        return set_assignments(message_id, AssignmentsIn(user_ids=[payload.user_id] if payload.user_id else []),
                               request, user, db)
    except HTTPException as exc:
        if exc.status_code == 422:
            raise HTTPException(400, str(exc.detail)) from exc
        raise


@router.put('/{message_id}/assignments')
def set_assignments(message_id: str, payload: AssignmentsIn, request: Request,
                    user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    box = need_mailbox(db, user, msg.mailbox_id, 'manage')
    from app.services.assignments import replace_assignments, assigned_principals
    from app.services.reply_leases import locked_message,active_lease
    from app.models import MessageReplyLease
    msg=locked_message(db,msg.id)
    if active_lease(db,db.get(MessageReplyLease,msg.id,populate_existing=True)):
        raise HTTPException(409,'Un operatore sta già rispondendo a questa PEC')
    before = replace_assignments(db, box, msg, user_ids=payload.user_ids, group_ids=payload.group_ids)
    after = assigned_principals(db, msg)
    audit(db, 'message.assignments_changed', user, request=request,
          mailbox_id=msg.mailbox_id, message_id=msg.id,
          details={'previous': before, 'assigned': after})
    from app.services.notifications import create_notifications
    new_user_ids = set(payload.user_ids)
    if payload.group_ids:
        new_user_ids.update(db.scalars(select(GroupMember.user_id).where(
            GroupMember.group_id.in_(payload.group_ids))))
    for uid in new_user_ids:
        if uid not in before['user_ids']:
            create_notifications(db, box, 'assigned', message=msg, target_user_id=uid)
    db.commit()
    return {**current_message_outputs(db,[msg])[0], **after}


from pydantic import BaseModel, Field

class AssignmentRejectionIn(BaseModel):
    reason: str=Field(min_length=1,max_length=1000)

@router.post('/{message_id}/reject-assignment')
def reject_assignment(message_id:str,payload:AssignmentRejectionIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.installation import require_enterprise
    require_enterprise(db)
    from app.services.assignments import rejection_metadata,assignment_metadata,replace_assignments
    from app.services.reply_leases import locked_message,active_lease
    from app.models import MessageReplyLease
    reason=payload.reason.strip()
    if not reason:raise HTTPException(422,'Motivazione del rifiuto obbligatoria')
    msg=locked_message(db,message_id)
    box=permitted(db,user,msg)
    receipts={msg.id} if db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id==msg.id)) else set()
    lease=db.get(MessageReplyLease,msg.id,populate_existing=True)
    if active_lease(db,lease):raise HTTPException(409,'Un operatore sta già rispondendo a questa PEC')
    if msg.id not in rejection_metadata(db,user,[msg],assignment_metadata(db,[msg]),receipts,{}):
        raise HTTPException(403,'Rifiuto assegnazione non autorizzato o assegnazione multipla')
    previous=replace_assignments(db,box,msg,user_ids=[],group_ids=[])
    msg.workflow_state='unmanaged'
    audit(db,'message.assignment_rejected',user,request=request,mailbox_id=box.id,message_id=msg.id,details={'previous':previous,'note':reason})
    db.commit()
    return {'ok':True}


@router.get('/{message_id}/assignments')
def get_assignments(message_id: str, user: User = Depends(current_user),
                    db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    from app.services.assignments import assigned_principals
    result = assigned_principals(db, msg)
    result['users'] = [{'id': x.id, 'name': f'{x.first_name} {x.last_name}'.strip() or x.username}
                       for x in db.scalars(select(User).where(User.id.in_(result['user_ids'])))]
    result['groups'] = [{'id': x.id, 'name': x.name}
                        for x in db.scalars(select(AccessGroup).where(AccessGroup.id.in_(result['group_ids'])))]
    return result


def require_message_write(db: OrmSession, user: User, msg: Message):
    box = permitted(db, user, msg)
    can_read, can_send, can_manage = mailbox_permissions(db, user, box)
    if not extra_permission(db,user,box,'workflow'):
        raise HTTPException(403, 'La casella consente solo lettura e download')
    if db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id == msg.id)):
        raise HTTPException(409, 'Le ricevute PEC non hanno stato operativo')
    return box


def require_managed_confirmation(db, state, confirmed, note):
    """Personal workflow requires no operator attestation; all other modes fail closed."""
    from app.services.installation import mode
    if state == 'managed' and mode(db) != 'private' and (not confirmed or not (note or '').strip()):
        raise HTTPException(422, 'Conferma e nota operatore obbligatorie')


def apply_message_state(db, msg, user, request, state, note=None):
    old = msg.workflow_state
    msg.workflow_state = state
    audit(db, 'message.state_changed', user, request=request, mailbox_id=msg.mailbox_id,
          message_id=msg.id, details={'from': old, 'to': state, 'note': (note or '').strip()})


@router.post('/{message_id}/manage-after-reply')
def manage_after_reply(message_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    msg=db.scalar(select(Message).where(Message.id==message_id).with_for_update().execution_options(populate_existing=True))
    if not msg:raise HTTPException(404,'Messaggio non trovato')
    require_message_write(db,user,msg)
    if msg.direction!='inbound' or not msg.replied_at or msg.workflow_state!='unmanaged':raise HTTPException(409,'Stato PEC cambiato: ricaricare il messaggio')
    from app.services.installation import mode
    note = None if mode(db) == 'private' else 'Conferma gestione dopo risposta SMTP'
    apply_message_state(db,msg,user,request,'managed',note)
    db.commit()
    return {'ok':True}

@router.patch('/{message_id}/state')
def set_state(message_id: str, payload: StateIn, request: Request,
              user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.scalar(select(Message).where(Message.id==message_id).with_for_update().execution_options(populate_existing=True))
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    require_message_write(db, user, msg)
    if msg.direction != 'inbound':
        raise HTTPException(409, 'Lo stato operativo e previsto solo per le PEC ricevute')
    require_managed_confirmation(db, payload.state, payload.confirmed, payload.note)
    apply_message_state(db, msg, user, request, payload.state, payload.note)
    db.commit()
    return current_message_outputs(db,[msg])[0]


class InternalCommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=4000)

    @field_validator('body')
    @classmethod
    def plain_text(cls, value):
        value = value.strip()
        if not value or any(ord(c) < 32 and c not in '\n\t' or ord(c) == 127 for c in value):
            raise ValueError('Invalid comment')
        return value


def discussion_message(db, user, message_id, *, locked=False):
    from app.services.installation import require_enterprise
    require_enterprise(db)
    query = select(Message).where(Message.id == message_id)
    if locked:
        query = query.with_for_update()
    # Refresh the caller and message, including after a lock wait.
    db.refresh(user)
    msg = db.scalar(query.execution_options(populate_existing=True))
    if not msg or not may_view_message(db, user, msg):
        raise HTTPException(404, 'Messaggio non trovato')
    box = permitted(db, user, msg)
    if msg.direction != 'inbound' or db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id == msg.id).limit(1)):
        raise HTTPException(409, 'Discussione disponibile solo per la posta in arrivo')
    return msg, box


def unread_comment(user_id):
    return and_(
        MessageComment.author_user_id.is_distinct_from(user_id),
        ~select(MessageCommentRead.comment_id).where(
            MessageCommentRead.comment_id == MessageComment.id, MessageCommentRead.user_id == user_id
        ).exists(),
    )


def discussion_cursor(row):
    if not row:
        return None
    at = row.at if row.at.tzinfo else row.at.replace(tzinfo=timezone.utc)
    return f'{at.isoformat()}|{row.id}|{row.kind}'


def parse_discussion_cursor(value):
    try:
        if len(value) > 100:
            raise ValueError()
        at, ident, kind = value.split('|')
        instant = datetime.fromisoformat(at)
        if instant.tzinfo is None or str(UUID(ident)) != ident or kind not in ('comment', 'rejection'):
            raise ValueError()
        return instant, ident, kind
    except (ValueError, TypeError):
        raise HTTPException(422, 'Invalid discussion cursor') from None


@router.get('/{message_id}/comments')
def list_comments(message_id: str, response: Response, limit: int = 50, before: str | None = None,
                  user: User = Depends(current_user), db: OrmSession = Depends(get_db),
                  after: str | None = None, focus_unread: bool = False):
    msg, box = discussion_message(db, user, message_id)
    response.headers['Cache-Control'] = 'private, no-store'
    if before and after:
        raise HTTPException(422, 'Invalid discussion cursor')
    events = union_all(
        select(MessageComment.id.label('id'), MessageComment.created_at.label('at'), literal('comment').label('kind')).where(MessageComment.message_id == msg.id),
        select(AuditEvent.id, AuditEvent.at, literal('rejection')).where(AuditEvent.message_id == msg.id, AuditEvent.action == 'message.assignment_rejected')
    ).subquery()
    limit = min(max(limit, 1), 100)
    query = select(events)
    position = tuple_(events.c.at, events.c.id, events.c.kind)
    first = None
    if focus_unread and not (before or after):
        first = db.execute(select(MessageComment.id, MessageComment.created_at.label('at')).where(
            MessageComment.message_id == msg.id, unread_comment(user.id)
        ).order_by(MessageComment.created_at, MessageComment.id).limit(1)).first()
    forward = bool(after or first)
    if before:
        query = query.where(position < parse_discussion_cursor(before))
    elif after:
        query = query.where(position > parse_discussion_cursor(after))
    elif first:
        query = query.where(position >= (first.at, first.id, 'comment'))
    order = (events.c.at, events.c.id, events.c.kind)
    rows = db.execute(query.order_by(*(order if forward else tuple(c.desc() for c in order))).limit(limit + 1)).all()
    page = rows[:limit] if forward else list(reversed(rows[:limit]))
    comments = {c.id: (c, is_unread, author) for c, is_unread, author in db.execute(
        select(MessageComment, unread_comment(user.id), User)
        .outerjoin(User, User.id == MessageComment.author_user_id)
        .where(MessageComment.message_id == msg.id, MessageComment.id.in_([r.id for r in page if r.kind == 'comment'])))}
    rejections = {e.id: e for e in db.scalars(select(AuditEvent).where(AuditEvent.message_id == msg.id, AuditEvent.action == 'message.assignment_rejected', AuditEvent.id.in_([r.id for r in page if r.kind == 'rejection'])))}
    manager = mailbox_permissions(db, user, box)[2]
    items = []
    for row in page:
        if row.kind == 'comment' and row.id in comments:
            c, is_unread, author = comments[row.id]
            items.append({'id': c.id, 'kind': 'comment', 'at': c.created_at, 'body': c.body,
                          'author': ((author.first_name + ' ' + author.last_name).strip() or author.username) if author else c.author_username,
                          'author_email': author.email if author else None,
                          'own': c.author_user_id == user.id, 'unread': bool(is_unread)})
        elif row.kind == 'rejection' and row.id in rejections:
            e = rejections[row.id]
            items.append({'id': e.id, 'kind': 'rejection', 'at': e.at, 'author': e.actor_username, 'body': (e.details or {}).get('note') if manager else None})
    older = bool(page and (first or not forward and len(rows) > limit))
    return {'items': items, 'next_cursor': discussion_cursor(page[0]) if older else None,
            'newer_cursor': discussion_cursor(page[-1]) if forward and len(rows) > limit else None,
            'first_unread_id': first.id if first else None}


class DiscussionReadIn(BaseModel):
    comment_ids: list[UUID] = Field(min_length=1, max_length=100)


@router.post('/{message_id}/comments/read')
def read_comments(message_id: str, payload: DiscussionReadIn, request: Request,
                  user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    if getattr(request.state, 'preview', None):
        raise HTTPException(403, 'Anteprima in sola lettura')
    msg, _ = discussion_message(db, user, message_id, locked=True)
    ids = db.scalars(select(MessageComment.id).where(
        MessageComment.message_id == msg.id, MessageComment.id.in_([str(i) for i in payload.comment_ids]),
        unread_comment(user.id))).all()
    db.add_all(MessageCommentRead(comment_id=cid, user_id=user.id) for cid in ids)
    db.commit()
    return {'ok': True}



@router.post('/{message_id}/comments', status_code=201)
def add_comment(message_id: str, payload: InternalCommentIn, request: Request,
                user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.models import MessageComment
    if getattr(request.state, 'preview', None):
        raise HTTPException(403, 'Anteprima in sola lettura')
    msg, box = discussion_message(db, user, message_id, locked=True)
    comment = MessageComment(message_id=msg.id, author_user_id=user.id, author_username=user.username, body=payload.body)
    db.add(comment)
    db.flush()
    audit(db, 'message.comment_added', user, request=request, mailbox_id=box.id, message_id=msg.id,
          details={'comment_id': comment.id})
    result = {'id': comment.id, 'kind': 'comment', 'at': comment.created_at, 'author': comment.author_username, 'body': comment.body}
    db.commit()
    return result


class SenderFeedbackIn(BaseModel):
    blocked: bool


@router.post('/{message_id}/sender-feedback')
def sender_feedback(message_id: str, payload: SenderFeedbackIn, request: Request,
                    user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from email.utils import parseaddr
    from app.models import PlatformExtras
    from app.services.reputation import normalize_list, evaluate_sender
    if user.role != 'admin' or getattr(request.state, 'preview', None):
        raise HTTPException(403, 'Amministratore richiesto')
    msg = db.get(Message, message_id)
    if not msg: raise HTTPException(404, 'Messaggio non trovato')
    box = permitted(db, user, msg)
    if msg.direction != 'inbound' or msg.source_kind != 'native' or db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id == msg.id).limit(1)):
        raise HTTPException(409, 'Feedback disponibile solo per posta ordinaria')
    # Historical messages can be classified from exact archived evidence.
    try:
        from hashlib import sha256
        if not msg.raw_path or not msg.eml_sha256: raise ValueError()
        raw = resolve_eml(msg.raw_path).read_bytes()
        if len(raw) != msg.size_bytes or sha256(raw).hexdigest() != msg.eml_sha256: raise ValueError()
        display = get_display_message(raw)
        if display['transport_state'] != 'ordinary': raise ValueError()
        sender = normalize_list([parseaddr(msg.sender or '')[1]])[0]
        if '@' not in sender: raise ValueError()
    except (OSError, ValueError, TypeError, IndexError):
        raise HTTPException(409, 'Feedback disponibile solo per posta ordinaria con EML verificabile') from None
    cfg = db.scalar(select(PlatformExtras).where(PlatformExtras.id == 1).with_for_update().execution_options(populate_existing=True))
    if not cfg or not cfg.reputation_enabled:
        raise HTTPException(409, 'Attivare prima la reputazione mittenti nelle impostazioni')
    entries = list(cfg.reputation_block or [])
    before = sender in entries
    if payload.blocked and not before:
        if len(entries) >= 500: raise HTTPException(409, 'Limite lista mittenti raggiunto')
        entries.append(sender)
    elif not payload.blocked and before:
        entries.remove(sender)
    cfg.reputation_block = entries
    if before != payload.blocked:
        audit(db, 'message.sender_feedback', user, request=request, mailbox_id=box.id, message_id=msg.id,
              details={'scope':'instance','blocked':payload.blocked})
    effective = evaluate_sender(sender, cfg.reputation_allow or [], entries)['decision']
    db.commit()
    return {'blocked': payload.blocked, 'decision': effective, 'scope': 'instance'}


@router.get('/{message_id}/history')
def message_history(message_id: str, limit: int = 100, offset: int = 0,
                    user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    box=permitted(db, user, msg)
    manager=mailbox_permissions(db,user,box)[2]
    query = select(AuditEvent).where(AuditEvent.message_id == msg.id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    events = db.scalars(query.order_by(AuditEvent.at.desc(), AuditEvent.id.desc())
                        .limit(min(max(limit, 1), 250)).offset(min(max(offset, 0), 100000)))
    # Audit details are limited to event metadata (never raw EML or credentials).
    return {'total': total, 'items': [
        {'id': e.id, 'at': e.at, 'action': e.action,
         'actor_username': e.actor_username, 'details': ({k:v for k,v in (e.details or {}).items() if k!='note'} if e.action=='message.assignment_rejected' and not manager else e.details)} for e in events]}


@router.post('/batch/actions')
def batch_actions(payload: BatchActionIn, request: Request,
                  user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    # Validate mode-specific policy before locking or mutating any message.
    require_managed_confirmation(db, payload.action, payload.confirmed, payload.note)
    # Permission, receipt and label checks complete BEFORE the first write.
    locked = {m.id:m for m in db.scalars(select(Message).where(Message.id.in_(payload.message_ids)).order_by(Message.id).with_for_update().execution_options(populate_existing=True))}
    messages = [locked.get(mid) for mid in payload.message_ids]
    if any(m is None for m in messages):
        raise HTTPException(404, 'Uno o piu messaggi non esistono')
    for msg in messages:
        require_message_write(db, user, msg)
        if payload.action in {'managed', 'unmanaged', 'spam'} and msg.direction != 'inbound':
            raise HTTPException(409, 'Stato operativo non applicabile alla posta inviata')
    label = None
    if payload.action in {'add_label', 'remove_label'}:
        from app.routes.workflow import label_available
        label = db.get(Label, payload.label_id)
        if not label or any(not label_available(db,label,m.mailbox_id) for m in messages):
            raise HTTPException(422, 'La selezione deve appartenere alla casella della etichetta')
    for msg in messages:
        if payload.action in {'managed', 'unmanaged', 'spam'}:
            apply_message_state(db, msg, user, request, payload.action, payload.note)
        elif payload.action == 'add_label':
            existing = db.scalar(select(MessageLabel).where(MessageLabel.message_id == msg.id,
                                                             MessageLabel.label_id == label.id))
            if not existing:
                db.add(MessageLabel(message_id=msg.id, label_id=label.id))
                audit(db, 'message.label_added', user, request=request, mailbox_id=msg.mailbox_id,
                      message_id=msg.id, details={'label_id': label.id})
        else:
            existing = db.scalar(select(MessageLabel).where(MessageLabel.message_id == msg.id,
                                                             MessageLabel.label_id == label.id))
            if existing:
                db.delete(existing)
                audit(db, 'message.label_removed', user, request=request, mailbox_id=msg.mailbox_id,
                      message_id=msg.id, details={'label_id': label.id})
    db.commit()
    return {'ok': True, 'updated': len(messages)}


@router.post('/send', status_code=201)
def send(payload: SendIn, request: Request, user: User = Depends(current_user),
         db: OrmSession = Depends(get_db)):
    from app.services.outgoing import decode_attachment, send_outbound, MAX_ATTACHMENTS_TOTAL
    box = need_mailbox(db, user, payload.mailbox_id, 'read' if payload.reply_message_id else 'send')
    if not box.active:
        raise HTTPException(409, 'Casella disattivata')
    files = [decode_attachment(item) for item in payload.attachments]
    if sum(len(content) for _, _, content in files) > MAX_ATTACHMENTS_TOTAL:
        raise HTTPException(413, 'Allegati troppo grandi')
    return send_outbound(db, box, user, request, to=payload.to, cc=payload.cc, bcc=payload.bcc,
                         subject=payload.subject, body=payload.body,
                         in_reply_to=payload.in_reply_to, files=files,reply_message_id=payload.reply_message_id,reply_token=payload.reply_token,signature_id=payload.signature_id,body_html=payload.body_html,forward_message_id=payload.forward_message_id,reply_mode=payload.reply_mode)


@router.get('/{message_id}/receipts')
def get_receipts(message_id: str, user: User = Depends(current_user),
                 db: OrmSession = Depends(get_db)):
    from app.models import PecReceipt
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    permitted(db, user, msg)
    if msg.direction != 'outbound':
        raise HTTPException(400, 'Ricevute consultabili dalla posta inviata')
    rows = db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id == msg.id)
                      .order_by(PecReceipt.detected_at))
    return [{'id': r.id, 'receipt_message_id': r.receipt_message_id,
             'receipt_type': r.receipt_type, 'recipient': r.recipient,
             'detected_at': r.detected_at, 'signature_verified': False} for r in rows]


@router.get('/{message_id}/recipient-statuses')
def get_recipient_statuses(message_id: str, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.services.receipts import recipient_statuses
    msg=db.get(Message,message_id)
    if not msg: raise HTTPException(404,'Messaggio non trovato')
    permitted(db,user,msg)
    if msg.direction!='outbound': raise HTTPException(400,'Ricevute consultabili dalla posta inviata')
    rows=list(db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id==msg.id)))
    return recipient_statuses(msg,rows)


@router.post('/{message_id}/receipts/{receipt_id}/verify')
def verify_receipt(message_id: str, receipt_id: str, request: Request, user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.services.receipt_signature import verify_receipt_integrity, verify_receipt_trust, verify_historical
    sent=db.get(Message,message_id)
    if not sent: raise HTTPException(404,'Messaggio non trovato')
    box=permitted(db,user,sent)
    if not extra_permission(db,user,box,'download'): raise HTTPException(403,'Permesso download richiesto')
    receipt=db.get(PecReceipt,receipt_id)
    if sent.direction!='outbound' or not receipt or receipt.outbound_message_id!=sent.id:
        raise HTTPException(404,'Ricevuta non trovata')
    inbound=db.get(Message,receipt.receipt_message_id)
    if not inbound or inbound.mailbox_id!=sent.mailbox_id: raise HTTPException(404,'Ricevuta non trovata')
    trust='not_checked'; historical={'historical':'not_checked','evidence_time':None}
    try:
        path=resolve_eml(inbound.raw_path);status=verify_receipt_integrity(path,expected_sha256=inbound.eml_sha256)
        if status=='integrity_valid':
            trust=verify_receipt_trust(path,expected_sha256=inbound.eml_sha256)
            historical=verify_historical(path,receipt.id,expected_sha256=inbound.eml_sha256)
    except (OSError,ValueError): status='unavailable'
    audit(db,'pec.receipt_integrity_checked',user,request=request,mailbox_id=box.id,message_id=sent.id,details={'receipt_id':receipt.id,'integrity':status,'trust':trust,'provider_trust_verified':False,**historical})
    db.commit()
    return {'integrity':status,'trust':trust,'provider_trust_verified':False,'historical_time_verified':historical['historical']=='timestamp_chain_crl_valid',**historical}


@router.get('/{message_id}/attachments.zip')
def all_attachments(message_id: str, request: Request, user: User = Depends(current_user),
                    db: OrmSession = Depends(get_db)):
    """Download at most 50 MiB of uncompressed attachments in one ZIP."""
    from io import BytesIO
    from zipfile import ZipFile, ZIP_DEFLATED
    from app.services.outgoing import safe_filename
    msg = db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, 'Messaggio non trovato')
    box=permitted(db, user, msg)
    if not extra_permission(db,user,box,'download'):raise HTTPException(403,'Download PEC non autorizzato')
    try:
        require_access(db,msg)
        raw = resolve_eml(msg.raw_path).read_bytes()
        require_access(db,msg,raw)
        parts = attachments(raw)
    except FileNotFoundError:
        raise HTTPException(404, 'EML non disponibile')
    if len(parts) > 100:
        raise HTTPException(413, 'Troppi allegati per il download multiplo')
    output, total = BytesIO(), 0
    used = set()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        for index, part in enumerate(parts):
            try: content = attachment_bytes(part)
            except ValueError: raise HTTPException(422,'RFC822 originale non estraibile')
            total += len(content)
            if total > 50 * 1024 * 1024:
                raise HTTPException(413, 'Gli allegati superano il limite ZIP di 50 MiB')
            base = safe_filename(part.get_filename() or f'allegato-{index + 1}')
            name = base
            while name in used:
                name = f'{index + 1}_{base}'
            used.add(name)
            archive.writestr(name, content)
            audit(db, 'message.download_attachment', user, request=request,
                  mailbox_id=msg.mailbox_id, message_id=msg.id,
                  details={'index': index, 'filename': base, 'bulk': True})
    audit(db, 'message.download_attachments_zip', user, request=request,
          mailbox_id=msg.mailbox_id, message_id=msg.id,
          details={'attachment_count': len(parts)})
    db.commit()
    return Response(content=output.getvalue(), media_type='application/zip', headers={
        'Content-Disposition': f'attachment; filename="{msg.id}-attachments.zip"',
        'X-Content-Type-Options': 'nosniff',
    })


@router.get('/{message_id}/receipts/{receipt_id}/eml')
def download_receipt(message_id: str, receipt_id: str, request: Request,
                     user: User = Depends(current_user), db: OrmSession = Depends(get_db)):
    from app.models import PecReceipt
    sent = db.get(Message, message_id)
    if not sent:
        raise HTTPException(404, 'Messaggio non trovato')
    box=permitted(db, user, sent)
    if not extra_permission(db,user,box,'download'):raise HTTPException(403,'Download PEC non autorizzato')
    if sent.direction != 'outbound':
        raise HTTPException(400, 'Messaggio non inviato')
    receipt = db.get(PecReceipt, receipt_id)
    if not receipt or receipt.outbound_message_id != sent.id:
        raise HTTPException(404, 'Ricevuta non trovata')
    inbound = db.get(Message, receipt.receipt_message_id)
    if not inbound or inbound.mailbox_id != sent.mailbox_id:
        raise HTTPException(404, 'Ricevuta non disponibile')
    try:
        path = resolve_eml(inbound.raw_path)
    except FileNotFoundError:
        raise HTTPException(404, 'EML della ricevuta non disponibile')
    audit(db, 'message.download_receipt', user, request=request,
          mailbox_id=sent.mailbox_id, message_id=sent.id,
          details={'receipt_id': receipt.id, 'receipt_type': receipt.receipt_type})
    db.commit()
    require_access(db,inbound)
    raw = path.read_bytes()
    require_access(db,inbound,raw)
    return Response(raw,media_type='message/rfc822',headers={'Content-Disposition':f'attachment; filename="{receipt.id}.eml"','Cache-Control':'no-store'})


from pydantic import BaseModel,Field
class ReplyTokenIn(BaseModel):
    token:str=Field(min_length=20,max_length=128)

@router.get('/{message_id}/reply-lease')
def reply_lease_state(message_id:str,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    msg=db.get(Message,message_id)
    if not msg:raise HTTPException(404,'Messaggio non trovato')
    permitted(db,user,msg)
    from app.services.reply_leases import metadata
    return {'reply_lock':metadata(db,[msg]).get(msg.id)}

@router.post('/{message_id}/reply-lease')
def acquire_reply(message_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.reply_leases import acquire
    return acquire(db,user,request,message_id)

@router.put('/{message_id}/reply-lease')
def renew_reply(message_id:str,data:ReplyTokenIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.reply_leases import renew
    return renew(db,user,request,message_id,data.token)

@router.post('/{message_id}/reply-lease/release')
def release_reply(message_id:str,data:ReplyTokenIn,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.reply_leases import release
    return release(db,user,request,message_id,data.token)

@router.post('/{message_id}/reply-lease/force-release')
def force_release_reply(message_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.reply_leases import release
    return release(db,user,request,message_id,None,force=True)

@router.post('/{message_id}/claim')
def claim_message(message_id:str,request:Request,user:User=Depends(current_user),db:OrmSession=Depends(get_db)):
    from app.services.reply_leases import claim
    return claim(db,user,request,message_id)
