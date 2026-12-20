"""Selective, authenticated, streaming logical DB/attachment backups.
No SQL from an archive is executed. Only the versioned schema allowlist is used.
A repeatable-read DB snapshot plus file digest validation fails closed on races.
"""
import base64, hashlib, json, os, stat, tarfile, tempfile, shutil
from datetime import date, datetime, timezone
from pathlib import Path, PurePosixPath
from sqlalchemy import select, Date, DateTime, LargeBinary, text, type_coerce
from app.services.pec_crypto import FIELDS,INDEX_FIELDS,derived,open_value,EncryptedBytes
from app.services.storage import decode_file
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import struct
from app.config import get_settings
from app.database import Base
from app import models  # register metadata

FORMAT=1
RETENTION_SCHEMA='038_provider_retention'
COMMENT_SCHEMA='039_message_features'
READ_SCHEMA='040_discussion_reads'
ADMIN_SCHEMA='041_admin_controls'
SCHEMA='042_mail_safety'
MOBILE_SCHEMA='037_mobile_push'
REPORT_SCHEMA='036_rule_run_reports'
RULE_SCHEMA='035_rule_runs'
PASSWORD_SCHEMA='034_password_change_required'
AUDIENCE_SCHEMA='033_signature_audience'
ENCRYPTED_SCHEMA='032_pec_encryption'
ENCRYPTED_SCHEMAS={ENCRYPTED_SCHEMA,AUDIENCE_SCHEMA,PASSWORD_SCHEMA,RULE_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,MOBILE_SCHEMA,RETENTION_SCHEMA,COMMENT_SCHEMA,READ_SCHEMA,ADMIN_SCHEMA,SCHEMA}
# 023/024 predate collaboration fields; the decoder supplies explicit legacy defaults.
READABLE_SCHEMAS={SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence','029_recovery_preferences','028_installation_mode','027_impersonation','026_html_composer','025_collaboration','024_storage_monitor','023_backups'}
MAGIC=b'XTRAPEC-BACKUP-1\n'
CHUNK=1024*1024
GROUPS={
 'admin': ('password_policy','client_ip_settings','log_policy','platform_extras','session_settings','strong_auth_settings','bulk_settings','backup_plans','backup_remotes'),
 'identities': ('users','access_groups','group_members','passkeys'),
 'permissions': ('mailbox_roles','mailbox_grants','group_mailbox_grants','api_tokens'),
 'mailboxes': ('mailboxes','mailbox_archives','mailbox_folders','mailbox_archive_folders','provider_retention_policies'),
 'integrations': ('ldap_configuration','system_mail_settings','integration_settings'),
 'appearance': ('theme_settings','branding_settings','mail_signatures','signature_bindings','signature_audiences'),
 'rules_contacts': ('labels','label_mailboxes','assignment_rules','contacts','shared_contacts','user_email_preferences','mailbox_email_preferences'),
 'messages': ('messages','message_comments','message_comment_reads','pst_import_archives','pst_import_items','pec_receipts','message_assignees','message_group_assignees','message_labels','message_reads','operator_acknowledgements','message_imap_locations','message_archive_locations','provider_retention_locations'),
 'eml': (),
 'audit': ('audit_events','audit_expiry','audit_forward'),
 'drafts_campaigns': ('drafts','draft_attachments','bulk_campaigns','bulk_attachments','bulk_recipients'),
 'notifications': ('notifications',),
}
CONFIG_GROUPS=tuple(k for k in GROUPS if k in ('admin','identities','permissions','mailboxes','integrations','appearance','rules_contacts'))
DATA_GROUPS=tuple(k for k in GROUPS if k not in CONFIG_GROUPS)
EXCLUDED={'mail_scan_results','installation_mode','sessions','login_challenges','browser_push_subscriptions','browser_push_jobs','mobile_push_devices','mobile_push_jobs','email_outbox','worker_health','mailbox_quota_snapshots','backup_jobs','storage_alert_state','message_reply_leases','rule_runs','rule_run_items','rule_run_results'}
assert set(Base.metadata.tables)=={t for tables in GROUPS.values() for t in tables}|EXCLUDED


def recovery_key():
    path=Path(get_settings().backup_key_file)
    if not path.is_file():raise ValueError('BackupKeyMissing')
    encoded=path.read_bytes().strip()
    key=base64.b64decode(encoded,altchars=b'-_',validate=True)
    if len(key)!=32 or encoded==get_settings().app_encryption_key.strip().encode():raise ValueError('BackupKeyInvalid')
    return key


def key_fingerprint():
    # A random high-entropy Fernet key is required. No key is exported in cleartext.
    from app.security import fernet
    fernet()
    return hashlib.sha256(get_settings().app_encryption_key.strip().encode()).hexdigest()


def checked_selection(groups):
    if not isinstance(groups,(list,tuple)) or not groups or len(groups)!=len(set(groups)) or not set(groups)<=set(GROUPS):raise ValueError('BackupSelectionInvalid')
    # Draft files are part of their group; labels may be prerequisites for mailbox mappings.
    return [k for k in GROUPS if k in groups]


def digest(path):
    with path.open('rb') as fh:return hashlib.file_digest(fh,'sha256').hexdigest()


def space_check(path,required=0):
    if shutil.disk_usage(path).free < required+get_settings().backup_min_free_bytes:raise ValueError('BackupDiskSpaceLow')

def limit_check(path,limit):
    if path.stat().st_size>limit:raise ValueError('BackupTooLarge')


def safe_relative(value):
    if not isinstance(value,str) or not value or '\\' in value or '\x00' in value:raise ValueError('BackupPathInvalid')
    p=PurePosixPath(value)
    if not p.parts or p.is_absolute() or str(p)!=value or any(x in ('','.','..') for x in p.parts):raise ValueError('BackupPathInvalid')
    return p


def source_file(root,relative):
    relative=safe_relative(relative)
    path=root.joinpath(*relative.parts)
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink() or not path.is_file():raise ValueError('BackupFileMissing')
    return path


def json_default(value):
    if isinstance(value,(datetime,date)):return value.isoformat()
    if isinstance(value,(bytes,memoryview)):return {'$binary':base64.b64encode(value).decode()}
    raise TypeError(type(value).__name__)


def legacy_collaboration_defaults(name):
    return {'messages':{'source_kind':'native'},'users':{'allow_bcc':True,'retired_at':None},'access_groups':{'allow_bcc':True,'retired_at':None},'mailboxes':{'allow_bcc':True},
               'mailbox_roles':{'can_reply_only':False,'can_claim_unassigned':False},
               'mailbox_grants':{'can_reply_only':False,'can_claim_unassigned':False},
               'group_mailbox_grants':{'can_reply_only':False,'can_claim_unassigned':False},'drafts':{'reply_message_id':None,'signature_id':None,'shared_group_id':None},'platform_extras':{'allow_personal_signatures':False}}.get(name,{})

def legacy_defaults(name,schema):
    added=legacy_collaboration_defaults(name) if schema in {'023_backups','024_storage_monitor'} else {}
    if name=='drafts' and schema in {'023_backups','024_storage_monitor','025_collaboration'}:
        added={**added,'body_html':None,'forward_message_id':None}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence','029_recovery_preferences','028_installation_mode'):
        if name=='mailbox_grants':added={**added,'private_binding':False}
        if name=='user_email_preferences':added={**added,'push_enabled':True}
        if name=='mailbox_email_preferences':added={**added,'push_enabled':True,'dashboard_visible':True}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence','029_recovery_preferences'):
        if name=='users':added={**added,'recovery_password_reset':False,'mfa_reenroll_required':False}
        if name=='mailbox_email_preferences':added={**added,'in_app_enabled':True,'sync_errors':True,'quota_alerts':True}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence') and name=='users':added={**added,'retired_email':None,'personal_palette':None}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence') and name=='theme_settings':added={**added,'force_theme':False}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix') and name=='messages':added={**added,'replied_at':None}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix') and name=='mailbox_email_preferences':added={**added,**{'notify_'+k:True for k in ('new_mail','assigned','sync_errors','quota_alerts')}}
    if schema not in ENCRYPTED_SCHEMAS:added={**added,**{k:None for k in INDEX_FIELDS.get(name,())}}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA) and name=='mail_signatures':added={**added,'restricted':False}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA) and name=='users':added={**added,'password_change_required':False}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA) and name=='assignment_rules':added={**added,'stop_processing':False}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA) and name == "messages": added={**added,"transport_state":"unknown"}
    if schema not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA) and name == "drafts": added={**added,"reply_mode":None}
    if schema not in (SCHEMA,ADMIN_SCHEMA) and name=='platform_extras':
        added={**added,'spam_policy':None,'android_gateway':None}
    return added

