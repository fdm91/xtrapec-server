"""Personalised PEC campaigns, conservative queue and at-most-one SMTP attempt.

No automatic retries for an ambiguous result. A worker claims and commits each
recipient before connecting to SMTP; a crash therefore cannot replay a PEC.
"""
import base64
import csv
import io
import re
import zipfile
from datetime import datetime, timezone, timedelta
from email_validator import validate_email, EmailNotValidError
from fastapi import HTTPException
from sqlalchemy import func, select, update, or_
from app.models import BulkCampaign, BulkRecipient, BulkSettings, BulkAttachment, Mailbox, User
from app.dependencies import may_bulk_send
from app.services.auditing import audit

MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_ROWS = 2000
MAX_GENERATED_BYTES = 20 * 1024 * 1024  # Limit expansion of a template into the DB
MAX_COLUMNS = 40
KEY = re.compile(r'^[A-Za-z_][A-Za-z_0-9]*$')
PLACEHOLDER = re.compile(r'\{\{\s*([A-Za-z_][A-Za-z_0-9]*)\s*\}\}')


def normalize_headers(headers):
    keys = [re.sub(r'[^A-Za-z0-9_]', '_', str(v or '').strip()) for v in headers]
    if not keys or len(keys) > MAX_COLUMNS or any(not KEY.fullmatch(k) for k in keys):
        raise HTTPException(422, 'Intestazioni non valide: usare nomi di colonne alfanumerici')
    if len(set(x.casefold() for x in keys)) != len(keys):
        raise HTTPException(422, 'Intestazioni duplicate')
    return keys


def parse_source(source_format, content, raw_base64):
    if source_format == 'text':
        if not content or len(content.encode('utf-8')) > MAX_SOURCE_BYTES:
            raise HTTPException(413, 'Elenco destinatari vuoto o troppo grande')
        rows = [{'email': line.strip()} for line in content.splitlines() if line.strip()]
        return rows, ['email']
    try:
        raw = base64.b64decode(raw_base64 or '', validate=True)
    except Exception as exc:
        raise HTTPException(422, 'File non valido') from exc
    if not raw or len(raw) > MAX_SOURCE_BYTES:
        raise HTTPException(413, 'File vuoto o superiore a 2 MiB')
    if source_format == 'csv':
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeDecodeError:
            text = raw.decode('cp1252')
        try:
            dialect = csv.Sniffer().sniff(text[:4096], delimiters=',;\t')
        except csv.Error:
            dialect = csv.excel
        data = list(csv.reader(io.StringIO(text, newline=''), dialect))
        if not data:
            raise HTTPException(422, 'CSV vuoto')
        headers = normalize_headers(data[0])
        if len(data) - 1 > MAX_ROWS:
            raise HTTPException(413, 'Limite di 2000 destinatari per campagna')
        if any(len(row) != len(headers) for row in data[1:]):
            raise HTTPException(422, 'Numero di colonne CSV incoerente')
        rows = [dict(zip(headers, values)) for values in data[1:] if any(v.strip() for v in values)]
        return rows, headers
    if source_format == 'xlsx':
        if not raw.startswith(b'PK'):
            raise HTTPException(422, 'File XLSX non valido')
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as arc:
                files = arc.infolist()
                if len(files) > 250 or sum(x.file_size for x in files) > 25 * 1024 * 1024:
                    raise HTTPException(413, 'Documento XLSX non accettato: archivio espanso troppo grande')
                if any(x.flag_bits & 1 for x in files):
                    raise HTTPException(422, 'XLSX cifrato non supportato')
            from openpyxl import load_workbook
            book = load_workbook(io.BytesIO(raw), read_only=True, data_only=False, keep_links=False)
            try:
                sheet = book.active
                if sheet is None:
                    raise HTTPException(422, 'Excel senza foglio dati')
                if sheet.max_column and sheet.max_column > MAX_COLUMNS:
                    raise HTTPException(413, 'Limite di 40 colonne')
                if sheet.max_row and sheet.max_row > MAX_ROWS + 1:
                    raise HTTPException(413, 'Limite di 2000 destinatari')
                iterator = sheet.iter_rows(min_row=1, max_row=min(sheet.max_row or MAX_ROWS + 2, MAX_ROWS + 2),
                    max_col=min(sheet.max_column or MAX_COLUMNS, MAX_COLUMNS))
                first = next(iterator, None)
                if first is not None and any(c.data_type == 'f' for c in first):
                    raise HTTPException(422, 'Le formule Excel non sono consentite')
                if first is None:
                    raise HTTPException(422, 'Excel vuoto')
                headers = normalize_headers([cell.value for cell in first])
                rows = []
                for cells in iterator:
                    if len(rows) >= MAX_ROWS:
                        raise HTTPException(413, 'Limite di 2000 destinatari')
                    if any(cell.data_type == 'f' for cell in cells):
                        raise HTTPException(422, 'Le formule Excel non sono consentite nei destinatari')
                    values = [str(c.value if c.value is not None else '').strip() for c in cells[:len(headers)]]
                    if any(values): rows.append(dict(zip(headers, values)))
                return rows, headers
            finally:
                book.close()
        except HTTPException:
            raise
        except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
            raise HTTPException(422, 'File XLSX non leggibile') from exc
    raise HTTPException(422, 'Formato supportato: CSV, XLSX oppure testo')


