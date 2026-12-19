"""Bounded spam scoring for new ordinary mail only."""
import re
from email.utils import parseaddr
from app.models import PlatformExtras
from app.services.auditing import audit
import ipaddress
import json
import math
import socket
from urllib3.exceptions import HTTPError
import dns.resolver
import requests
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Annotated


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


Weight = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]


class SpamPolicy(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scoring: bool = False
    threshold: float = Field(default=6, ge=0.1, le=100, allow_inf_nan=False)
    links: Weight = 2
    urgency: Weight = 2
    mismatch: Weight = 2
    attachment: Weight = 5
    dnsbl: Weight = 4
    zones: list[str] = Field(default_factory=list, max_length=3)
    rspamd: bool = False

    @field_validator('zones')
    @classmethod
    def validate_zones(cls, values):
        zones = normalize_list(values)
        if any('@' in zone or len(zone)>225 for zone in zones):
            raise ValueError('Invalid DNSBL zone')
        return zones


def peer_ip(header):
    # Only the first hop recorded by the receiving MTA, never deeper Received lines.
    part = re.split(r'\s+by\s+', header[:2048], maxsplit=1, flags=re.I)
    if len(part) == 2:
        match = re.search(r'\[([0-9.]{7,15})\]', part[0])
        if match:
            try:
                ip = ipaddress.IPv4Address(match[1])
                if ip.is_global and not ip.is_multicast:
                    return '.'.join(reversed(str(ip).split('.')))
            except ValueError:
                pass
    return None


def listed(peer, zone):
    try:
        replies = dns.resolver.resolve(f'{peer}.{zone}.', 'A', lifetime=1, search=False)
    except dns.resolver.NXDOMAIN:
        return False
    except (dns.exception.DNSException, OSError):
        return None
    # Ignore provider error answers, including 127.255.255.x.
    return any(re.fullmatch(r'127\.0\.0\.(?:[2-9]|1[01])', r.address) for r in replies)


def rspamd_score(raw):
    if len(raw) > 10 * 1024**2:
        return None
    try:
        address = ipaddress.IPv4Address(socket.gethostbyname('rspamd'))
        if not any(address in ipaddress.ip_network(cidr) for cidr in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
            return None
        with requests.Session() as session:
            session.trust_env = False
            with session.post(f'http://{address}:11333/checkv2', data=raw, timeout=(1, 3),
                              allow_redirects=False, stream=True) as response:
                if response.status_code != 200:
                    return None
                data = response.raw.read(65537)
                if len(data) > 65536:
                    return None
                score = json.loads(data)['score']
                if type(score) in (float, int) and -1000 <= score <= 1000 and math.isfinite(score):
                    return score
    except (HTTPError, requests.RequestException, ValueError, TypeError, KeyError, OSError, RecursionError):
        pass
    return None


def score_mail(policy, sender, subject, body, *, envelope=None, raw=None, reply_to=''):
    signals = {}
    unavailable = []
    text = (subject[:4096] + ' ' + body[:65536]).casefold()
    if text.count('http://') + text.count('https://') >= 4 or re.search(r'https?://(?:\d+\.){3}\d+\b', text):
        signals['links'] = policy.links
    if re.search(r'\b(?:urgent|urgente|verify your account|verifica il tuo account|password scaduta|claim your prize|hai vinto|conto bloccato)\b', text):
        signals['urgency'] = policy.urgency
    if envelope is not None:
        reply_to = str(envelope.get('Reply-To', ''))
        for index, part in enumerate(envelope.walk()):
            if index >= 200:
                break
            if (part.get_filename() or '').lower().endswith(('.exe','.scr','.js','.vbs','.bat','.cmd','.lnk','.iso','.docm','.xlsm')):
                signals['attachment'] = policy.attachment
                break
        peer = peer_ip(str(envelope.get('Received', '')))
        if peer and policy.dnsbl:
            for zone in policy.zones:
                hit = listed(peer, zone)
                if hit is None:
                    unavailable.append('dnsbl')
                elif hit:
                    signals['dnsbl'] = policy.dnsbl
                    break
        if policy.rspamd:
            score = rspamd_score(raw)
            if score is None:
                unavailable.append('rspamd')
            else:
                signals['rspamd'] = score
    def domain(value):
        return parseaddr(value)[1].casefold().rsplit('@', 1)[-1]
    if reply_to and domain(reply_to) != domain(sender):
        signals['mismatch'] = policy.mismatch
    total = round(sum(signals.values()), 4)
    return dict(score=total, threshold=policy.threshold, signals=signals, unavailable=unavailable,
                decision='spam' if total >= policy.threshold else 'neutral')


def apply_reputation(db, message, raw):
    cfg = db.get(PlatformExtras, 1)
    if not cfg or not cfg.reputation_enabled or message.workflow_state != 'unmanaged':
        return False
    from app.services.pec_transport import classify_transport
    from app.services.mime import parse_daticert_xml
    from app.services.mime_exact import parse_exact
    envelope = parse_exact(raw)
    if classify_transport(envelope, parse_daticert_xml) != 'ordinary':
        return False
    result = evaluate_sender(message.sender or '', cfg.reputation_allow, cfg.reputation_block)
    if result['decision'] == 'allow':
        return False
    if result['decision'] == 'block':
        details = {'policy':'local_blocklist','matched_entry':result['match']}
    else:
        policy = SpamPolicy(**(cfg.spam_policy or {}))
        if not policy.scoring:
            return False
        details = score_mail(policy, message.sender or '', message.subject or '', message.body_text or '',
                             envelope=envelope, raw=raw)
        audit(db, 'message.spam_scored', mailbox_id=message.mailbox_id, message_id=message.id, details=details)
        if details['decision'] != 'spam':
            return False
    message.workflow_state = 'spam'
    audit(db,'message.reputation_classified',mailbox_id=message.mailbox_id,message_id=message.id,details=details)
    return True