def decode_row(table,row,schema=SCHEMA):
    if isinstance(row,dict) and schema!=SCHEMA:
        added=legacy_defaults(table.name,schema)
        if table.name=='mailbox_email_preferences' and schema not in ENCRYPTED_SCHEMAS and schema!='031_notification_matrix':
            enabled=bool(row.get('push_enabled',added.get('push_enabled',True)) and row.get('in_app_enabled',added.get('in_app_enabled',True)))
            added.update({'notify_'+k:enabled for k in ('new_mail','assigned','sync_errors','quota_alerts')})
        if set(row)&set(added):raise ValueError('BackupColumnsInvalid')
        row={**row,**added}
    if not isinstance(row,dict) or set(row)!=set(table.columns.keys()):raise ValueError('BackupColumnsInvalid')
    for col in table.columns:
        v=row[col.name]
        if v is None:continue
        if isinstance(col.type,DateTime):row[col.name]=datetime.fromisoformat(v)
        elif isinstance(col.type,Date):row[col.name]=date.fromisoformat(v)
        elif isinstance(col.type,(LargeBinary,EncryptedBytes)):row[col.name]=base64.b64decode(v['$binary'],validate=True)
    if schema in ENCRYPTED_SCHEMAS:
        for kind,fields in FIELDS.get(table.name,{}).items():
            for field in fields:row[field]=open_value(row[field],table.name+'.'+field,kind)
    calculated=derived(table.name,row)
    if schema in ENCRYPTED_SCHEMAS and any(row[k]!=v for k,v in calculated.items()):raise ValueError('BackupBlindIndexMismatch')
    row.update(calculated)
    return row


