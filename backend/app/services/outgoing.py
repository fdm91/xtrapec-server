"""Bounded, validated RFC 5322 composition, with no automatic SMTP retries."""
import base64
import binascii
import re
import smtplib
import uuid
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from fastapi import HTTPException
from app.schemas import AttachmentIn

MAX_ATTACHMENT = 20_000_000
MAX_ATTACHMENTS_TOTAL = 100_000_000
MAX_FILES = 5


def safe_filename(name: str) -> str:
    name = name.replace('\\', '/').split('/')[-1].strip().replace('\x00', '')
    name = re.sub(r'[\x00-\x1f\x7f]', '_', name)
    if not name or name in ('.', '..'):
        raise HTTPException(422, 'Nome allegato non valido')
    return name[:200]


def decode_attachment(item: AttachmentIn) -> tuple[str, str, bytes]:
    try:
        content = base64.b64decode(item.content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(422, 'Allegato non valido (base64)') from exc
    if not content or len(content) > MAX_ATTACHMENT:
        raise HTTPException(413, 'Allegato vuoto o superiore a 20 MB')
    content_type = item.content_type.lower().strip()
    if not re.fullmatch(r'[a-z0-9!#$&^_.+\-]+/[a-z0-9!#$&^_.+\-]+', content_type):
        content_type = 'application/octet-stream'
    return safe_filename(item.filename), content_type, content


def build_message(sender: str, to: list[str], cc: list[str], subject: str, body: str,
                  in_reply_to: str | None = None, files: list[tuple[str, str, bytes]] | None = None, body_html: str|None=None):
    if '\n' in subject or '\r' in subject or (in_reply_to and ('\r' in in_reply_to or '\n' in in_reply_to)):
        raise HTTPException(422, 'Header non valido')
    if not to or not subject.strip() or not body.strip():
        raise HTTPException(422, 'Destinatario, oggetto e corpo sono obbligatori')
    files = files or []
    if len(files) > MAX_FILES or sum(len(data) for _, _, data in files) > MAX_ATTACHMENTS_TOTAL:
        raise HTTPException(413, 'Allegati complessivi superiori a 100 MB')
    msg = EmailMessage()
    msg['From'] = sender
    msg['To'] = ', '.join(to)
    if cc:
        msg['Cc'] = ', '.join(cc)
    msg['Subject'] = subject
    msg['Date'] = formatdate(localtime=False)
    msg['Message-ID'] = make_msgid(domain=sender.split('@', 1)[1])
    if in_reply_to:
        msg['In-Reply-To'] = in_reply_to
        msg['References'] = in_reply_to
    msg.set_content(body)
    if body_html is not None:msg.add_alternative(body_html,subtype="html")
    for filename, media_type, content in files:
        maintype, subtype = media_type.split('/', 1)
        msg.add_attachment(content, maintype=maintype, subtype=subtype, filename=safe_filename(filename))
    return msg


def send_outbound(db, box, user, request, *, to, cc, bcc, subject, body,
                  in_reply_to=None, files=None, campaign_recipient=None,reply_message_id=None,reply_token=None,signature_id=None,body_html=None,forward_message_id=None,reply_mode=None):
    """Persist attempt and EML before SMTP; never silently retry ambiguous sends."""
    import hashlib
    from datetime import datetime, timezone
    from app.models import Message
    from app.serializers import message_out
    from app.services.storage import store_eml
    from app.services.auditing import audit
    from app.services.connections import smtp_connect

    from fastapi import HTTPException
    from app.dependencies import mailbox_permissions, may_bulk_send
    db.refresh(box);db.refresh(user)
    if not box.active or (campaign_recipient is not None and not may_bulk_send(db,user,box)):
        raise HTTPException(403,'Invio PEC non autorizzato')
    to, cc, bcc = [str(v) for v in to], [str(v) for v in cc], [str(v) for v in bcc]
    from app.services.reply_leases import authorize_send,begin_send,finish_send
    in_reply_to,lease=authorize_send(db,box,user,request,to,cc,bcc,in_reply_to,reply_message_id,reply_token)
    from app.services.assignments import validate_forward,default_sent_assignments
    forwarded=validate_forward(db,user,box,forward_message_id,reply_message_id)
    origin_id=reply_message_id or (forwarded.id if forwarded else None)
    origin_mailbox_id=box.id if reply_message_id else (forwarded.mailbox_id if forwarded else None)
    origin_action=('reply_all' if reply_mode=='reply_all' else 'reply') if reply_message_id else 'forward'
    operation_id = str(uuid.uuid4())

    def audit_origin(phase, actor, refused_count=None):
        # Record the operation on the explicitly authorized source, not on
        # inferred RFC ancestors. Do not copy recipient or message contents.
        if origin_id and origin_mailbox_id:
            details={'operation_id':operation_id}
            if refused_count is not None: details['refused_count']=refused_count
            audit(db, f'message.{origin_action}_{phase}', actor, request=request,
                  mailbox_id=origin_mailbox_id, message_id=origin_id, details=details)
    lease_id=lease.message_id if lease else None
    if campaign_recipient is not None:
        from sqlalchemy import select
        from app.models import BulkRecipient, BulkCampaign
        # One durable EML binding per claimed row, even if a caller accidentally
        # tries to execute the same claim twice. Hold the row lock until commit.
        claim=db.scalar(select(BulkRecipient).where(BulkRecipient.id==campaign_recipient.id).with_for_update().execution_options(populate_existing=True))
        campaign=db.get(BulkCampaign,claim.campaign_id,populate_existing=True) if claim else None
        if (not claim or claim.status!='sending' or claim.message_id is not None or not campaign
            or campaign.status!='running' or campaign.mailbox_id!=box.id or campaign.created_by_id!=user.id
            or [v.casefold() for v in to]!=[claim.email.casefold()] or cc or bcc
            or subject!=claim.subject or body!=claim.body):
            raise HTTPException(409,'Tentativo campagna non disponibile o già associato a un messaggio')
        campaign_recipient=claim
    from app.services.signatures import selected_signature,rendered_body
    body,body_html=rendered_body(body,selected_signature(db,user,box,signature_id),body_html,user=user)
    mime = build_message(box.email_address, to, cc, subject, body, in_reply_to, files,body_html)
    from app.services.threading import thread_metadata
    from app.services.antivirus import enabled as antivirus_enabled, require_clean, smtp_bytes
    scanned = antivirus_enabled()
    raw = smtp_bytes(mime) if scanned else mime.as_bytes()
    if scanned:
        require_clean(raw)
    recipients = list(dict.fromkeys([*to, *cc, *bcc]))
    msg = Message(mailbox_id=box.id, direction='outbound', sender=box.email_address,
                  recipients=to, cc=cc, bcc=bcc, internet_message_id=str(mime['Message-ID']),
                  subject=subject, body_text=body, preview=body[:500],
                  **thread_metadata(mime),
                  received_at=datetime.now(timezone.utc), created_by_id=user.id,
                  delivery_status='sending', size_bytes=len(raw), eml_sha256=hashlib.sha256(raw).hexdigest())
    db.add(msg)
    db.flush()
    default_sent_assignments(db,box,msg,user,reply_message_id=reply_message_id,forward_message_id=forward_message_id,in_reply_to=in_reply_to)
    msg.raw_path = store_eml(box.id, 'outbound', msg.id, raw)
    if campaign_recipient is not None:
        campaign_recipient.message_id = msg.id
    audit(db, 'message.send_started', user, request=request, mailbox_id=box.id,
          message_id=msg.id, details={'recipient_count': len(recipients), 'operation_id': operation_id if origin_id else None,
                                      'attachment_count': len(files or []),
                                      'bulk_campaign_id': campaign_recipient.campaign_id if campaign_recipient else None,
                                      'bulk_recipient_id': campaign_recipient.id if campaign_recipient else None})
    audit_origin('started', user)
    begin_send(lease)
    attempt_id=msg.id
    actor_id,mailbox_id=user.id,box.id
    db.commit()
    try:
        if campaign_recipient is not None:
            from sqlalchemy import select
            from app.models import BulkRecipient, BulkCampaign, BulkSettings
            claim=db.scalar(select(BulkRecipient).where(BulkRecipient.id==campaign_recipient.id).with_for_update().execution_options(populate_existing=True))
            campaign=db.get(BulkCampaign,campaign_recipient.campaign_id,populate_existing=True)
            conf=db.get(BulkSettings,1,populate_existing=True)
            db.refresh(box);db.refresh(user)
            if not claim or claim.status!='sending' or claim.message_id!=msg.id or not campaign or campaign.status!='running' or not conf or not conf.enabled or not box.active or not may_bulk_send(db,user,box):
                # Attempt is already durable; never requeue even if no SMTP call was made.
                raise OSError('Campaign claim no longer eligible')
        with smtp_connect(box) as connection:
            if scanned:
                refused = connection.sendmail(box.email_address, recipients, raw)
            else:
                refused = connection.send_message(mime, from_addr=box.email_address, to_addrs=recipients)
        from app.services.receipts import recalc_delivery
        from sqlalchemy import select
        db.scalar(select(Message.id).where(Message.id==msg.id).with_for_update())
        db.refresh(msg)
        msg.delivery_status = 'partial' if refused else 'submitted'
        recalc_delivery(db,msg)
        finish_send(db,lease_id,reply_token)
        if reply_message_id and not refused:
            origin=db.scalar(select(Message).where(Message.id==reply_message_id).with_for_update().execution_options(populate_existing=True))
            if origin and origin.direction=='inbound':origin.replied_at=datetime.now(timezone.utc)
        audit(db, 'message.smtp_submitted', user, request=request, mailbox_id=box.id,
              message_id=msg.id, details={'refused_count': len(refused)})
        audit_origin('partial' if refused else 'submitted', user, len(refused))
        db.commit()
    except Exception as exc:
        # Even a database failure after SMTP may follow provider acceptance.
        # The durable attempt ID is available without reading an expired ORM object.
        import logging
        from app.models import User
        from app.services.receipts import recalc_delivery
        from sqlalchemy import select
        try:
            db.rollback()
            current=db.scalar(select(Message).where(Message.id==attempt_id).with_for_update().execution_options(populate_existing=True))
            if current is not None and current.delivery_status=='sending':
                current.delivery_status='error' if isinstance(exc, smtplib.SMTPRecipientsRefused) else 'unknown'
                recalc_delivery(db,current)
                finish_send(db,lease_id,reply_token)
                audit(db,'message.smtp_failed' if isinstance(exc, smtplib.SMTPRecipientsRefused) else 'message.smtp_unconfirmed',db.get(User,actor_id),request=request,mailbox_id=mailbox_id,
                      message_id=attempt_id,details={'error_type':type(exc).__name__})
                audit_origin('failed' if isinstance(exc, smtplib.SMTPRecipientsRefused) else 'unconfirmed', db.get(User,actor_id))
                db.commit()
            else:
                # A lost commit acknowledgement must not overwrite confirmed evidence.
                db.rollback()
        except Exception as persist_error:
            try:db.rollback()
            except Exception:pass
            logging.getLogger(__name__).warning('SMTP outcome persistence failed: attempt=%s type=%s',attempt_id,type(persist_error).__name__)
        raise HTTPException(502, {'error': ('Destinatari rifiutati dal server SMTP' if isinstance(exc, smtplib.SMTPRecipientsRefused) else 'Esito SMTP incerto: verificare presso il gestore prima di ritentare'),
                                  'message_id': attempt_id}) from None
    return {**message_out(msg),'reply_message_id':reply_message_id if not refused else None, 'smtp_refused_count':len(refused), 'warning': 'Invio SMTP non equivale a ricevuta PEC valida'}