def render_template(template, values, required, max_length):
    def get(match):
        key = match.group(1)
        if key not in values or not str(values[key]).strip():
            raise HTTPException(422, f'Placeholder {{{{{key}}}}} senza valore')
        return str(values[key]).strip()
    result = PLACEHOLDER.sub(get, template)
    if '{{' in result or '}}' in result or not result.strip() or len(result) > max_length:
        raise HTTPException(422, 'Template incompleto o troppo lungo')
    if '\r' in result or ('\n' in result and max_length == 998):
        raise HTTPException(422, 'Oggetto con caratteri di controllo non validi')
    return result


def prepare(source_format, content, source_base64, subject_template, body_template):
    if not subject_template or not body_template or len(subject_template) > 998 or len(body_template) > 200000:
        raise HTTPException(422, 'Oggetto e corpo obbligatori')
    rows, headers = parse_source(source_format, content, source_base64)
    if not 1 <= len(rows) <= MAX_ROWS:
        raise HTTPException(422, 'Inserire da 1 a 2000 destinatari')
    email_key = next((k for k in headers if k.casefold() in ('email','pec','destinatario')), None)
    if email_key is None:
        raise HTTPException(422, 'CSV/Excel: colonna email, pec o destinatario obbligatoria')
    required = set(PLACEHOLDER.findall(subject_template + '\n' + body_template))
    if not required.issubset(headers):
        raise HTTPException(422, 'Placeholder senza colonna: ' + ', '.join(sorted(required - set(headers))))
    seen = set()
    result = []
    expanded_size = 0
    for i, row in enumerate(rows, start=1):
        if any(len(v) > 2000 for v in row.values()):
            raise HTTPException(422, f'Riga {i}: valore troppo lungo')
        try:
            email = validate_email(row[email_key].strip(), check_deliverability=False).normalized.lower()
        except EmailNotValidError as exc:
            raise HTTPException(422, f'Riga {i}: indirizzo PEC non valido') from exc
        if email in seen:
            raise HTTPException(422, f'Riga {i}: indirizzo duplicato')
        seen.add(email)
        values = {k: str(v).strip() for k, v in row.items()}
        values[email_key] = email
        subject = render_template(subject_template, values, required, 998)
        body = render_template(body_template, values, required, 200000)
        expanded_size += len(subject.encode('utf-8')) + len(body.encode('utf-8'))
        if expanded_size > MAX_GENERATED_BYTES:
            raise HTTPException(413, 'Campagna troppo grande dopo la personalizzazione (massimo 20 MiB)')
        result.append({'ordinal': i, 'email': email, 'variables': values,
                       'subject': subject, 'body': body})
    return {'count': len(result), 'headers': headers, 'placeholders': sorted(required),
            'sample': [{'email': r['email'], 'subject': r['subject'], 'body': r['body'][:300]} for r in result[:5]],
            'rows': result}


