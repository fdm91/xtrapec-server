"""Single authority for controlled-mailbox message assignments and visibility."""
from fastapi import HTTPException
from sqlalchemy import select, and_, or_, delete, func
from app.dependencies import mailbox_permissions
from app.models import (AuditEvent, AccessGroup, GroupMailboxGrant, GroupMember, Mailbox, MailboxGrant, Message,
                        MessageAssignee, MessageGroupAssignee, PecReceipt, User)


def is_assigned(db, msg: Message, user: User) -> bool:
    if user.retired_at is not None:return False
    if msg.assigned_to_user_id == user.id:
        return True  # legacy assignment, preserved without backfill
    if db.scalar(select(MessageAssignee.id).where(
            MessageAssignee.message_id == msg.id, MessageAssignee.user_id == user.id)):
        return True
    return db.scalar(select(MessageGroupAssignee.id).join(
        AccessGroup, AccessGroup.id == MessageGroupAssignee.group_id).join(
        GroupMember, GroupMember.group_id == MessageGroupAssignee.group_id).join(
        GroupMailboxGrant, and_(GroupMailboxGrant.group_id == MessageGroupAssignee.group_id,
                                GroupMailboxGrant.mailbox_id == msg.mailbox_id)).where(
        MessageGroupAssignee.message_id == msg.id, GroupMember.user_id == user.id,
        AccessGroup.active.is_(True), AccessGroup.retired_at.is_(None),
        or_(GroupMailboxGrant.can_read.is_(True), GroupMailboxGrant.can_manage.is_(True)))) is not None


def assigned_principals(db, msg: Message) -> dict:
    """Current assignments, excluding logically retired identities; historical links remain."""
    users = set(db.scalars(select(MessageAssignee.user_id).join(User, User.id == MessageAssignee.user_id).where(
        MessageAssignee.message_id == msg.id, User.retired_at.is_(None))))
    if msg.assigned_to_user_id and db.scalar(select(User.id).where(User.id == msg.assigned_to_user_id, User.retired_at.is_(None))):
        users.add(msg.assigned_to_user_id)
    groups = set(db.scalars(select(MessageGroupAssignee.group_id).join(AccessGroup, AccessGroup.id == MessageGroupAssignee.group_id).where(
        MessageGroupAssignee.message_id == msg.id, AccessGroup.retired_at.is_(None))))
    return {'user_ids': sorted(users), 'group_ids': sorted(groups)}


def replace_assignments(db, box: Mailbox, msg: Message, *, user_ids: list[str], group_ids: list[str], allow_admin: bool=False):
    """Prevalidate every principal, then replace in one transaction. Caller commits."""
    from app.services.installation import require_enterprise
    require_enterprise(db)
    if not box.active or msg.mailbox_id != box.id or msg.direction not in ('inbound','outbound') or db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id == msg.id)):
        raise HTTPException(409, 'Assegnazioni disponibili solo per messaggi PEC operativi')
    # Serialize assignment replacements (including future claim operations).
    db.scalar(select(Message.id).where(Message.id == msg.id).with_for_update())
    db.refresh(msg)
    user_ids, group_ids = sorted(set(user_ids)), sorted(set(group_ids))
    before = assigned_principals(db, msg)
    for uid in user_ids:
        if uid in before['user_ids']:continue
        target = db.scalar(select(User).where(User.id==uid).with_for_update().execution_options(populate_existing=True))
        if not target or not target.active or target.retired_at is not None or not mailbox_permissions(db, target, box)[0]:
            raise HTTPException(422, 'Utente senza lettura autorizzata sulla casella')
        if target.role=='admin' and not allow_admin and uid not in before['user_ids']:
            raise HTTPException(409,'L’utente è amministratore e dispone già di piena visibilità delle caselle PEC.')
    for gid in group_ids:
        if gid in before['group_ids']:continue
        group = db.scalar(select(AccessGroup).where(AccessGroup.id==gid).with_for_update().execution_options(populate_existing=True))
        group_grant = db.scalar(select(GroupMailboxGrant).where(
            GroupMailboxGrant.group_id == gid, GroupMailboxGrant.mailbox_id == box.id))
        if not group or not group.active or group.retired_at is not None or not group_grant or not (group_grant.can_read or group_grant.can_manage):
            raise HTTPException(422, 'Gruppo senza lettura autorizzata sulla casella')
    old_users = {row.user_id: row for row in db.scalars(select(MessageAssignee).where(MessageAssignee.message_id == msg.id))}
    old_groups = {row.group_id: row for row in db.scalars(select(MessageGroupAssignee).where(MessageGroupAssignee.message_id == msg.id))}
    for uid, row in old_users.items():
        if uid not in user_ids: db.delete(row)
    for gid, row in old_groups.items():
        if gid not in group_ids: db.delete(row)
    # Retain the one-user legacy column for interoperability with older clients.
    msg.assigned_to_user_id = user_ids[0] if len(user_ids) == 1 and not group_ids else None
    for uid in set(user_ids) - old_users.keys():
        db.add(MessageAssignee(message_id=msg.id, user_id=uid))
    for gid in set(group_ids) - old_groups.keys():
        db.add(MessageGroupAssignee(message_id=msg.id, group_id=gid))
    db.flush()
    return before


