from app.services.pec_crypto import blind
"""Conservative PEC receipt *correlation*, NOT cryptographic verification.

Receipts are only linked when a real daticert.xml declares a known event and
its reference matches the Message-ID of a *sent* PEC in the SAME mailbox.
Unsigned or forged notification data must not be presented as legal proof.
"""
from email import policy
from email.parser import BytesParser
import xml.etree.ElementTree as ET
from sqlalchemy import select, func, or_
from app.models import Message, PecReceipt
from app.services.auditing import audit

RECEIPT_TYPES = {
    'accettazione', 'non-accettazione', 'avvenuta-consegna', 'errore-consegna',
    'preavviso-errore-consegna', 'presa-in-carico', 'rilevazione-virus'
}


def normalize_id(value: str | None) -> str:
    return (value or '').strip().strip('<>').strip().casefold()


def xml_local(tag: str) -> str:
    return tag.rsplit('}', 1)[-1].lower()


def extract_receipt(raw: bytes) -> dict | None:
    obj = BytesParser(policy=policy.default).parsebytes(raw)
    def local_parts(part):
        yield part
        if part.get_content_maintype()=='multipart':
            for child in part.iter_parts():
                yield from local_parts(child)
    for part in local_parts(obj):
        if part.is_multipart() or (part.get_filename() or '').lower() != 'daticert.xml':
            continue
        xml = part.get_payload(decode=True) or b''
        if len(xml) > 256000 or b'<!DOCTYPE' in xml.upper() or b'<!ENTITY' in xml.upper():
            return None
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            return None
        if xml_local(root.tag) != 'postacert':
            return None
        event = (root.get('tipo') or '').strip().lower()
        if event not in RECEIPT_TYPES:
            return None
        # X-Riferimento-Message-ID identifies the client Message-ID even when
        # the provider rewrites the PEC transport Message-ID.
        ref = str(obj.get('X-Riferimento-Message-ID', '')).strip()
        if not ref:
            ref = next((e.text or '' for e in root.iter() if xml_local(e.tag) == 'msgid'), '')
        # Delivery receipts designate the individual delivery in <consegna>;
        # the <destinatari> list can contain all original recipients. Never
        # choose the first of multiple addresses as delivery evidence.
        from email.utils import getaddresses
        def addresses(tag):
            return {a.strip().casefold() for _,a in getaddresses([e.text or '' for e in root.iter() if xml_local(e.tag)==tag])
                    if '@' in a and len(a)<=254}
        recipients = addresses('consegna') or addresses('destinatari')
        recipient = next(iter(recipients)) if len(recipients)==1 else ''
        return {'receipt_type': event,
                'original_message_id': ref[:998] or None,
                'recipient': recipient.strip().lower()[:254] or None}
    return None


def recalc_delivery(db, outbound):
    # Serialize receipt-derived changes against SMTP finalization.
    db.scalar(select(Message.id).where(Message.id==outbound.id).with_for_update())
    receipts = list(db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id == outbound.id)))
    expected = {address.casefold() for address in [*outbound.recipients, *outbound.cc, *outbound.bcc]}
    delivered = {r.recipient.casefold() for r in receipts
                 if r.receipt_type == 'avvenuta-consegna' and r.recipient}
    # A receipt lacking a recipient is NEVER sufficient to claim all deliveries.
    if any(r.receipt_type in {'non-accettazione', 'errore-consegna', 'rilevazione-virus'} for r in receipts):
        outbound.delivery_status = 'delivery_error'
    elif expected and expected.issubset(delivered):
        outbound.delivery_status = 'delivered'
    elif any(r.receipt_type == 'accettazione' for r in receipts):
        outbound.delivery_status = 'accepted'
    # No positive evidence: preserve previously recorded SMTP status.


