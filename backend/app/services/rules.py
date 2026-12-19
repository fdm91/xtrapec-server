"""Deterministic, bounded rules on new inbound PEC; explicit historical jobs reuse matching.

No untrusted regexes or network calls; first matching rule wins for each
exclusive action (assignee and status), labels may accumulate.
"""
from sqlalchemy import select
from fnmatch import fnmatchcase
from email.utils import parseaddr
import re
from fastapi import HTTPException
from app.models import AssignmentRule, MailboxGrant, MessageLabel, User, GroupMailboxGrant, AccessGroup, MessageGroupAssignee
from app.services.auditing import audit


MAX_NODES = 40
MAX_DEPTH = 7
FIELDS = {'subject', 'sender', 'recipient', 'sender_domain', 'recipient_domain', 'sender_address', 'size_bytes', 'body', 'all'}
OPERATORS = {'contains', 'not_contains', 'equals', 'starts_with', 'ends_with', 'wildcard', 'word', 'gte', 'lte', 'gt', 'lt'}


def validate_expression(node):
    """Whitelist-validated boolean AST, bounded against expensive malformed inputs."""
    budget = [0]
    def walk(obj, depth):
        budget[0] += 1
        if budget[0] > MAX_NODES or depth > MAX_DEPTH or not isinstance(obj, dict):
            raise ValueError('Condizioni troppo complesse (max 40 nodi / 7 livelli)')
        kind = obj.get('type')
        if kind in ('and', 'or'):
            if set(obj) != {'type', 'children'} or not isinstance(obj['children'], list) or not 1 <= len(obj['children']) <= 12:
                raise ValueError('Il gruppo AND/OR richiede da 1 a 12 condizioni')
            for child in obj['children']:
                walk(child, depth + 1)
        elif kind == 'not':
            if set(obj) != {'type', 'child'}:
                raise ValueError('La negazione richiede una condizione')
            walk(obj['child'], depth + 1)
        elif kind == 'condition':
            if set(obj) != {'type', 'field', 'operator', 'value'} or obj['field'] not in FIELDS or obj['operator'] not in OPERATORS or not isinstance(obj['value'], str) or not (1 if obj.get('field')=='size_bytes' else 2) <= len(obj['value'].strip()) <= 250:
                raise ValueError('Condizione non valida')
            if obj['field']=='size_bytes':
                if obj['operator'] not in ('gte','lte','gt','lt','equals') or not re.fullmatch(r'[0-9]{1,12}',obj['value'].strip()):raise ValueError('Condizione non valida')
            elif obj['operator'] in ('gte','lte','gt','lt'):raise ValueError('Condizione non valida')
        else:
            raise ValueError('Operatore logico non supportato')
    walk(node, 0)
    return node


def sender_header(message):
    """Use the archived original for PEC address rules, including historical runs."""
    if getattr(message, 'transport_state', None) not in ('verified', 'recognized_unverified'):
        return message.sender or ''
    import hashlib
    from app.services.storage import resolve_eml
    from app.services.mime import _nested_original
    from app.services.mime_exact import parse_exact
    digest = message.eml_sha256
    cached = getattr(message, '_rule_from', None)
    if cached and cached[0] == digest:
        return cached[1]
    raw = resolve_eml(message.raw_path).read_bytes()
    if not digest or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Invalid original digest')
    original = _nested_original(parse_exact(raw))
    value = str(original.get('From', ''))[:998] if original is not None else ''
    message._rule_from = (digest, value)
    return value


