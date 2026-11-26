"""RFC 5322 conversation IDs, separate from unchanged envelope headers."""
import re

ID = re.compile(r'<([^<>\s]{1,996})>')


def identifiers(value):
    return [f'<{m}>' for m in ID.findall(str(value or '')[:16000]) if m.isascii() and '@' in m][:100]


def thread_metadata(message):
    own = identifiers(message.get('Message-ID'))
    refs = identifiers(message.get('References')) or identifiers(message.get('In-Reply-To'))
    return {'rfc_message_id': own[0] if own else None,
            'rfc_thread_id': refs[0] if refs else (own[0] if own else None)}


def metadata_from_raw(raw):
    from app.services.mime import _nested_original
    from app.services.mime_exact import parse_exact
    envelope = parse_exact(raw)
    return thread_metadata(_nested_original(envelope) or envelope)