def find_outbound(db, incoming, receipt):
    reference = normalize_id(receipt['original_message_id'])
    outbound = None
    if reference:
        # Only match outgoing messages belonging to the SAME mailbox. Provider
        # replies referencing unrecognized IDs remain unlinked for review.
        candidates = list(db.scalars(select(Message).where(
            Message.mailbox_id == incoming.mailbox_id,
            Message.direction == 'outbound',
            or_(Message.internet_blind==blind('rfc',reference),Message.rfc_blind==blind('rfc',reference))
        )))
        matches = [x for x in candidates if reference in {normalize_id(x.internet_message_id),normalize_id(x.rfc_message_id)}]
        outbound = matches[0] if len(matches)==1 else None
        if outbound and receipt['recipient'] and receipt['recipient'] not in {a.casefold() for a in [*outbound.recipients,*outbound.cc,*outbound.bcc]}:
            outbound = None
    return outbound


def correlate_inbound_receipt(db, incoming: Message, raw: bytes):
    if incoming.source_kind=='pst':return False
    receipt = extract_receipt(raw)
    if receipt is None:
        return False
    existing = db.scalar(select(PecReceipt).where(PecReceipt.receipt_message_id == incoming.id))
    if existing:
        if not existing.outbound_message_id:
            outbound = find_outbound(db, incoming, receipt)
            if outbound: reconcile_for_outbound(db, outbound)
        return False
    outbound = find_outbound(db, incoming, receipt)
    item = PecReceipt(receipt_message_id=incoming.id,
                      outbound_message_id=outbound.id if outbound else None, **receipt)
    db.add(item)
    db.flush()
    if outbound:
        recalc_delivery(db, outbound)
    audit(db, 'pec.receipt_observed', mailbox_id=incoming.mailbox_id, message_id=incoming.id,
          details={'receipt_type': item.receipt_type, 'outbound_message_id': item.outbound_message_id,
                   'signature_verified': False})
    return True


def recipient_statuses(outbound, receipts):
    """Observation only, no legal proof: exact per-recipient evidence."""
    expected = list(dict.fromkeys(a.casefold() for a in [*outbound.recipients,*outbound.cc,*outbound.bcc]))
    output=[]
    for recipient in expected:
        events = {r.receipt_type for r in receipts if r.recipient and r.recipient.casefold()==recipient}
        state = ('conflict' if 'avvenuta-consegna' in events and events & {'errore-consegna','non-accettazione','rilevazione-virus'}
                 else 'delivered' if 'avvenuta-consegna' in events
                 else 'delivery_error' if events & {'errore-consegna','non-accettazione','rilevazione-virus'}
                 else 'accepted' if 'accettazione' in events else 'no_evidence')
        output.append({'recipient':recipient,'status':state})
    return output


def reconcile_for_outbound(db, outbound: Message):
    """Link prior unmatched receipt observations to a unique exact outbound ID.
    Same mailbox, recipient consistency, no fuzzy subjects or status regression by SMTP.
    Caller commits with the imported message/cursor. Existing links are never overwritten.
    """
    if outbound.direction != 'outbound': return 0
    refs = {normalize_id(outbound.internet_message_id), normalize_id(outbound.rfc_message_id)} - {''}
    if not refs: return 0
    variants = {variant for ref in refs for variant in (ref, '<'+ref+'>')}
    from app.cli.reconcile_receipts import reconcile_one
    candidates = db.scalars(select(PecReceipt).join(Message, Message.id == PecReceipt.receipt_message_id).where(
        Message.mailbox_id == outbound.mailbox_id, Message.direction == 'inbound', Message.source_kind != 'pst',
        PecReceipt.outbound_message_id.is_(None), PecReceipt.reference_blind.in_([blind('rfc',ref) for ref in refs])).order_by(PecReceipt.id).limit(250)).all()
    linked = 0
    for receipt in candidates:
        # Re-parse the exact hash-verified EML, not merely stored metadata.
        if reconcile_one(db,receipt,apply=True)=='linked': linked+=1
    return linked
