"""Named, scoped signatures. HTML is sanitized at save AND send; no remote images."""
from html import escape
import re
from sqlalchemy import select,or_,and_
from fastapi import HTTPException
from app.models import MailSignature,PlatformExtras,GroupMember,AccessGroup,SignatureAudience
from app.services.html_preview import sanitize_html
from app.services.mime import _TextFromHtml
from app.dependencies import may_reply,mailbox_permissions


def personal_allowed(db):
    row=db.get(PlatformExtras,1)
    return bool(row and row.allow_personal_signatures)


def available_query(db,user,box,forced_id=None):
    groups=select(GroupMember.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True))
    audience=select(SignatureAudience.signature_id).where(or_(and_(SignatureAudience.scope=='user',SignatureAudience.principal_id==user.id),and_(SignatureAudience.scope=='group',SignatureAudience.principal_id.in_(groups))))
    mailbox_scope=and_(MailSignature.mailbox_id==box.id,or_(MailSignature.restricted.is_(False),MailSignature.id.in_(audience)))
    if forced_id:mailbox_scope=or_(mailbox_scope,and_(MailSignature.mailbox_id==box.id,MailSignature.id==forced_id,MailSignature.personal.is_(False)))
    return select(MailSignature).where(or_(mailbox_scope,MailSignature.group_id.in_(groups),MailSignature.user_id==user.id),or_(MailSignature.personal.is_(False),and_(MailSignature.user_id==user.id,personal_allowed(db))))


def signature_selection(db,user,box):
    from app.models import SignatureBinding
    rows=list(db.scalars(select(SignatureBinding).where(SignatureBinding.mailbox_id==box.id)))
    groups=set(db.scalars(select(GroupMember.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True))))
    specific=[r.signature_id for r in rows if r.scope=='user' and r.principal_id==user.id]
    group_ids=[r.signature_id for r in rows if r.scope=='group' and r.principal_id in groups]
    general=[r.signature_id for r in rows if r.scope=='all' and r.principal_id=='*']
    forced=set(specific or group_ids or general)
    if len(forced)>1:raise HTTPException(409,'Firme obbligatorie in conflitto: contattare l’amministratore')
    forced_id=next(iter(forced),None)
    default=None if forced_id else next((r.signature_id for r in rows if r.scope=='default' and r.principal_id==user.id),None)
    if default and not db.scalar(available_query(db,user,box).where(MailSignature.id==default)):default=None
    return {'forced_id':forced_id,'default_id':default}


def selected_signature(db,user,box,signature_id):
    forced=signature_selection(db,user,box)['forced_id']
    if forced:
        if signature_id and signature_id!=forced:raise HTTPException(403,'Firma obbligatoria per questa casella')
        signature_id=forced
    if not signature_id:return None
    if not box.active or not (mailbox_permissions(db,user,box)[1] or may_reply(db,user,box)):raise HTTPException(403,'Firma non disponibile')
    row=db.scalar(available_query(db,user,box,forced).where(MailSignature.id==signature_id))
    if not row:raise HTTPException(403,'Firma non disponibile')
    return row


# The only allowed dynamic fields are the sender's explicit identity/profile data.
PLACEHOLDER = re.compile(r'\$\{([A-Za-z][A-Za-z0-9_.-]{0,70})\}')
BASE_FIELDS = {'first_name','last_name','username','email','phone','mobile','fiscal_code','birth_date','address'}
ALIASES = {'nome':'first_name','cognome':'last_name','telefono':'phone','cellulare':'mobile','codice_fiscale':'fiscal_code','data_di_nascita':'birth_date','indirizzo':'address'}

def validate_template(format,body):
    for match in PLACEHOLDER.finditer(body):
        key=ALIASES.get(match.group(1),match.group(1))
        if key not in BASE_FIELDS and not re.fullmatch(r'custom\.[A-Za-z][A-Za-z0-9_.-]{0,63}',key):
            raise HTTPException(422,'Placeholder firma non valido')
    if '${' in PLACEHOLDER.sub('',body):raise HTTPException(422,'Placeholder firma non valido')
    if format=='html' and any('${' in tag for tag in re.findall(r'<[^>]*>',body)):
        raise HTTPException(422,'Placeholder consentiti solo nel testo della firma HTML')

def expand_template(format,body,user):
    validate_template(format,body)
    profile=user.profile or {}
    values={key:getattr(user,key,'') for key in ('first_name','last_name','username','email')}
    values.update({key:profile.get(key) for key in ('phone','mobile','fiscal_code','birth_date','address')})
    custom=profile.get('custom') or {}
    def resolve(match):
        key=ALIASES.get(match.group(1),match.group(1))
        value=str((custom.get(key[7:]) if key.startswith('custom.') else values.get(key)) or '')
        return escape(value) if format=='html' else value
    return PLACEHOLDER.sub(resolve,body)

def normalize_signature(format,body):
    clean=sanitize_html(body) if format=='html' else body
    if format=='html':
        parser=_TextFromHtml();parser.feed(clean);parser.close()
        plain=''.join(parser.parts).strip()
    else:plain=clean
    if not plain.strip():raise HTTPException(422,'Firma vuota')
    if len(clean)>16000 or len(plain)>16000:raise HTTPException(422,'Firma troppo lunga')
    return clean,plain


MAX_BODY = 200000


def normalize_body(body: str, body_html: str | None = None):
    """Server-generated plain alternative; never trust inconsistent client text."""
    if len(body)>MAX_BODY or (body_html is not None and len(body_html)>MAX_BODY):
        raise HTTPException(422,'Messaggio troppo lungo')
    if body_html is None:
        return body,None
    clean=sanitize_html(body_html)
    parser=_TextFromHtml();parser.feed(clean);parser.close()
    plain=''.join(parser.parts).strip()
    if len(clean)>MAX_BODY or len(plain)>MAX_BODY:
        raise HTTPException(422,'Messaggio troppo lungo')
    return plain,clean


def text_as_html(value):
    return '<div>'+escape(value).replace('\n','<br>')+'</div>'


def rendered_body(body,row,body_html=None,*,user=None):
    body,html=normalize_body(body,body_html)
    if row:
        template=row.body
        if user is not None and "${" in template:template=expand_template(row.format,template,user)
        clean,plain=normalize_signature(row.format,template)
        if html is not None or row.format=='html':
            html=(html if html is not None else text_as_html(body))+'<br>'+ (('<div>'+clean+'</div>') if row.format=='html' else text_as_html(plain))
        body=body+'\n\n'+plain
    if len(body)>216000 or (html is not None and len(html)>232000):raise HTTPException(422,'Messaggio troppo lungo')
    return body,html