def dump_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,default=json_default,allow_nan=False),encoding='utf8')


def serialize_snapshot(connection,root,work,groups,max_bytes):
    groups=checked_selection(groups); root=Path(root); work=Path(work)
    tables={t for g in groups for t in GROUPS[g]}; records={}; files={}; total=0
    (work/'tables').mkdir(mode=0o700); (work/'files').mkdir(mode=0o700)
    for table in Base.metadata.sorted_tables:
        if table.name not in tables:continue
        count=0; dest=work/'tables'/f'{table.name}.jsonl'
        with dest.open('w',encoding='utf8') as out:
            columns=[type_coerce(c,c.type.impl).label(c.name) if SCHEMA in ENCRYPTED_SCHEMAS and c.name in {f for fields in FIELDS.get(table.name,{}).values() for f in fields} else c for c in table.columns]
            for row in connection.execution_options(stream_results=True).execute(select(*columns)).mappings():
                line=json.dumps(dict(row),ensure_ascii=False,default=json_default,allow_nan=False,separators=(',',':'))+'\n'
                total+=len(line.encode('utf8'))
                if total>max_bytes:raise ValueError('BackupTooLarge')
                space_check(work,len(line.encode('utf8')));out.write(line);count+=1
        records[table.name]={'count':count,'sha256':digest(dest),'size':dest.stat().st_size}
    def add_file(relative,expected_hash=None,expected_size=None):
        nonlocal total
        if not relative:raise ValueError('BackupFileMissing')
        if relative in files:
            item=files[relative]
            if expected_hash and expected_hash!=item['sha256']:raise ValueError('BackupFileMismatch')
            if expected_size is not None and expected_size!=item['size']:raise ValueError('BackupFileMismatch')
            return
        src=source_file(root,relative); dst=work/'files'/safe_relative(relative)
        dst.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        limit=get_settings().max_message_bytes+32
        fd=os.open(src,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as inp:
            before=os.fstat(inp.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size>limit:raise ValueError('BackupPathInvalid')
            stored=inp.read(limit+1);after=os.fstat(inp.fileno())
        if before.st_size!=len(stored) or before.st_mtime_ns!=after.st_mtime_ns:raise ValueError('BackupFileMismatch')
        try:raw=decode_file(stored,relative)
        except ValueError as exc:raise ValueError('BackupFileMismatch') from exc
        size=len(raw);plain_hash=hashlib.sha256(raw).hexdigest()
        if (expected_hash and plain_hash!=expected_hash) or (expected_size is not None and size!=expected_size):raise ValueError('BackupFileMismatch')
        # New archives stage ciphertext, not PEC plaintext. Legacy encoding is
        # retained only for the historical backup fixture.
        content=stored if SCHEMA in ENCRYPTED_SCHEMAS else raw
        total+=len(content)
        if total>max_bytes:raise ValueError('BackupTooLarge')
        space_check(work,len(content));dst.write_bytes(content)
        files[relative]={'size':size,'sha256':plain_hash}
        if SCHEMA in ENCRYPTED_SCHEMAS:files[relative].update(storage_size=len(content),storage_sha256=hashlib.sha256(content).hexdigest())
    if 'eml' in groups:
        table=Base.metadata.tables['messages']
        for path,sha,size in connection.execution_options(stream_results=True).execute(select(table.c.raw_path,table.c.eml_sha256,table.c.size_bytes)):
            add_file(path,sha,size)
    if 'drafts_campaigns' in groups:
        table=Base.metadata.tables['draft_attachments']
        for path,size in connection.execution_options(stream_results=True).execute(select(table.c.stored_path,table.c.size_bytes)):
            add_file(path,expected_size=size)
    install=connection.scalar(select(Base.metadata.tables['installation_mode'].c.mode).where(Base.metadata.tables['installation_mode'].c.id==1)) or 'enterprise'
    if install=='pending':raise ValueError('BackupCompatibilityInvalid')
    manifest={'installation_mode':install,'format':FORMAT,'schema':SCHEMA,'version':get_settings().app_version,'created_at':datetime.now(timezone.utc).isoformat(),'groups':groups,'tables':records,'files':files,'app_key_sha256':key_fingerprint()}
    dump_json(work/'manifest.json',manifest)
    return manifest


def encrypt_file(src,dst,key,max_bytes):
    # Authenticated records with a per-archive 96-bit random nonce base and
    # monotonically unique derived nonces; authenticated EOF prevents truncation.
    base=os.urandom(12); cipher=AESGCM(key);index=0
    space_check(dst.parent,src.stat().st_size+src.stat().st_size//CHUNK*20+128)
    with src.open('rb') as inp,dst.open('xb') as out:
        os.chmod(dst,0o600);out.write(MAGIC+base)
        while True:
            chunk=inp.read(CHUNK);header=struct.pack('>I',len(chunk))
            nonce=bytes(a^b for a,b in zip(base,index.to_bytes(12,'big')))
            out.write(header+cipher.encrypt(nonce,chunk,MAGIC+base+index.to_bytes(8,'big')+header))
            if out.tell()>max_bytes:raise ValueError('BackupTooLarge')
            if not chunk:break
            index+=1
        out.flush();os.fsync(out.fileno())


def decrypt_file(src,dst,key,max_bytes):
    limit_check(src,max_bytes);space_check(dst.parent,src.stat().st_size);cipher=AESGCM(key);index=0
    with src.open('rb') as inp,dst.open('xb') as out:
        if inp.read(len(MAGIC))!=MAGIC:raise ValueError('BackupFormatInvalid')
        base=inp.read(12)
        if len(base)!=12:raise ValueError('BackupFormatInvalid')
        while True:
            header=inp.read(4)
            if len(header)!=4:raise ValueError('BackupFormatInvalid')
            length=struct.unpack('>I',header)[0]
            if length>CHUNK:raise ValueError('BackupFormatInvalid')
            chunk=inp.read(length+16)
            if len(chunk)!=length+16:raise ValueError('BackupFormatInvalid')
            nonce=bytes(a^b for a,b in zip(base,index.to_bytes(12,'big')))
            out.write(cipher.decrypt(nonce,chunk,MAGIC+base+index.to_bytes(8,'big')+header))
            if not length:
                if inp.read(1):raise ValueError('BackupFormatInvalid')
                break
            index+=1

def create_archive(engine,root,destination,groups,work_parent):
    cfg=get_settings();key=recovery_key();destination=Path(destination)
    with tempfile.TemporaryDirectory(prefix='snapshot-',dir=work_parent) as temp:
        work=Path(temp)/'payload';work.mkdir(mode=0o700)
        with engine.connect() as c:
            if c.dialect.name=='postgresql':c=c.execution_options(isolation_level='REPEATABLE READ')
            with c.begin():
                if c.dialect.name=='postgresql':c.execute(text('SET TRANSACTION READ ONLY'))
                if c.scalar(text('SELECT version_num FROM alembic_version'))!=SCHEMA:raise ValueError('BackupCompatibilityInvalid')
                manifest=serialize_snapshot(c,root,work,groups,cfg.backup_max_bytes)
        space_check(work,sum(x.stat().st_size for x in work.rglob('*') if x.is_file())+max(1048576, len(manifest['files'])*4096))
        plain=Path(temp)/'snapshot.tar.gz'
        with tarfile.open(plain,'w:gz',compresslevel=3) as tar:
            for item in sorted(work.rglob('*')):
                if item.is_file():tar.add(item,arcname=str(item.relative_to(work)),recursive=False)
        encrypt_file(plain,destination,key,cfg.backup_max_bytes)
    return manifest


def extract_verified(archive,work):
    """Authenticate before parsing; reject links, duplicate paths, unexpected members and bombs."""
    cfg=get_settings();work=Path(work);plain=work/'archive.tar.gz';payload=work/'payload';payload.mkdir(mode=0o700)
    decrypt_file(Path(archive),plain,recovery_key(),cfg.backup_max_bytes)
    seen=set();total=0
    with tarfile.open(plain,'r:gz') as tar:
        for member in tar:
            rel=safe_relative(member.name)
            if not member.isfile() or member.name in seen or not (member.name=='manifest.json' or rel.parts[0] in ('tables','files')):raise ValueError('BackupMemberInvalid')
            seen.add(member.name);total+=member.size
            if total>cfg.backup_max_bytes or len(seen)>3000000:raise ValueError('BackupTooLarge')
            space_check(work,member.size)
            target=payload/rel;target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
            with tar.extractfile(member) as inp,target.open('xb') as out:shutil.copyfileobj(inp,out,CHUNK)
    plain.unlink()
    manifest=json.loads((payload/'manifest.json').read_text())
    if manifest.get('format')!=FORMAT or manifest.get('schema') not in READABLE_SCHEMAS or manifest.get('app_key_sha256')!=key_fingerprint():raise ValueError('BackupCompatibilityInvalid')
    if manifest['schema'] in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence','029_recovery_preferences','028_installation_mode') and manifest.get('installation_mode') not in ('enterprise','private'):raise ValueError('BackupCompatibilityInvalid')
    groups=checked_selection(manifest['groups']);expected={t for g in groups for t in GROUPS[g]}
    if manifest['schema'] in {'023_backups','024_storage_monitor'}:expected.difference_update({'mail_signatures','pst_import_archives','pst_import_items'})
    if manifest['schema'] not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA,ENCRYPTED_SCHEMA,'031_notification_matrix','030_password_presence'):expected.difference_update({'password_policy','signature_bindings'})
    if manifest['schema'] not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA,MOBILE_SCHEMA,REPORT_SCHEMA,RULE_SCHEMA,PASSWORD_SCHEMA,AUDIENCE_SCHEMA):expected.discard('signature_audiences')
    if manifest['schema'] not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA,COMMENT_SCHEMA,RETENTION_SCHEMA):expected.difference_update({'provider_retention_policies','provider_retention_locations'})
    if manifest['schema'] not in (SCHEMA, ADMIN_SCHEMA, READ_SCHEMA, COMMENT_SCHEMA): expected.discard('message_comments')
    if manifest['schema'] not in (SCHEMA,ADMIN_SCHEMA,READ_SCHEMA): expected.discard('message_comment_reads')
    if set(manifest['tables'])!=expected:raise ValueError('BackupTablesInvalid')
    expected_paths={'manifest.json'}
    for name,info in manifest['tables'].items():
        rel=f'tables/{name}.jsonl';expected_paths.add(rel);path=payload/rel
        if path.stat().st_size!=info['size'] or digest(path)!=info['sha256']:raise ValueError('BackupDigestInvalid')
        count=0
        with path.open(encoding='utf8') as inp:
            for line in inp:decode_row(Base.metadata.tables[name],json.loads(line),manifest['schema']);count+=1
        if count!=info['count']:raise ValueError('BackupCountInvalid')
    for name,info in manifest['files'].items():
        rel='files/'+str(safe_relative(name));expected_paths.add(rel);path=payload/rel
        if manifest['schema'] in ENCRYPTED_SCHEMAS:
            if path.stat().st_size!=info['storage_size'] or digest(path)!=info['storage_sha256']:raise ValueError('BackupDigestInvalid')
            raw=decode_file(path.read_bytes(),name)
            if len(raw)!=info['size'] or hashlib.sha256(raw).hexdigest()!=info['sha256']:raise ValueError('BackupDigestInvalid')
        elif path.stat().st_size!=info['size'] or digest(path)!=info['sha256']:raise ValueError('BackupDigestInvalid')
    if seen!=expected_paths:raise ValueError('BackupMemberInvalid')
    if manifest['files'] and not ({'eml','drafts_campaigns'}&set(groups)):raise ValueError('BackupMemberInvalid')
    return manifest,payload


def public_manifest(manifest):
    return {'installation_mode':manifest.get('installation_mode','enterprise'),'groups':manifest['groups'],'schema':manifest['schema'],'version':manifest['version'],'created_at':manifest['created_at'],'tables':{k:v['count'] for k,v in manifest['tables'].items()},'file_count':len(manifest['files'])}
