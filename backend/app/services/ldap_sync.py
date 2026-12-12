"""LDAP reconciliation with fail-closed bulk-change thresholds and optional nesting."""
from datetime import datetime, timezone
from sqlalchemy import select, or_
from app.models import AccessGroup, GroupMember, User, LdapConfiguration
from copy import deepcopy
from app.services.ldap_directory import _scalar, _list
from app.services.auditing import audit
from app.services.ldap_cache import clear_cache
from datetime import date


class StaleDirectorySnapshot(Exception):
    pass


def configuration_snapshot(config):
    # Capture immutable values before remote I/O; no bind secret is logged.
    def value(column):
        v=getattr(config,column.name)
        if isinstance(v,datetime):
            return v.replace(tzinfo=timezone.utc) if v.tzinfo is None else v.astimezone(timezone.utc)
        return deepcopy(v)
    return tuple(value(c) for c in LdapConfiguration.__table__.columns)


def lock_current_configuration(db,snapshot):
    config=db.get(LdapConfiguration,1,with_for_update=True,populate_existing=True)
    if not config or not config.enabled or configuration_snapshot(config)!=snapshot:
        raise StaleDirectorySnapshot()
    return config


def resolved_members(group_dn, group_data, imported_by_dn, *, nested, max_depth=15):
    """Cycle-safe transitive closure; group and user DNs compared case-insensitively."""
    members = set()
    seen = set()
    def visit(dn, depth):
        key = dn.casefold()
        if key in seen or depth > max_depth:
            return
        seen.add(key)
        entry = group_data.get(key)
        if entry is None:
            return
        for member_dn in entry['members']:
            mkey = member_dn.casefold()
            if mkey in imported_by_dn:
                members.add(imported_by_dn[mkey].id)
            elif nested and mkey in group_data:
                visit(member_dn, depth + 1)
    visit(group_dn, 0)
    return members


