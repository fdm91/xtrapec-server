"""Read only a bounded, operator-owned host snapshot, never the container root.
The single coordinator records alert transitions atomically with notifications.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from sqlalchemy import select
from app.config import get_settings
from app.models import StorageAlertState, Notification, User, SystemMailSettings

ROLES = ('host', 'docker', 'mail', 'backup', 'postgres')
DISK_KINDS = ('disk_warning', 'disk_critical', 'disk_recovered')
TITLES = {
    'disk_warning': ("Spazio disco oltre l'80%", 'Disk usage above 80%'),
    'disk_critical': ("Spazio disco oltre il 90%", 'Disk usage above 90%'),
    'disk_recovered': ('Spazio disco rientrato sotto soglia', 'Disk usage back within threshold'),
}


def utc(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def severity(used, available):
    # Exact integer comparison, not the displayed rounded percentage.
    denominator = used + available
    if denominator <= 0:
        raise ValueError('empty filesystem')
    return 'critical' if used * 100 > denominator * 90 else 'warning' if used * 100 > denominator * 80 else 'normal'


def snapshot(cfg=None, now=None):
    cfg = cfg or get_settings()
    now = now or datetime.now(timezone.utc)
    result = {'state': 'disabled' if not cfg.host_storage_monitor_enabled else 'unavailable',
              'checked_at': None, 'filesystems': [], 'unavailable_roles': [],
              'database_mode': cfg.database_mode}
    if not cfg.host_storage_monitor_enabled:
        return result
    try:
        with Path(cfg.host_storage_snapshot).open('rb') as file:
            raw = file.read(65537)
        if len(raw) > 65536:
            raise ValueError('oversized snapshot')
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('schema') != 1:
            raise ValueError('schema')
        checked = datetime.fromisoformat(data['checked_at'])
        if checked.tzinfo is None or checked > now + timedelta(seconds=15):
            raise ValueError('timestamp')
        rows = data['filesystems']
        unavailable = data['unavailable_roles']
        if not isinstance(rows, list) or len(rows) > len(ROLES) or not isinstance(unavailable, list):
            raise ValueError('rows')
        seen = set()
        def accept_roles(roles):
            if not isinstance(roles, list) or not roles or any(type(x) is not str or x not in ROLES for x in roles):
                raise ValueError('roles')
            if len(roles) != len(set(roles)) or seen.intersection(roles):
                raise ValueError('duplicate roles')
            seen.update(roles)
        parsed = []
        for row in rows:
            roles = row['roles']; accept_roles(roles)
            total, used, available = (row[k] for k in ('total_bytes', 'used_bytes', 'available_bytes'))
            if any(type(x) is not int or not 0 <= x <= 2**63-1 for x in (total, used, available)) or total <= 0 or used+available > total:
                raise ValueError('byte counts')
            parsed.append({'roles': sorted(roles), 'total_bytes': total, 'used_bytes': used,
                           'available_bytes': available, 'used_percent': round(100*used/(used+available), 2),
                           'severity': severity(used, available)})
        if unavailable:
            accept_roles(unavailable)
        if 'host' not in seen:
            raise ValueError('host root not measured')
        if cfg.database_mode == 'external' and 'postgres' in seen:
            # A local collector cannot attest a remote database filesystem.
            raise ValueError('remote PostgreSQL must not be labelled local')
        result.update(checked_at=checked.isoformat(), filesystems=parsed,
                      unavailable_roles=sorted(unavailable),
                      state='stale' if now-checked > timedelta(seconds=180) else 'ready' if parsed else 'unavailable')
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, OverflowError):
        pass
    return result


def monitor_storage(db, *, now=None, cfg=None):
    cfg = cfg or get_settings()
    data = snapshot(cfg, now)
    if data['state'] != 'ready':
        return 0  # missing/stale measurements never produce a false recovery
    at = datetime.fromisoformat(data['checked_at'])
    transitions = 0
    from app.services.system_mail import enqueue, user_email_choices
    mail = db.get(SystemMailSettings, 1)
    for item in data['filesystems']:
        key = ','.join(item['roles'])
        state = db.get(StorageAlertState, key)
        if state is not None and utc(state.sample_at) >= at:
            continue
        previous = state.severity if state else 'normal'
        current = item['severity']
        if state is None:
            state = StorageAlertState(filesystem_key=key, severity=current, sample_at=at)
            db.add(state)
        else:
            state.severity, state.sample_at = current, at
        if current == previous:
            continue
        transitions += 1
        kind = {'normal':'disk_recovered','warning':'disk_warning','critical':'disk_critical'}[current]
        it, en = TITLES[kind]
        event_id = uuid4().hex
        for user in db.scalars(select(User).where(User.role=='admin', User.active.is_(True), User.admin_disabled.is_(False))):
            # Operational platform notices are admin-only, not mailbox notifications.
            db.add(Notification(user_id=user.id, kind=kind, title=it+' — '+key, in_app_visible=True))
            if mail and mail.enabled and mail.send_sync_errors and user.email and user_email_choices(db,user)['sync_errors']:
                english = user.locale == 'en'
                body = ('Check Administration > Monitoring. Filesystem roles: ' if english else 'Controllare Amministrazione > Monitoraggio. Ruoli filesystem: ') + key
                enqueue(db, key=f'storage:{event_id}:{user.id}', address=user.email,
                        subject=en if english else it, body=body, kind=kind, user_id=user.id)
    db.commit()
    return transitions


def retention_block(cfg):
    data = snapshot(cfg)
    if data['state'] != 'ready' or set(data['unavailable_roles']).intersection(('host','mail','docker','postgres')):
        return 'HostMonitorUnavailable'
    for disk in data['filesystems']:
        if set(disk['roles']).intersection(('host', 'mail', 'postgres', 'docker')):
            if disk['used_bytes'] > 19 * disk['available_bytes']:
                return 'HostStorageFull'
    return None


def monitor_retention(db, cfg):
    """Emit a single mandatory pair per active admin and incident."""
    from app.models import PROVIDER_TABLES, EmailOutbox
    from app.services.system_mail import policy_lock
    policy_lock(db, exclusive=True)
    policy = PROVIDER_TABLES.policy
    active = cfg.provider_retention_enabled and db.scalar(
        select(policy.c.mailbox_id).where(policy.c.enabled.is_(True)).limit(1))
    reason = retention_block(cfg) if active else None
    state = db.get(StorageAlertState, 'retention')
    if not reason:
        if state:
            db.delete(state)
        db.commit()
        return
    severity = 'full' if reason == 'HostStorageFull' else 'unavailable'
    if state and state.severity == severity:
        db.commit()
        return
    if not state:
        state = StorageAlertState(filesystem_key='retention')
        db.add(state)
    state.severity, state.sample_at = severity, datetime.now(timezone.utc)
    incident = uuid4().hex
    for user in db.scalars(select(User).where(User.role=='admin', User.active.is_(True), User.admin_disabled.is_(False))):
        if user.locale == 'en':
            cause = 'Disk usage above 95%' if severity == 'full' else 'Host disk monitoring unavailable'
            title = cause + '. Provider retention is paused until resolved.'
        else:
            cause = 'Disco oltre il 95%' if severity == 'full' else 'Monitoraggio disco host non disponibile'
            title = cause + '. Retention sul provider sospesa fino alla risoluzione del problema.'
        db.add(Notification(user_id=user.id, kind='retention_paused', title=title, in_app_visible=True))
        if user.email:
            db.add(EmailOutbox(dedupe_key=f'retention:{incident}:{user.id}', to_address=user.email,
                               subject=title, body=title, kind='retention_paused', user_id=user.id))
    db.commit()