MAX_CAMPAIGN_ATTACHMENT_BYTES = 20_000_000
MAX_CAMPAIGN_FILES = 100


def prepare_attachments(attachments, rows):
    """Explicit addresses, never filename/substring based matching. All validation precedes creation."""
    from app.services.outgoing import decode_attachment, MAX_FILES
    addresses = {r['email'] for r in rows}
    counts = {email: 0 for email in addresses}
    result, total, common = [], 0, 0
    if len(attachments) > MAX_CAMPAIGN_FILES:
        raise HTTPException(413, 'Troppi allegati nella campagna')
    # Bound encoded size before decoding or constructing multiple copies.
    if sum(len(a.content_base64) for a in attachments) > 26_667_068:
        raise HTTPException(413, 'Allegati campagna superiori a 20 MB')
    for a in attachments:
        target = a.recipient_email.strip().lower() if a.recipient_email else None
        if target is not None and target not in addresses:
            raise HTTPException(422, 'Destinatario allegato non presente nella campagna')
        name, media, content = decode_attachment(a)
        total += len(content)
        if total > MAX_CAMPAIGN_ATTACHMENT_BYTES:
            raise HTTPException(413, 'Allegati campagna superiori a 20 MB')
        if target is None: common += 1
        else: counts[target] += 1
        result.append(dict(recipient_email=target,filename=name,content_type=media,content=content))
    if any(n + common > MAX_FILES for n in counts.values()):
        raise HTTPException(422, 'Massimo cinque allegati per destinatario')
    return result


def files_for_recipient(db, campaign_id, email):
    from app.services.pec_crypto import blind
    return [(a.filename,a.content_type,a.content) for a in db.scalars(select(BulkAttachment).where(
        BulkAttachment.campaign_id==campaign_id,or_(BulkAttachment.recipient_email.is_(None),BulkAttachment.email_blind==blind('bulk-address',email.strip().casefold()))).order_by(BulkAttachment.id))]


def utc(value):
    if value is None: return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def stats(db, campaign):
    counts = dict(db.execute(select(BulkRecipient.status, func.count()).where(
        BulkRecipient.campaign_id == campaign.id).group_by(BulkRecipient.status)).all())
    return {'id': campaign.id, 'mailbox_id': campaign.mailbox_id, 'created_by_id': campaign.created_by_id,
            'name': campaign.name, 'status': campaign.status, 'recipient_count': campaign.recipient_count,
            'created_at': campaign.created_at, 'started_at': campaign.started_at,
            'completed_at': campaign.completed_at, 'scheduled_at': utc(campaign.scheduled_at), 'counts': counts}


