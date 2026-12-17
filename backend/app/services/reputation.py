"""Local sender reputation lists, not external authentication or DNSBL."""
import re
from email.utils import parseaddr
from app.models import PlatformExtras
from app.services.auditing import audit
from app.services.mime import get_display_message


def normalize_list(values):
    result=[]
    for value in values:
        value=value.strip().casefold()
        if len(value)>254 or not re.fullmatch(r'(?:[a-z0-9.!#$%&\'*+/=?^_`{|}~-]+@)?(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',value):raise ValueError('Invalid sender reputation entry')
        if value not in result:result.append(value)
    return result


def evaluate_sender(value, allow, block):
    """Pure classifier shared by ingest and the administrative dry-run."""
    sender=parseaddr(value or '')[1].casefold()
    if '@' not in sender:return {'decision':'invalid','match':None}
    try:sender=normalize_list([sender])[0]
    except (ValueError,IndexError):return {'decision':'invalid','match':None}
    # An explicit address takes precedence within each list. Any allow wins.
    keys=(sender,sender.rsplit('@',1)[1])
    for key in keys:
        if key in allow:return {'decision':'allow','match':key}
    for key in keys:
        if key in block:return {'decision':'block','match':key}
    return {'decision':'neutral','match':None}


def apply_reputation(db,message,raw):
    cfg=db.get(PlatformExtras,1)
    if not cfg or not cfg.reputation_enabled or message.workflow_state!='unmanaged':return False
    from app.services.pec_transport import classify_transport
    from app.services.mime import parse_daticert_xml
    from app.services.mime_exact import parse_exact
    if classify_transport(parse_exact(raw), parse_daticert_xml) != 'ordinary':
        return False
    result=evaluate_sender(message.sender or '',cfg.reputation_allow,cfg.reputation_block)
    if result['decision']!='block':return False
    message.workflow_state='spam'
    audit(db,'message.reputation_classified',mailbox_id=message.mailbox_id,message_id=message.id,details={'policy':'local_blocklist','matched_entry':result['match']})
    return True
