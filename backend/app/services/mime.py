"""Safe MIME extraction for ordinary mail and Italian PEC transport envelopes.

The complete, unchanged transport EML remains stored separately. The embedded
postacert.eml is only a *view* and does not validate a provider's signature.
"""
from datetime import datetime, timezone
from email import policy
from email.message import Message
from email.parser import BytesParser
from email.utils import getaddresses, parsedate_to_datetime
from html.parser import HTMLParser
from app.services.html_preview import sanitize_html
import xml.etree.ElementTree as ET
import base64
from io import BytesIO
from PIL import Image
from app.services.mime_exact import parse_exact

BODY_LIMIT = 1_000_000
XML_LIMIT = 256_000
EMBEDDED_LIMIT = 50 * 1024 * 1024


def safe_addresses(header_values):
    return [addr for _display, addr in getaddresses(header_values) if addr]


class _TextFromHtml(HTMLParser):
    """Extract text without ever returning executable HTML to the browser."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'svg', 'iframe'):
            self.skip += 1
        elif tag in ('p', 'br', 'div', 'li', 'tr'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'svg', 'iframe') and self.skip:
            self.skip -= 1
        elif tag in ('p', 'div', 'li', 'tr'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _text_body(message: Message) -> str:
    for kind in ('plain', 'html'):
        part = message.get_body(preferencelist=(kind,))
        if part is None or part.get_content_disposition() == 'attachment':
            continue
        try:
            value = part.get_content()
        except (UnicodeError, LookupError, ValueError):
            continue
        if not isinstance(value, str):
            continue
        if kind == 'html':
            parser = _TextFromHtml()
            parser.feed(value[:BODY_LIMIT * 2]); parser.close()
            value = ''.join(parser.parts)
        return value[:BODY_LIMIT]
    return ''


def _html_body(message: Message) -> str | None:
    """Get a safe HTML rendition of the selected MIME original if one exists."""
    part = message.get_body(preferencelist=('html',))
    if part is None or part.get_content_disposition() == 'attachment':
        return None
    try:
        value = part.get_content()
    except (UnicodeError, LookupError, ValueError):
        return None
    if not isinstance(value, str) or not value.strip():
        return None
    return sanitize_html(value, _inline_images(message), allow_links=False)


def _inline_images(message: Message) -> dict:
    # Render only local CID raster images within the selected MIME original.
    # Normalize decoded pixels to PNG; no external fetches, SVG, or tracking.
    found, duplicate = {}, set()
    total = 0
    def local_parts(part):
        yield part
        if part.get_content_maintype()=='multipart':
            for child in part.iter_parts():
                yield from local_parts(child)
    for part in local_parts(message):
        cid = str(part.get('Content-ID','')).strip().strip('<>')
        if not cid or len(cid)>998 or part.get_content_type() not in {'image/png','image/jpeg','image/gif','image/webp'}:
            continue
        if cid in found or cid in duplicate:
            found.pop(cid,None);duplicate.add(cid);continue
        if len(found)>=20 or total>=500000:
            break
        raw = part.get_payload(decode=True) or b''
        if not raw or len(raw)>300000:
            continue
        try:
            with Image.open(BytesIO(raw),formats=['PNG','JPEG','GIF','WEBP']) as image:
                if image.width*image.height>2_000_000 or getattr(image,'is_animated',False):continue
                image.load(); out=BytesIO(); image.convert('RGBA').save(out,format='PNG')
            data = base64.b64encode(out.getvalue()).decode('ascii')
        except (OSError,ValueError,Image.DecompressionBombError):
            continue
        if len(data)>400000 or total+len(data)>500000:continue
        total+=len(data);found[cid]='data:image/png;base64,'+data
    return found


class _NoDtdTreeBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ET.ParseError('DTD prohibited')


def parse_daticert_xml(content: bytes):
    """Reject DTDs/entities at parser level, regardless of XML encoding."""
    if not content or len(content) > XML_LIMIT:
        return None
    try:
        return ET.fromstring(content, parser=ET.XMLParser(target=_NoDtdTreeBuilder()))
    except (ET.ParseError, UnicodeError, LookupError, ValueError):
        return None


def _is_transport(message: Message) -> bool:
    for part in message.walk():
        if part.is_multipart() or (part.get_filename() or '').casefold() != 'daticert.xml':
            continue
        content = part.get_payload(decode=True) or b''
        root = parse_daticert_xml(content)
        if root is not None and root.tag.rsplit('}', 1)[-1].lower() == 'postacert' and (root.get('tipo') or '').lower() == 'posta-certificata':
            return True
    return False


def attachment_bytes(part: Message) -> bytes:
    """Decode attachments including RFC822 parts whose payload is a Message list."""
    if part.get_content_type().lower() == 'message/rfc822':
        exact=getattr(part,'_xtrapec_exact_payload',None)
        if exact is None:raise ValueError('RFC822 originale non estraibile')
        return exact
    return part.get_payload(decode=True) or b''


def _nested_original(message: Message) -> Message | None:
    if not _is_transport(message):
        return None
    for part in message.walk():
        if (part.get_filename() or '').casefold() != 'postacert.eml':
            continue
        if part.get_content_type().lower() not in ('message/rfc822', 'application/octet-stream'):
            continue
        try: data = attachment_bytes(part)
        except ValueError: return None
        if data and len(data) <= EMBEDDED_LIMIT:
            try:
                return parse_exact(data)
            except (ValueError, TypeError):
                return None
    return None


def get_display_message(raw: bytes, *, include_html: bool = False) -> dict:
    """Return human-readable content, preserving transport evidence separately."""
    envelope = parse_exact(raw)
    original = _nested_original(envelope)
    from app.services.pec_transport import classify_transport
    selected = original or envelope
    body = _text_body(selected)
    return {
        'body_text': body,
        'body_html': _html_body(selected) if include_html else None,
        'preview': ' '.join(body.split())[:500],
        'is_pec_transport': original is not None,
        'transport_state': classify_transport(envelope, parse_daticert_xml),
        'original_subject': str(original.get('Subject', ''))[:10000] if original else None,
        'original_sender': str(original.get('From', ''))[:998] if original else None,
        'original_recipients': safe_addresses(original.get_all('To', [])) if original else [],
        'original_cc': safe_addresses(original.get_all('Cc', [])) if original else [],
    }


def parse_email(raw: bytes) -> dict:
    obj = parse_exact(raw)
    display = get_display_message(raw)
    date = datetime.now(timezone.utc)
    if obj.get('Date'):
        try:
            parsed = parsedate_to_datetime(str(obj['Date']))
            date = parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed
        except (TypeError, ValueError, IndexError):
            pass
    from app.services.threading import thread_metadata
    return {
        'transport_state': display['transport_state'],
        **thread_metadata(_nested_original(obj) or obj),
        'internet_message_id': str(obj.get('Message-ID', ''))[:998] or None,
        'sender': str(obj.get('From', ''))[:998],
        'recipients': safe_addresses(obj.get_all('To', [])),
        'cc': safe_addresses(obj.get_all('Cc', [])),
        'subject': str(obj.get('Subject', ''))[:10000],
        'body_text': display['body_text'],
        'preview': display['preview'],
        'received_at': date,
    }


def attachments(raw: bytes):
    obj = parse_exact(raw)
    result = []
    for part in obj.walk():
        # message/rfc822 parts can report is_multipart=True; they should still
        # be downloadable as postacert.eml, alongside original inner files.
        if part.is_multipart() and part.get_content_type().lower() != 'message/rfc822':
            continue
        if part.get_content_disposition() != 'attachment' and not part.get_filename():
            continue
        result.append(part)
    # Some providers encode postacert.eml as opaque octet-stream. In that
    # representation Message.walk() cannot descend into the original PEC.
    # Include its own attachments as separately downloadable parts without
    # rewriting the evidence envelope, and use the same index in the API.
    if any((p.get_filename() or '').casefold() == 'postacert.eml' and
           p.get_content_type().lower() == 'application/octet-stream' for p in result):
        original = _nested_original(obj)
        if original:
            for part in original.walk():
                if part.is_multipart() and part.get_content_type().lower() != 'message/rfc822':
                    continue
                if part.get_content_disposition() == 'attachment' or part.get_filename():
                    result.append(part)
    return result
