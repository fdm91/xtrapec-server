import hashlib
"""Offline restore into a separately provisioned, isolated clone, never the live DB.
The operator must stop/fence all app processes, block network egress, and keep
an untouched copy of the target. The original APP_ENCRYPTION_KEY is required.
"""
import json, os, shutil, tempfile
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import select, update, delete, text, func
from app.database import Base, make_url as live_url
from app.config import get_settings
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from app.services.storage import StoredFile,decode_file,write_encrypted
from app.services.backup_format import extract_verified, decode_row, legacy_defaults, checked_selection, GROUPS, digest, safe_relative, source_file, space_check, SCHEMA, ENCRYPTED_SCHEMAS


def same_row(a,b):
    def norm(x):
        if isinstance(x,datetime):return x.replace(tzinfo=timezone.utc) if x.tzinfo is None else x.astimezone(timezone.utc)
        return x
    return all(norm(a[k])==norm(v) for k,v in b.items())


def isolated_target():
    """Use a dedicated operator-provisioned DB+volume, never a URL from UI/archive."""
    cfg=get_settings()
    if not cfg.backup_restore_enabled:raise ValueError('BackupRestoreDisabled')
    return validate_target(Path(cfg.backup_restore_url_file).read_text().strip(),cfg.backup_restore_root)


def validate_target(target_url, mail_root):
    cfg=get_settings();target=make_url(target_url);live=make_url(live_url())
    raw_root=Path(mail_root);root=raw_root.resolve()
    if raw_root.is_symlink():raise ValueError('BackupTargetInvalid')
    if target.get_backend_name()!='postgresql':raise ValueError('BackupTargetInvalid')
    # Enforce different database name even if server/host aliases differ.
    if target.database==live.database:raise ValueError('BackupTargetInvalid')
    for protected in (Path(cfg.storage_root).resolve(),Path(cfg.backup_root).resolve(),Path('/').resolve()):
        if protected==Path('/'):continue
        if root==protected or root.is_relative_to(protected) or protected.is_relative_to(root) or (root.exists() and protected.exists() and os.path.samefile(root,protected)):raise ValueError('BackupTargetInvalid')
    if root in (Path('/'),Path('/data'),Path('/recovery')):raise ValueError('BackupTargetInvalid')
    marker=root/'.xtrapec-isolated-restore'
    if not marker.is_file() or marker.is_symlink():raise ValueError('BackupIsolationMarkerMissing')
    import uuid
    value=str(uuid.UUID(marker.read_text().strip()))
    engine=create_engine(target,pool_pre_ping=True, hide_parameters=True)
    try:
        with engine.connect() as conn:
            if conn.scalar(text('SELECT current_database()'))!=target.database:raise ValueError('BackupTargetInvalid')
            if conn.scalar(text('SELECT marker FROM xtrapec_restore_target LIMIT 1'))!=value:raise ValueError('BackupIsolationMarkerMissing')
            if conn.scalar(text('SELECT version_num FROM alembic_version'))!=SCHEMA:raise ValueError('BackupCompatibilityInvalid')
    except BaseException:engine.dispose();raise
    return engine,root


