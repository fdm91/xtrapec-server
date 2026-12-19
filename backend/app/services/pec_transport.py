"""Conservative PEC envelope recognition; recognition alone cannot establish trust."""
from email.message import Message


def signed_envelope(message: Message) -> bool:
    return (message.get_content_type() == 'multipart/signed'
            and (message.get_param('protocol') or '').lower()
            in ('application/pkcs7-signature', 'application/x-pkcs7-signature'))


def envelope_kind(message: Message, parse_xml) -> tuple[str | None, bool]:
    xml_parts, original_parts = [], []
    stack = [message]
    for _ in range(250):
        if not stack:
            break
        part = stack.pop()
        # Do not inspect content of forwarded or attached messages.
        name = (part.get_filename() or '').casefold()
        if name == 'daticert.xml':
            xml_parts.append(part)
        elif name == 'postacert.eml':
            original_parts.append(part)
        elif part.get_content_maintype() == 'multipart':
            stack.extend(part.iter_parts())
    if stack:
        return None, True
    clues = bool(xml_parts or original_parts)
    if len(xml_parts) != 1:
        return None, clues
    try:
        root = parse_xml(xml_parts[0].get_payload(decode=True) or b'')
    except (ValueError, TypeError):
        return None, clues
    if root is None or root.tag.rsplit('}', 1)[-1].lower() != 'postacert':
        return None, clues
    kind = (root.get('tipo') or '').strip().casefold()
    if kind == 'posta-certificata' and len(original_parts) != 1:
        return None, clues
    return kind or None, clues


def classify_transport(message: Message, parse_xml) -> str:
    transport = message.get_all('X-Trasporto', [])
    receipt = message.get_all('X-Ricevuta', [])
    if len(transport) > 1 or len(receipt) > 1 or (transport and receipt):
        return 'anomalous'
    signed = signed_envelope(message)
    # Only the signed entity can supply the envelope metadata.
    entity = next(message.iter_parts(), message) if signed else message
    kind, clues = envelope_kind(entity, parse_xml)
    if not transport and not receipt and not clues:
        return 'ordinary'
    if not signed or not kind or message.defects:
        return 'anomalous'
    if transport and (str(transport[0]).strip().casefold() != 'posta-certificata' or kind != 'posta-certificata'):
        return 'anomalous'
    if receipt and (kind == 'posta-certificata' or str(receipt[0]).strip().casefold() != kind):
        return 'anomalous'
    return 'recognized_unverified'