def expression_matches(node, message):
    fields = {'subject': message.subject or '', 'sender': message.sender or '',
              'body': (message.body_text or '')[:1000000]}
    kind = node['type']
    if kind == 'and':
        return all(expression_matches(c, message) for c in node['children'])
    if kind == 'or':
        return any(expression_matches(c, message) for c in node['children'])
    if kind == 'not':
        return not expression_matches(node['child'], message)
    value = node['value'].strip().casefold()
    if node['field']=='size_bytes':
        size=getattr(message,'size_bytes',None)
        if size is None:return False
        n=int(value)
        return {'gte':size>=n,'lte':size<=n,'gt':size>n,'lt':size<n,'equals':size==n}[node['operator']]
    if node['field']=='sender_address':
        haystacks=[parseaddr(sender_header(message))[1]]
    elif node['field'] in ('recipient','recipient_domain'):
        haystacks=[*(getattr(message,'recipients',None) or []),*(getattr(message,'cc',None) or []),*(getattr(message,'bcc',None) or [])]
    elif node['field']=='sender_domain':
        address=parseaddr(sender_header(message))[1]
        haystacks=[address.rsplit('@',1)[-1]] if '@' in address else []
    else:
        haystacks = [fields[node['field']]] if node['field'] != 'all' else list(fields.values())
    if node['field']=='recipient_domain':haystacks=[a.rsplit('@',1)[-1] for a in haystacks if '@' in a]
    def compare(hay):
        hay = hay.casefold()
        return {'contains': lambda: value in hay, 'not_contains': lambda: value not in hay,
                'equals': lambda: value == hay, 'starts_with': lambda: hay.startswith(value),
                'ends_with': lambda: hay.endswith(value),
                'wildcard': lambda: fnmatchcase(hay[:100000],value), 'word': lambda: re.search(r'(?<!\w)'+re.escape(value)+r'(?!\w)',hay[:100000]) is not None}[node['operator']]()
    return all(map(compare, haystacks)) if node['operator'] == 'not_contains' else any(map(compare, haystacks))


def rule_matches(rule, message):
    if rule.expression:
        return expression_matches(validate_expression(rule.expression), message)
    token = (rule.match_text or '').strip().casefold()
    if len(token) < 2:
        return False
    fields = {
        'subject': message.subject or '',
        'sender': message.sender or '',
        'body': (message.body_text or '')[:1000000],
    }
    if rule.match_field == 'all':
        return any(token in text.casefold() for text in fields.values())
    return token in fields.get(rule.match_field, '').casefold()


def apply_inbound_rules(db, message):
    rules = list(db.scalars(select(AssignmentRule).where(
        AssignmentRule.mailbox_id == message.mailbox_id,
        AssignmentRule.active.is_(True)).order_by(AssignmentRule.priority, AssignmentRule.id)))
    from app.services.installation import mode
    enterprise=mode(db)=='enterprise'
    assigned, classified = False, False
    used_labels = set()
    for rule in rules:
        if not rule_matches(rule, message):
            continue
        applied = []
        if enterprise and rule.assign_user_id and not assigned:
            target = db.scalar(select(User).where(User.id==rule.assign_user_id).with_for_update().execution_options(populate_existing=True))
            from app.dependencies import mailbox_permissions
            from app.models import Mailbox
            box = db.get(Mailbox, message.mailbox_id)
            if target and target.active and box and mailbox_permissions(db, target, box)[0]:
                message.assigned_to_user_id = target.id
                assigned = True
                applied.append('assignment')
        if enterprise and rule.assign_group_id and not assigned:
            group = db.scalar(select(AccessGroup).where(AccessGroup.id==rule.assign_group_id).with_for_update().execution_options(populate_existing=True))
            grant = db.scalar(select(GroupMailboxGrant).where(
                GroupMailboxGrant.group_id == rule.assign_group_id,
                GroupMailboxGrant.mailbox_id == message.mailbox_id))
            if group and group.active and grant and (grant.can_read or grant.can_manage):
                db.add(MessageGroupAssignee(message_id=message.id, group_id=group.id))
                assigned = True
                applied.append('group_assignment')
        if rule.state and not classified:
            message.workflow_state = rule.state
            classified = True
            applied.append('state')
        if rule.label_id and rule.label_id not in used_labels:
            db.add(MessageLabel(message_id=message.id, label_id=rule.label_id))
            used_labels.add(rule.label_id)
            applied.append('label')
        if applied:
            audit(db, 'message.rule_applied', mailbox_id=message.mailbox_id,
                  message_id=message.id,
                  details={'rule_id': rule.id, 'actions': applied})
        if rule.stop_processing:
            break
    return bool(assigned or classified or used_labels)