def restore_into(engine, archive, mail_root, work_parent, groups=None):
    root=Path(mail_root).resolve();root.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='restore-',dir=work_parent) as temp:
        manifest,payload=extract_verified(Path(archive),Path(temp))
        selected=checked_selection(manifest['groups'] if groups is None else groups)
        if not set(selected)<=set(manifest['groups']):raise ValueError('BackupSelectionInvalid')
        tables={name for g in selected for name in GROUPS[g]} & set(manifest['tables'])
        created=[]; counts={}; db_work_done=False
        try:
            with engine.begin() as c:
                if c.dialect.name=='sqlite':c.exec_driver_sql('PRAGMA foreign_keys=ON')
                if c.scalar(text('SELECT version_num FROM alembic_version'))!=SCHEMA:raise ValueError('BackupCompatibilityInvalid')
                # Mode is immutable even on a logical merge. A fresh isolated target may adopt
                # the archive mode only with complete identity/mailbox/permission categories.
                mt=Base.metadata.tables['installation_mode']; old_mode=c.scalar(select(mt.c.mode).where(mt.c.id==1))
                archive_mode=manifest.get('installation_mode','enterprise')
                if old_mode is None and c.dialect.name!='sqlite':raise ValueError('BackupCompatibilityInvalid')
                if old_mode=='pending':
                    if archive_mode=='private' and not {'identities','mailboxes','permissions'}<=set(selected):raise ValueError('BackupCompatibilityInvalid')
                    if any(c.scalar(select(func.count()).select_from(Base.metadata.tables[n])) for n in ('users','mailboxes','mailbox_grants')):raise ValueError('BackupCompatibilityInvalid')
                    c.execute(update(mt).where(mt.c.id==1).values(mode=archive_mode))
                elif old_mode is not None and old_mode!=archive_mode:raise ValueError('BackupCompatibilityInvalid')
                if archive_mode=='private' and not {'identities','mailboxes','permissions'}<=set(selected):
                    # A subset touching ownership must not create unbound users or stale grants.
                    if {'identities','mailboxes','permissions'} & set(selected):raise ValueError('BackupCompatibilityInvalid')
                if 'signature_audiences' in tables:
                    signature_table=Base.metadata.tables['mail_signatures']; audience_table=Base.metadata.tables['signature_audiences']
                    wanted={}
                    with (payload/'tables/signature_audiences.jsonl').open(encoding='utf8') as inp:
                        for line in inp:
                            a=json.loads(line);wanted.setdefault(a['signature_id'],set()).add((a['scope'],a['principal_id']))
                    with (payload/'tables/mail_signatures.jsonl').open(encoding='utf8') as inp:
                        for line in inp:
                            a=json.loads(line);old=c.execute(select(signature_table.c.restricted).where(signature_table.c.id==a['id'])).first()
                            if old is not None:
                                current=set(tuple(v) for v in c.execute(select(audience_table.c.scope,audience_table.c.principal_id).where(audience_table.c.signature_id==a['id'])))
                                if old[0]!=a['restricted'] or current!=wanted.get(a['id'],set()):raise ValueError('BackupRecordConflict')
                # Apply only explicit groups. Foreign keys/unique constraints remain
                # enabled. Existing data is never deleted; conflicting identities fail.
                for table in Base.metadata.sorted_tables:
                    name=table.name
                    if name not in tables:continue
                    count=0
                    with (payload/'tables'/f'{name}.jsonl').open(encoding='utf8') as inp:
                        for line in inp:
                            row=decode_row(table,json.loads(line),manifest['schema'])
                            key=[col==row[col.name] for col in table.primary_key.columns]
                            old=c.execute(select(table).where(*key)).mappings().first()
                            if old and manifest['schema']!=SCHEMA:
                                # Do not silently erase newer composition restrictions on merge.
                                for field in legacy_defaults(name,manifest['schema']):row[field]=old[field]
                            if name in ('users','access_groups') and row.get('retired_at'):
                                row['active']=False
                                if name=='users':row['admin_disabled']=True
                            if name=='users':
                                if old and old['password_change_required'] and row['password_hash']==old['password_hash']:
                                    row['password_change_required']=True
                                row.update(ldap_cache_hash=None,ldap_cache_expires_at=None,failed_attempts=0,locked_until=None)
                                if old and old.get('totp_last_counter') is not None:row['totp_last_counter']=max(old['totp_last_counter'],row.get('totp_last_counter') or 0)
                                if old and old['is_owner'] and (not row['is_owner'] or row['role']!='admin' or not row['active'] or row['admin_disabled']):raise ValueError('BackupOwnerConflict')
                            if name=='passkeys' and old:row['sign_count']=max(old['sign_count'],row['sign_count'])
                            if name in ('mailboxes','mailbox_folders','mailbox_archive_folders') and 'messages' not in selected:
                                # Config-only restore: keep existing progress; new mailboxes start at fresh initial sync.
                                for field in ('uidvalidity','next_uid','initial_snapshot_uidvalidity','initial_snapshot_max_uid','initial_sync_completed_at','initial_sync_imported_count','initial_sync_managed_count','imported_count','last_sync_at','last_error','last_access_check_at','consecutive_access_failures'):
                                    if field in row:row[field]=old[field] if old else (1 if field=='next_uid' else 0 if field.endswith('count') or field=='consecutive_access_failures' else None)
                            if archive_mode=='private' and name=='mailbox_grants' and old and not same_row(dict(old),row):raise ValueError('BackupRecordConflict')
                            # Cannot replace signed historical evidence or PEC records on collision.
                            if old and (name in GROUPS['audit'] or name in GROUPS['messages']) and not same_row(dict(old),row):raise ValueError('BackupRecordConflict')
                            if old:c.execute(update(table).where(*key).values(**{k:v for k,v in row.items() if k not in table.primary_key.columns.keys()}))
                            else:c.execute(table.insert().values(**row))
                            count+=1
                    counts[name]=count
                if archive_mode=='enterprise':
                    grants=Base.metadata.tables['mailbox_grants']
                    if c.scalar(select(func.count()).select_from(grants).where(grants.c.private_binding)):raise ValueError('BackupCompatibilityInvalid')
                if archive_mode=='private':
                    t=Base.metadata.tables
                    users=t['users'];grants=t['mailbox_grants'];boxes=t['mailboxes']
                    if c.scalar(select(func.count()).select_from(users).where((users.c.account_source!='local') | ((users.c.role=='admin') & ~users.c.is_owner) | ~users.c.role.in_(['admin','operator']))):raise ValueError('BackupCompatibilityInvalid')
                    if c.scalar(select(func.count()).select_from(grants).where(~grants.c.private_binding)):raise ValueError('BackupCompatibilityInvalid')
                    if c.scalar(select(func.count()).select_from(boxes).where(boxes.c.mode!='shared')):raise ValueError('BackupCompatibilityInvalid')
                    if c.scalar(select(func.count()).select_from(users).where(users.c.role=='operator',~users.c.id.in_(select(grants.c.user_id)))):raise ValueError('BackupCompatibilityInvalid')
                    if c.scalar(select(func.count()).select_from(users).where(users.c.is_owner.is_(True)))!=1:raise ValueError('BackupCompatibilityInvalid')
                    for name,fields in [('messages',('assigned_to_user_id',)),('assignment_rules',('assign_user_id','assign_group_id')),('drafts',('shared_group_id',)),('mail_signatures',('group_id',))]:
                        table=t[name]
                        for field in fields:
                            if field in table.c and c.scalar(select(func.count()).select_from(table).where(table.c[field].is_not(None))):raise ValueError('BackupCompatibilityInvalid')
                    for n in ('access_groups','group_members','group_mailbox_grants','message_assignees','message_group_assignees','shared_contacts','api_tokens','bulk_campaigns'):
                        if c.scalar(select(func.count()).select_from(t[n])):raise ValueError('BackupCompatibilityInvalid')
                for relative,info in manifest['files'].items():
                    # Draft attachment paths are distinct from message EML paths.
                    is_draft=relative.startswith('drafts/')
                    if (is_draft and 'drafts_campaigns' not in selected) or (not is_draft and 'eml' not in selected):continue
                    dest=root/safe_relative(relative)
                    if not dest.resolve().is_relative_to(root) or dest.is_symlink():raise ValueError('BackupPathInvalid')
                    if dest.exists():
                        if not dest.is_file() or hashlib.sha256(StoredFile(root,relative).read_bytes()).hexdigest()!=info['sha256']:raise ValueError('BackupFileConflict')
                        continue
                    space_check(root,info['size']);dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                    stored=(payload/'files'/safe_relative(relative)).read_bytes()
                    raw=decode_file(stored,relative) if manifest['schema'] in ENCRYPTED_SCHEMAS else stored
                    if len(raw)!=info['size'] or hashlib.sha256(raw).hexdigest()!=info['sha256']:raise ValueError('BackupFileMismatch')
                    write_encrypted(root,relative,raw);created.append(dest)
                # Validate ALL file references, including existing data, before commit.
                for name,path_col,hash_col,size_col in [('messages','raw_path','eml_sha256','size_bytes'),('draft_attachments','stored_path',None,'size_bytes')]:
                    t=Base.metadata.tables[name]
                    if name not in tables and not ({'eml','drafts_campaigns'}&set(selected)):continue
                    cols=[t.c[path_col],t.c[size_col]]+([t.c[hash_col]] if hash_col else [])
                    for values in c.execute(select(*cols)):
                        raw=StoredFile(root,values[0]).read_bytes()
                        if len(raw)!=values[1] or (hash_col and values[2] and hashlib.sha256(raw).hexdigest()!=values[2]):raise ValueError('BackupFileMismatch')
                # Recovery safety overrides: never reactivate credentials/sessions,
                # automatic sync, campaign sends, or external delivery after rollback.
                for name in ('mobile_push_jobs','mobile_push_devices','sessions','login_challenges','browser_push_jobs','browser_push_subscriptions','email_outbox','storage_alert_state','message_reply_leases','rule_run_results','rule_run_items','rule_runs'):
                    c.execute(delete(Base.metadata.tables[name]))
                def force(name,**kwargs):c.execute(update(Base.metadata.tables[name]).values(**kwargs))
                force('api_tokens',revoked_at=datetime.now(timezone.utc))
                force('users',ldap_cache_hash=None,ldap_cache_expires_at=None)
                force('mailboxes',active=False);force('mailbox_archives',enabled=False);force('ldap_configuration',enabled=False);force('system_mail_settings',enabled=False)
                force('bulk_settings',enabled=False);force('integration_settings',push_enabled=False);force('log_policy',enabled=False,retention_days=0)
                # A restored journal is historical evidence, never authority to replay IMAP.
                pp=Base.metadata.tables['provider_retention_policies'];c.execute(update(pp).values(enabled=False,generation=pp.c.generation+1))
                pl=Base.metadata.tables['provider_retention_locations'];messages=Base.metadata.tables['messages']
                if c.scalar(select(func.count()).select_from(pl.join(messages,pl.c.message_id==messages.c.id)).where(pl.c.mailbox_id!=messages.c.mailbox_id)):raise ValueError('BackupRecordConflict')
                for old_state,new_state in (('delete_queued','delete_cancelled'),('restore_queued','deleted'),('delete_attempted','delete_uncertain'),('append_attempted','append_uncertain')):
                    c.execute(update(pl).where(pl.c.state==old_state).values(state=new_state,error_code='InterruptedByRestore',updated_at=datetime.now(timezone.utc)))
                c.execute(update(pl).values(session_id=None))
                job=Base.metadata.tables['backup_jobs'];c.execute(update(job).where(job.c.status.in_(['pending','running'])).values(status='failed',error='InterruptedByRestore',finished_at=datetime.now(timezone.utc)))
                campaign=Base.metadata.tables['bulk_campaigns'];c.execute(update(campaign).where(campaign.c.status.in_(['running','scheduled','paused','draft'])).values(status='cancelled'))
                recipient=Base.metadata.tables['bulk_recipients'];c.execute(update(recipient).where(recipient.c.status=='sending').values(status='unknown'));c.execute(update(recipient).where(recipient.c.status=='pending').values(status='cancelled'))
                msg=Base.metadata.tables['messages'];c.execute(update(msg).where(msg.c.delivery_status=='sending').values(delivery_status='unknown'))
                for row in c.execute(select(Base.metadata.tables['backup_plans'])).mappings():
                    settings=dict(row['settings']);settings['scheduled']=False;c.execute(update(Base.metadata.tables['backup_plans']).where(Base.metadata.tables['backup_plans'].c.id==row['id']).values(settings=settings))
                users=Base.metadata.tables['users']
                if not c.scalar(select(func.count()).select_from(users).where(users.c.role=='admin',users.c.active.is_(True),users.c.admin_disabled.is_(False))):raise ValueError('BackupNoAdministrator')
                if c.dialect.name=='sqlite' and c.exec_driver_sql('PRAGMA foreign_key_check').first():raise ValueError('BackupForeignKeyInvalid')
                db_work_done=True
        except BaseException:
            # If the database commit outcome is uncertain, preserve the copied files
            # and require the isolated clone to be discarded/inspected.
            if not db_work_done:
                for path in reversed(created):path.unlink(missing_ok=True)
            raise
    return {'groups':selected,'tables':counts,'created_files':len(created),'status':'restored_isolated','finished_at':datetime.now(timezone.utc).isoformat()}