def unassigned_predicate():
    """One SQL definition for operative unassigned work; retired links are historical."""
    return and_(~select(User.id).where(User.id == Message.assigned_to_user_id, User.retired_at.is_(None)).correlate(Message).exists(),
                ~select(MessageAssignee.id).join(User, User.id == MessageAssignee.user_id).where(MessageAssignee.message_id == Message.id, User.retired_at.is_(None)).correlate(Message).exists(),
                ~select(MessageGroupAssignee.id).join(AccessGroup, AccessGroup.id == MessageGroupAssignee.group_id).where(MessageGroupAssignee.message_id == Message.id, AccessGroup.retired_at.is_(None)).correlate(Message).exists())


def managed_controlled_scope(db, user):
    """No expansion of the existing message ACL; manager scope only."""
    query = select(Mailbox.id).where(Mailbox.active.is_(True), Mailbox.mode == 'controlled')
    if not user.active or user.admin_disabled or user.role == 'readonly': return query.where(False)
    if user.role == 'admin': return query
    direct = select(MailboxGrant.mailbox_id).where(MailboxGrant.user_id == user.id, MailboxGrant.can_manage.is_(True))
    grouped = select(GroupMailboxGrant.mailbox_id).join(GroupMember, GroupMember.group_id == GroupMailboxGrant.group_id).join(AccessGroup, AccessGroup.id == GroupMember.group_id).where(GroupMember.user_id == user.id, AccessGroup.active.is_(True), GroupMailboxGrant.can_manage.is_(True))
    return query.where(or_(Mailbox.id.in_(direct), Mailbox.id.in_(grouped)))


