"""Application-side AEAD and domain-separated blind indexes. No DB crypto key.
Version 1 uses the installation key; plaintext is never accepted on reads.
"""
from functools import lru_cache
import base64
import hashlib
import hmac
import json
import os
import re
from email.utils import parseaddr
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from sqlalchemy import JSON, Text, LargeBinary, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB
from app.config import get_settings

PREFIX = 'xp1:'
BINARY_PREFIX = b'XP1\0'


def key(domain):
    return _key(get_settings().app_encryption_key.strip(),domain)

@lru_cache(maxsize=32)
def _key(encoded,domain):
    raw = base64.b64decode(encoded, altchars=b'-_', validate=True)
    if len(raw) != 32:
        raise ValueError('Invalid application encryption key')
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b'XtraPEC/at-rest/v1', info=domain.encode()).derive(raw)


def seal_bytes(value, context):
    nonce = os.urandom(12)
    return BINARY_PREFIX + nonce + AESGCM(key('aead')).encrypt(nonce, bytes(value), context.encode())


def open_bytes(value, context):
    value = bytes(value)
    if not value.startswith(BINARY_PREFIX) or len(value) < 32:
        raise ValueError('PEC ciphertext missing or malformed')
    return AESGCM(key('aead')).decrypt(value[4:16], value[16:], context.encode())


def seal_value(value, context, kind='text'):
    if value is None:
        return None
    if kind == 'bytes':
        return seal_bytes(value, context)
    data = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode() if kind == 'json' else value.encode()
    return PREFIX + base64.urlsafe_b64encode(seal_bytes(data, context)).decode()


def open_value(value, context, kind='text'):
    if value is None:
        return None
    if kind == 'bytes':
        return open_bytes(value, context)
    if not isinstance(value, str) or not value.startswith(PREFIX):
        raise ValueError('PEC ciphertext missing or malformed')
    data = open_bytes(base64.b64decode(value[len(PREFIX):], altchars=b'-_', validate=True), context).decode()
    return json.loads(data) if kind == 'json' else data


class _Encrypted(TypeDecorator):
    cache_ok = True
    kind = 'text'
    def __init__(self, context):
        self.context = context
        super().__init__()
    def process_bind_param(self, value, dialect):
        return seal_value(value, self.context, self.kind)
    def process_result_value(self, value, dialect):
        return open_value(value, self.context, self.kind)


class EncryptedText(_Encrypted):
    impl = Text
    cache_ok = True


class EncryptedJSON(_Encrypted):
    impl = JSON
    kind = 'json'
    cache_ok = True


class EncryptedBytes(_Encrypted):
    impl = LargeBinary
    kind = 'bytes'
    cache_ok = True


FIELDS = {
    'message_comments': {'text': ('body',)},
    'messages': {'text': ('internet_message_id','rfc_thread_id','rfc_message_id','sender','subject','preview','body_text'), 'json': ('recipients','cc','bcc')},
    'drafts': {'text': ('subject','body_text','body_html','in_reply_to'), 'json': ('recipients','cc','bcc')},
    'draft_attachments': {'text': ('filename',)},
    'pec_receipts': {'text': ('original_message_id','recipient')},
    'audit_events': {'json': ('details',)},
    'email_outbox': {'text': ('to_address','subject','body')},
    'notifications': {'text': ('title',)},
    'bulk_campaigns': {'text': ('name','subject_template','body_template')},
    'bulk_recipients': {'text': ('email','subject','body'), 'json': ('variables',)},
    'bulk_attachments': {'text': ('recipient_email','filename'), 'bytes': ('content',)},
    'mail_signatures': {'text': ('name','body')},
}
INDEX_FIELDS = {
    'messages': ('internet_blind','rfc_blind','thread_blind','subject_blind','search_tokens','contact_tokens'),
    'pec_receipts': ('reference_blind',), 'bulk_recipients': ('email_blind',), 'bulk_attachments': ('email_blind',),
}
TOKEN_TYPE = JSON().with_variant(JSONB(), 'postgresql')


def blind(domain, value):
    if not value:
        return None
    return hmac.new(key('blind/'+domain), value.encode(), hashlib.sha256).hexdigest()


def normalize_id(value):
    return (value or '').strip().strip('<>').strip().casefold()


def normalize_subject(subject):
    value = (subject or '').strip()
    for _ in range(10):
        simplified = re.sub(r'^\s*(?:(?:POSTA\s+CERTIFICATA|CERTIFIED\s+MAIL|Re|Rif|Fw|Fwd|I)\s*:\s*)', '', value, flags=re.IGNORECASE).strip()
        if simplified == value:
            break
        value = simplified
    return ' '.join(value.casefold().split())


def word_tokens(value):
    return set(re.findall(r'[^\W_]+', value.casefold(), flags=re.UNICODE))


def contacts(row):
    addresses=set()
    sender=str(row.get('sender') or '').strip()
    _, addr=parseaddr(sender)
    if addr and '@' in addr:addresses.add(addr.casefold())
    # The provider envelope can contain the original sender in its display name.
    m=re.match(r'^\s*"?(?:per conto di:\s*)?([^\s<>"@]+@[^\s<>"@]+)"?\s+<posta-certificata@[^>]+>\s*$',sender,re.I)
    if m:addresses.add(m.group(1).casefold())
    for field in ('recipients','cc','bcc'):
        for address in row.get(field) or []:
            if isinstance(address,str):addresses.add(address.strip().casefold())
    return addresses


def derived(table, row):
    if table=='messages':
        doc=' '.join([str(row.get('subject') or '')[:4096],str(row.get('sender') or '')[:1024],json.dumps(row.get('recipients') or [],ensure_ascii=False)[:4096],str(row.get('body_text') or '')[:32768]])
        return dict(internet_blind=blind('rfc',normalize_id(row.get('internet_message_id'))),rfc_blind=blind('rfc',normalize_id(row.get('rfc_message_id'))),thread_blind=blind('rfc',normalize_id(row.get('rfc_thread_id'))),subject_blind=blind('subject',normalize_subject(row.get('subject'))),search_tokens=sorted(blind('word',w) for w in word_tokens(doc)),contact_tokens=sorted(blind('contact',a) for a in contacts(row) if a))
    if table=='pec_receipts':return {'reference_blind':blind('rfc',normalize_id(row.get('original_message_id')))}
    if table in ('bulk_recipients','bulk_attachments'):return {'email_blind':blind('bulk-address',(row.get('email' if table=='bulk_recipients' else 'recipient_email') or '').strip().casefold())}
    return {}