def worker_once(db):
    """Process at most one recipient each call; safe even after abrupt process death.

    Caller owns the sole worker; conditional UPDATE adds defence in depth. Anything
    marked sending after a crash becomes unknown, never silently retried.
    """
    from app.services.outgoing import send_outbound
    from fastapi import HTTPException
    config = db.get(BulkSettings, 1)
    if not config or not config.enabled:
        return None
    now = datetime.now(timezone.utc)
    # A previous crash or a stale in-flight request must never be replayed.
    stuck = list(db.scalars(select(BulkRecipient).where(BulkRecipient.status == 'sending').with_for_update(skip_locked=True).limit(20)))
    for item in stuck:
        when = item.attempted_at
        if when and (when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when) < now - timedelta(minutes=3):
            item.status, item.error_type, item.finished_at = 'unknown', 'WorkerInterrupted', now
    if stuck:
        db.commit()
    campaigns = db.scalars(select(BulkCampaign).where(BulkCampaign.status.in_(['running','scheduled']), or_(BulkCampaign.scheduled_at.is_(None),BulkCampaign.scheduled_at <= now)).order_by(BulkCampaign.created_at).limit(30)).all()
    for candidate in campaigns:
        # Fresh row lock prevents parallel claim for the same campaign if a
        # second coordinator is accidentally started. Commit before SMTP.
        campaign=db.scalar(select(BulkCampaign).where(BulkCampaign.id==candidate.id).with_for_update(skip_locked=True).execution_options(populate_existing=True))
        if not campaign or campaign.status not in ('running','scheduled'):
            db.rollback();continue
        box, creator = db.get(Mailbox,campaign.mailbox_id), db.get(User,campaign.created_by_id) if campaign.created_by_id else None
        if not box or not box.active or not creator or not creator.active or not may_bulk_send(db,creator,box):
            campaign.status = 'paused'
            db.commit()
            continue
        if campaign.status == 'scheduled':
            changed = db.execute(update(BulkCampaign).where(BulkCampaign.id==campaign.id,BulkCampaign.status=='scheduled',BulkCampaign.scheduled_at<=now).values(status='running',started_at=campaign.started_at or now).execution_options(synchronize_session=False))
            if changed.rowcount!=1:
                db.rollback();continue
            audit(db,'bulk.schedule_started',creator,mailbox_id=box.id,details={'campaign_id':campaign.id})
            db.commit()
            campaign=db.scalar(select(BulkCampaign).where(BulkCampaign.id==candidate.id,BulkCampaign.status=='running').with_for_update(skip_locked=True).execution_options(populate_existing=True))
            if not campaign:db.rollback();continue
        last = campaign.last_attempt_at
        if last and (last.replace(tzinfo=timezone.utc) if last.tzinfo is None else last) + timedelta(seconds=max(10, config.min_interval_seconds)) > now:
            db.rollback();continue
        if db.scalar(select(BulkRecipient.id).where(BulkRecipient.campaign_id==campaign.id,BulkRecipient.status=='sending').limit(1)):
            db.rollback();continue
        recipient = db.scalar(select(BulkRecipient).where(BulkRecipient.campaign_id == campaign.id,
            BulkRecipient.status == 'pending').order_by(BulkRecipient.ordinal).limit(1))
        if not recipient:
            active = db.scalar(select(func.count()).select_from(BulkRecipient).where(
                BulkRecipient.campaign_id == campaign.id, BulkRecipient.status.in_(['pending','sending'])))
            if not active:
                bad = db.scalar(select(func.count()).select_from(BulkRecipient).where(
                    BulkRecipient.campaign_id == campaign.id,
                    BulkRecipient.status.in_(['unknown','error','partial'])))
                campaign.status='completed_with_errors' if bad else 'completed'
                campaign.completed_at=now
                db.commit()
            else:db.rollback()
            continue
        # Claim is durable before network I/O. No automatic retry even if worker dies.
        changed = db.execute(update(BulkRecipient).where(BulkRecipient.id == recipient.id,
            BulkRecipient.status == 'pending', select(BulkCampaign.id).where(BulkCampaign.id==campaign.id,BulkCampaign.status=='running').exists()).values(status='sending', attempted_at=now))
        if changed.rowcount != 1:
            db.rollback()
            continue
        campaign.last_attempt_at = now
        db.commit()
        recipient_id=recipient.id
        try:
            result = send_outbound(db,box,creator,None,to=[recipient.email],cc=[],bcc=[],
                subject=recipient.subject,body=recipient.body,files=files_for_recipient(db,campaign.id,recipient.email),campaign_recipient=recipient)
            final_status='submitted' if result['delivery_status']=='submitted' else 'partial'
            error_type=None
        except HTTPException as exc:
            db.rollback()
            # A linked 409 may be another in-flight attempt; never overwrite it.
            if exc.status_code==409:
                return recipient_id
            final_status='unknown' if exc.status_code>=500 else 'error'
            error_type='SMTPUnconfirmed' if exc.status_code>=500 else 'RequestInvalid'
        except Exception as exc:
            db.rollback()
            final_status='unknown';error_type=type(exc).__name__[:90]
        # Do not overwrite a recovery decision after the lock is released.
        db.execute(update(BulkRecipient).where(BulkRecipient.id==recipient_id,BulkRecipient.status=='sending').values(status=final_status,error_type=error_type,finished_at=datetime.now(timezone.utc)).execution_options(synchronize_session='fetch'))
        db.commit()
        return recipient_id
    return None