def assignment_metadata(db, messages):
    """Only call after ACL + pagination; bounded queries, no private profile fields."""
    inbound = {m.id: m for m in messages if m.direction in ('inbound','outbound')}
    result = {mid: {'assigned_users': [], 'assigned_groups': [], 'assigned_to_user_id': None} for mid in inbound}
    if not inbound: return result
    ids = list(inbound)
    direct = list(db.execute(select(MessageAssignee.message_id, User.id, User.first_name, User.last_name, User.username).join(User, User.id == MessageAssignee.user_id).where(MessageAssignee.message_id.in_(ids), User.retired_at.is_(None))))
    legacy_ids = {m.assigned_to_user_id for m in inbound.values() if m.assigned_to_user_id}
    legacy = {u.id: (u.first_name + ' ' + u.last_name).strip() or u.username for u in db.scalars(select(User).where(User.id.in_(legacy_ids), User.retired_at.is_(None)))} if legacy_ids else {}
    for mid, uid, first, last, username in direct:
        result[mid]['assigned_users'].append({'id':uid,'name':(first + ' ' + last).strip() or username})
    for mid, msg in inbound.items():
        uid = msg.assigned_to_user_id
        if uid and uid in legacy:
            result[mid]['assigned_to_user_id'] = uid
            if not any(x['id']==uid for x in result[mid]['assigned_users']):
                result[mid]['assigned_users'].append({'id':uid,'name':legacy[uid]})
    for mid, gid, name in db.execute(select(MessageGroupAssignee.message_id, AccessGroup.id, AccessGroup.name).join(AccessGroup, AccessGroup.id == MessageGroupAssignee.group_id).where(MessageGroupAssignee.message_id.in_(ids), AccessGroup.retired_at.is_(None))):
        result[mid]['assigned_groups'].append({'id':gid,'name':name})
    for value in result.values():
        for key in ('assigned_users','assigned_groups'): value[key].sort(key=lambda p: (p['name'].casefold(), p['id']))
    return result


def validate_forward(db,user,box,forward_message_id,reply_message_id=None):
    if not forward_message_id:return None
    if reply_message_id or not mailbox_permissions(db,user,box)[1]:
        raise HTTPException(403,'Inoltro non autorizzato')
    from app.routes.messages import permitted
    source=db.get(Message,forward_message_id)
    if not source:raise HTTPException(403,'Inoltro non autorizzato')
    permitted(db,user,source)
    from app.services.antivirus import require_access
    require_access(db, source)
    return source


def default_sent_assignments(db,box,msg,user,*,reply_message_id=None,forward_message_id=None,in_reply_to=None):
    """Persist audience before SMTP. Never infer old authors or copy unrelated groups.

    Group membership and mailbox read grant are both required at access time.
    Only ordinary new messages receive all eligible groups. A response/forward
    receives at most the sender's eligible groups explicitly assigned to its source.
    """
    if box.mode!='controlled':return
    groups=select(GroupMailboxGrant.group_id).join(GroupMember,GroupMember.group_id==GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(
        GroupMember.user_id==user.id,AccessGroup.active.is_(True),GroupMailboxGrant.mailbox_id==box.id,
        or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))
    origin_id=reply_message_id or forward_message_id
    if origin_id:
        # Forwarding from another mailbox never creates implicit sharing.
        origin=db.get(Message,origin_id)
        if not origin or origin.mailbox_id!=box.id or db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id==origin.id)):return
        groups=groups.where(GroupMailboxGrant.group_id.in_(select(MessageGroupAssignee.group_id).where(MessageGroupAssignee.message_id==origin_id)))
    elif in_reply_to:
        # Unknown origin must not expand audience.
        return
    for gid in set(db.scalars(groups)):
        db.add(MessageGroupAssignee(message_id=msg.id,group_id=gid))
    db.flush()


def rejection_metadata(db,user,messages,assignments,receipt_ids,locks):
    """Only the sole current principal may return a controlled inbound PEC to the queue.

    Returning an own assignment is a narrowly scoped operation, independent of
    general workflow permission; legacy global readonly remains read-only.
    Group membership and its grant must still be valid. Multiple independent
    assignments require a manager to avoid one operator withdrawing others' work.
    A completed response (replied_at) is historical, not an active reply lease.
    It must not prevent returning still-unmanaged work to the queue.
    """
    from app.services.installation import mode
    if not user.active or user.admin_disabled or user.retired_at is not None or user.role=='readonly' or mode(db)!='enterprise':return set()
    box_ids={m.mailbox_id for m in messages if m.direction=='inbound'}
    boxes={b.id:b for b in db.scalars(select(Mailbox).where(Mailbox.id.in_(box_ids),Mailbox.mode=='controlled',Mailbox.active.is_(True)))}
    eligible={bid for bid,b in boxes.items() if mailbox_permissions(db,user,b)[0]}
    groups=set(db.execute(select(GroupMailboxGrant.mailbox_id,GroupMailboxGrant.group_id).join(GroupMember,GroupMember.group_id==GroupMailboxGrant.group_id).join(AccessGroup,AccessGroup.id==GroupMember.group_id).where(GroupMember.user_id==user.id,AccessGroup.active.is_(True),AccessGroup.retired_at.is_(None),GroupMailboxGrant.mailbox_id.in_(eligible),or_(GroupMailboxGrant.can_read.is_(True),GroupMailboxGrant.can_manage.is_(True)))).all())
    result=set()
    for msg in messages:
        if msg.mailbox_id not in eligible or msg.direction!='inbound' or msg.workflow_state!='unmanaged' or msg.id in receipt_ids or msg.id in locks:continue
        metadata=assignments.get(msg.id,{})
        users=[p['id'] for p in metadata.get('assigned_users',[])]
        gids=[p['id'] for p in metadata.get('assigned_groups',[])]
        if (users==[user.id] and not gids) or (not users and len(gids)==1 and (msg.mailbox_id,gids[0]) in groups):result.add(msg.id)
    return result


