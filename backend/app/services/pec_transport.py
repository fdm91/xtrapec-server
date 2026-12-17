"""Conservative PEC envelope recognition. Recognition is not signature or provider trust."""
from email.message import Message


def classify_transport(message: Message, parse_xml) -> str:
    transport = message.get_all('X-Trasporto', [])
    receipt = message.get_all('X-Ricevuta', [])
    claims = bool(transport or receipt)
    if len(transport) > 1 or len(receipt) > 1 or (transport and receipt):
        return 'anomalous'
    signed = (message.get_content_type() == 'multipart/signed'
              and (message.get_param('protocol') or '').lower() in ('application/pkcs7-signature', 'application/x-pkcs7-signature'))
    xml_parts, original_parts = [], []
    stack = [message]
    visited = 0
    while stack:
        part = stack.pop()
        visited += 1
        if visited > 250:
            return 'unknown'
        # Never inspect content of forwarded/attached messages.
        name = (part.get_filename() or '').casefold()
        if name == 'daticert.xml':
            xml_parts.append(part)
        elif name == 'postacert.eml':
            original_parts.append(part)
        elif part.get_content_maintype() == 'multipart':
            stack.extend(part.iter_parts())
    if not claims:
        return 'anomalous' if xml_parts else 'ordinary'
    if not signed or len(xml_parts) != 1 or message.defects:
        return 'anomalous'
    try:
        root = parse_xml(xml_parts[0].get_payload(decode=True) or b'')
    except (ValueError, TypeError):
        return 'anomalous'
    if root is None or root.tag.rsplit('}', 1)[-1].lower() != 'postacert':
        return 'anomalous'
    kind = (root.get('tipo') or '').casefold()
    if transport:
        if str(transport[0]).strip().casefold() != 'posta-certificata' or kind != 'posta-certificata' or len(original_parts) != 1:
            return 'anomalous'
    elif not kind or kind == 'posta-certificata' or str(receipt[0]).strip().casefold() != kind:
        return 'anomalous'
    # A syntactically plausible signed envelope is still forgeable; trust is
    # never promoted without cryptographic and provider-chain validation.
    return 'recognized_unverified'