def reconcile_directory(db, config, directory_users, directory_groups, *, actor=None, request=None):
    if not directory_users:
        raise ValueError('LDAP returned no users; no changes applied')
    # Preflight raw scoped data before any database changes. Invalid directory
    # output must not deactivate most of a real company by accident.
    valid = []
    skipped = 0
    for entry in directory_users:
        dn = str(entry.get('dn', '')).strip()
        username = _scalar(entry, config.username_attribute).lower()
        email = _scalar(entry, config.email_attribute).lower()
        firstname = _scalar(entry, config.first_name_attribute)
        lastname = _scalar(entry, config.last_name_attribute)
        if not dn or not username or not email or not firstname or not lastname or '@' not in email:
            skipped += 1
            continue
        profile={'custom':{}}
        for key,attribute in (config.profile_attribute_mapping or {}).items():
            val=_scalar(entry,attribute)
            if key.startswith('custom.'):profile['custom'][key[7:]]=val[:500]
            elif key=='birth_date':
                try:profile[key]=date.fromisoformat(val).isoformat() if val else None
                except ValueError:profile[key]=None
            else:profile[key]=val[:500 if key=='address' else 64]
        valid.append((dn, username, email, firstname, lastname,profile))
    if len(valid) < config.min_sync_users:
        raise ValueError('LDAP result below minimum expected user count')
    incoming_dn = {dn.casefold() for dn, *_ in valid}
    existing_ldap = list(db.scalars(select(User).where(User.account_source == 'ldap').with_for_update()))
    missing_active = [u for u in existing_ldap if u.active and u.ldap_dn and u.ldap_dn.casefold() not in incoming_dn]
    percent = 100 * len(missing_active) / max(1, len([u for u in existing_ldap if u.active]))
    if missing_active and percent > config.max_deletion_percent:
        raise ValueError('LDAP sync would deactivate too many users; blocked')
    groups_raw = {}
    for entry in directory_groups:
        dn = str(entry.get('dn','')).strip()
        name = _scalar(entry, config.group_name_attribute)
        if dn and name:
            groups_raw[dn.casefold()] = {'dn': dn, 'name': name,
                'members': _list(entry, config.group_member_attribute)}
    previous_groups = list(db.scalars(select(AccessGroup).where(
        AccessGroup.source == 'ldap', AccessGroup.active.is_(True))))
    lost_groups = [g for g in previous_groups if not g.external_id or g.external_id.casefold() not in groups_raw]
    if lost_groups and (not groups_raw or 100 * len(lost_groups) / len(previous_groups) > config.max_deletion_percent):
        raise ValueError('LDAP group search differs too much from previous sync; blocked')
    imported_by_dn = {}
    for dn, username, email, firstname, lastname,profile in valid:
        user = db.scalar(select(User).where(User.account_source == 'ldap', User.ldap_dn == dn))
        if user is None:
            conflict = db.scalar(select(User).where(or_(User.username == username, User.email == email)))
            if conflict:
                skipped += 1
                continue
            user = User(username=username,email=email,first_name=firstname,last_name=lastname,
                        role='operator',account_source='ldap',ldap_dn=dn,password_hash='',profile=profile)
            db.add(user)
            db.flush()
        else:
            if user.retired_at:
                skipped+=1;continue
            conflict=db.scalar(select(User.id).where(User.id!=user.id,or_(User.username==username,User.email==email)))
            if conflict:
                skipped+=1;clear_cache(user);continue
            if user.username!=username or user.email!=email:clear_cache(user)
            user.username,user.email=username,email
            user.first_name,user.last_name,user.profile=firstname,lastname,profile
            user.active=not user.admin_disabled
        imported_by_dn[dn.casefold()] = user
    if config.disable_missing_users and any(u.role=='admin' and not u.is_owner for u in missing_active):
        removed={u.id for u in missing_active if not u.is_owner}
        admins=list(db.scalars(select(User).where(User.role=='admin',User.active.is_(True))))
        if not any(u.id not in removed for u in admins):raise ValueError('LDAP sync would disable the last administrator')
    for user in missing_active:
        clear_cache(user)
        if config.disable_missing_users and not user.is_owner:
            user.active=False  # Never delete identities or audit history.
            from sqlalchemy import delete,update
            from app.models import Session,LoginChallenge,ApiToken
            db.execute(delete(Session).where(Session.user_id==user.id))
            db.execute(delete(LoginChallenge).where(LoginChallenge.user_id==user.id))
            db.execute(update(ApiToken).where(ApiToken.created_by_id==user.id,ApiToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc)))
    active_group_ids = []
    for key, info in groups_raw.items():
        group = db.scalar(select(AccessGroup).where(AccessGroup.external_id == key))
        if not group:
            group = AccessGroup(name=info['name'], source='ldap', ldap_dn=info['dn'], external_id=key)
            db.add(group)
            db.flush()
        else:
            group.name = info['name']
            group.active = group.retired_at is None
        active_group_ids.append(group.id)
        members = resolved_members(info['dn'], groups_raw, imported_by_dn,
                                   nested=config.nested_groups_enabled)
        old = list(db.scalars(select(GroupMember).where(GroupMember.group_id == group.id)))
        existing = {m.user_id for m in old}
        for member in old:
            if member.user_id not in members:
                db.delete(member)
        for uid in members - existing:
            db.add(GroupMember(group_id=group.id, user_id=uid))
    for group in db.scalars(select(AccessGroup).where(AccessGroup.source == 'ldap')):
        if group.id not in active_group_ids:
            group.active = False
    config.last_sync_at = datetime.now(timezone.utc)
    config.last_sync_user_count = len(imported_by_dn)
    config.last_sync_error = None
    audit(db, 'ldap.synced', actor, request=request, details={
        'users':len(imported_by_dn), 'groups':len(active_group_ids),
        'skipped':skipped, 'disabled_users':len(missing_active) if config.disable_missing_users else 0,
        'nested_groups':config.nested_groups_enabled})
    db.commit()
    return {'users':len(imported_by_dn),'groups':len(active_group_ids),'skipped':skipped}