def assignment_rejections(db,user,messages,assignments,receipt_ids):
    """Current rejection display for already-visible, paginated messages only.

    Reasons never enter ordinary operator responses. Existing audit retention is
    authoritative; no duplicate storage, backfill or workflow state change.
    """
    from app.services.installation import mode
    if not user.active or user.admin_disabled or user.retired_at is not None or user.role=='readonly' or mode(db)!='enterprise':return {}
    candidates={m.id:m for m in messages if m.direction=='inbound' and m.workflow_state=='unmanaged' and m.id not in receipt_ids and m.id in assignments and not assignments[m.id]['assigned_users'] and not assignments[m.id]['assigned_groups']}
    if not candidates:return {}
    scope=set(db.scalars(managed_controlled_scope(db,user).where(Mailbox.id.in_({m.mailbox_id for m in candidates.values()}))))
    candidates={mid:m for mid,m in candidates.items() if m.mailbox_id in scope}
    if not candidates:return {}
    actions=('message.assignment_rejected','message.assignments_changed','message.assigned','message.claimed','message.rule_applied')
    # First resolve the latest explicit assignment event per message. The existing
    # audit message/time index and page cap keep this bounded by visible IDs.
    ranked=select(AuditEvent.id.label('event_id'),func.row_number().over(partition_by=AuditEvent.message_id,order_by=(AuditEvent.at.desc(),AuditEvent.id.desc())).label('rank')).where(AuditEvent.message_id.in_(candidates),AuditEvent.action.in_(actions),AuditEvent.mailbox_id.in_(scope)).subquery()
    rows=db.execute(select(AuditEvent.message_id,AuditEvent.mailbox_id,AuditEvent.action,AuditEvent.actor_username,AuditEvent.details,User.first_name,User.last_name,User.retired_at).join(ranked,ranked.c.event_id==AuditEvent.id).outerjoin(User,User.id==AuditEvent.actor_user_id).where(ranked.c.rank<=32).order_by(AuditEvent.message_id,ranked.c.rank))
    result={};resolved=set()
    for mid,bid,action,username,details,first,last,retired in rows:
        if mid in resolved:continue
        if candidates[mid].mailbox_id!=bid:resolved.add(mid);continue
        if action=='message.rule_applied':
            applied=(details or {}).get('actions')
            # State/label-only runs do not erase the rejection. Unknown legacy
            # action details fail closed rather than resurrecting an old rejection.
            if isinstance(applied,list) and applied and all(a in ('state','label') for a in applied):continue
        resolved.add(mid)
        if action!='message.assignment_rejected':continue
        reason=(details or {}).get('note')
        if not isinstance(reason,str) or not reason.strip() or len(reason)>1000:continue
        actor=((first or '')+' '+(last or '')).strip() if retired is None else ''
        result[mid]={'actor':actor or username,'reason':reason}
    return result
