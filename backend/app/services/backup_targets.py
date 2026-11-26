"""Storage adapter. rclone's provider SDK/authentication is delegated to a
private operator-managed or encrypted database profiles; never return credentials.
Only configured remotes and fixed operations are allowed. No shell, sync,
recursive deletion, arbitrary flags, or arbitrary server paths.
"""
import configparser, errno, os, re, shutil, subprocess, tempfile, uuid
from pathlib import Path
from app.config import get_settings
from app.services.backup_format import safe_relative, digest, limit_check, space_check

REMOTE_TYPES={'s3':'s3','sftp':'sftp','sharepoint':'onedrive','gdrive':'drive'}


def spool():
    p=Path(get_settings().backup_root)
    p.mkdir(mode=0o700,parents=True,exist_ok=True)
    if p.is_symlink() or p.resolve()==Path(get_settings().storage_root).resolve() or p.resolve().is_relative_to(Path(get_settings().storage_root).resolve()):raise ValueError('BackupPathInvalid')
    # Container runs as app. Private directory; never serve via static nginx.
    if p.stat().st_mode & 0o077:os.chmod(p,0o700)
    return p


def filename(id):return 'xtrapec-'+str(uuid.UUID(id))+'.xpb'


def local_file(id):return spool()/filename(id)


def external_profiles():
    cfg=Path(get_settings().backup_rclone_config)
    if not cfg.is_file():return {}
    parser=configparser.RawConfigParser();parser.read(cfg)
    return {name:dict(parser[name]) for name in parser.sections() if re.fullmatch(r'[A-Za-z0-9_-]{1,64}',name)}


def managed_profile(name):
    from app.database import SessionLocal
    from app.models import BackupRemote
    from app.services.backup_remote_config import decode
    with SessionLocal() as db:
        item=db.get(BackupRemote,name)
        return (decode(item.encrypted_options),item.encrypted_options) if item else (None,None)


def profile_options(name):
    managed,encoded=managed_profile(name)
    if managed:return managed,encoded
    return external_profiles().get(name),None


def remote_specs():
    from app.database import SessionLocal
    from app.models import BackupRemote
    from sqlalchemy import select
    specs={name:opts.get('type','') for name,opts in external_profiles().items()}
    with SessionLocal() as db:
        for item in db.scalars(select(BackupRemote)):specs[item.alias]=REMOTE_TYPES[item.kind]
    return specs


def validate_remote(plan):
    kind=plan['destination'];name=plan.get('remote','')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',name):raise ValueError('BackupRemoteInvalid')
    options,_=profile_options(name)
    if not options or options.get('type')!=REMOTE_TYPES[kind]:raise ValueError('BackupRemoteInvalid')
    if kind=='sftp' and (not options.get('known_hosts_file') or options.get('known_hosts_file')=='none' or not Path(options['known_hosts_file']).is_file() or options.get('shell_type')!='none'):raise ValueError('BackupHostKeyMissing')
    if kind=='s3' and options.get('endpoint') and not options['endpoint'].startswith('https://'):raise ValueError('BackupTLSRequired')
    if kind=='sharepoint' and (options.get('drive_type')!='documentLibrary' or not options.get('drive_id') or not options.get('root_folder_id')):raise ValueError('BackupSharePointLibraryRequired')
    if kind=='gdrive' and not options.get('root_folder_id'):raise ValueError('BackupDriveFolderRequired')
    if any(str(options.get(k,'')).lower()=='true' for k in ('no_check_certificate','insecure','pin_host_key')):raise ValueError('BackupTLSRequired')
    path=str(safe_relative(plan['path']))
    return name+':'+path

def mount_target(plan):
    root=Path(get_settings().backup_mount_root)
    # Fail closed if a volume is absent; marker created on actual remote storage.
    marker=root/'.xtrapec-backup-target'
    if not root.is_dir() or root.is_symlink() or not marker.is_file() or marker.is_symlink() or marker.read_text().strip()!=plan.get('remote',''):raise ValueError('BackupMountUnavailable')
    relative=safe_relative(plan['path']);dest=root/relative
    if not dest.resolve().is_relative_to(root.resolve()):raise ValueError('BackupPathInvalid')
    if not dest.is_dir():raise ValueError('BackupMountUnavailable')
    return dest


def rclone(plan,*args,timeout=3600):
    # Do not inherit RCLONE_* overrides. Managed credentials are encrypted in DB
    # and exist in plaintext only inside a private temporary config during use.
    env={k:v for k,v in os.environ.items() if not k.startswith('RCLONE_')}
    options,encoded=profile_options(plan['remote'])
    def invoke(config):
        subprocess.run(['rclone','--config',str(config),'--log-level','ERROR','--contimeout','15s','--timeout','2m','--retries','1','--low-level-retries','2','--max-transfer',str(get_settings().backup_max_bytes),*args],check=True,timeout=timeout,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if encoded is None:invoke(get_settings().backup_rclone_config);return
    from app.database import SessionLocal
    from app.models import BackupRemote
    from app.services.backup_remote_config import encode
    from sqlalchemy import select
    with tempfile.TemporaryDirectory(prefix='xtrapec-rclone-',dir='/dev/shm') as temp:
        path=Path(temp)/'remote.conf';parser=configparser.RawConfigParser();parser[plan['remote']]=options
        with path.open('x') as f:os.chmod(path,0o600);parser.write(f)
        try:invoke(path)
        finally:
            # OAuth refresh may rotate the refresh token. Persist only token,
            # compare-and-set against the original encrypted configuration.
            new=configparser.RawConfigParser();new.read(path)
            token=new.get(plan['remote'],'token',fallback=None)
            if token and token!=options.get('token'):
                with SessionLocal() as db:
                    item=db.scalar(select(BackupRemote).where(BackupRemote.alias==plan['remote']).with_for_update())
                    if not item or item.encrypted_options!=encoded:raise ValueError('BackupTargetChanged')
                    options['token']=token;item.encrypted_options=encode(options);db.commit()

def remote_object(plan,id):return validate_remote(plan).rstrip('/')+'/'+filename(id)


def atomic_copy(src,dst):
    # Exclusive publication. Keep a previous backup even on failure.
    space_check(dst.parent,src.stat().st_size);fd,tmp=tempfile.mkstemp(prefix='.xtrapec-part-',dir=dst.parent)
    try:
        with os.fdopen(fd,'wb') as out,src.open('rb') as inp:
            shutil.copyfileobj(inp,out,1024*1024);out.flush();os.fsync(out.fileno())
        if digest(Path(tmp))!=digest(src):raise ValueError('BackupDigestInvalid')
        try:os.link(tmp,dst)
        except OSError as exc:
            if exc.errno not in (errno.EOPNOTSUPP,errno.EPERM,errno.ENOSYS,errno.EXDEV):raise
            # Some SMB servers cannot hard-link. Exclusive creation never overwrites
            # another object; interrupted partial objects remain unadvertised.
            fd=os.open(dst,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            try:
                with os.fdopen(fd,'wb') as out,Path(tmp).open('rb') as inp:
                    shutil.copyfileobj(inp,out,1024*1024);out.flush();os.fsync(out.fileno())
                if digest(dst)!=digest(src):raise ValueError('BackupDigestInvalid')
            except BaseException:dst.unlink(missing_ok=True);raise
    finally:
        Path(tmp).unlink(missing_ok=True)


def publish(plan,id,src):
    kind=plan['destination']
    if kind in ('local','download'):
        os.link(src,local_file(id));return
    if kind=='mount':atomic_copy(src,mount_target(plan)/filename(id));return
    target=remote_object(plan,id)
    rclone(plan,'copyto',str(src),target,'--immutable')
    # Full readback, not merely a successful upload API response.
    with tempfile.TemporaryDirectory(prefix='readback-',dir=spool()) as temp:
        copy=Path(temp)/'verify.xpb';space_check(copy.parent,src.stat().st_size);rclone(plan,'copyto',target,str(copy))
        limit_check(copy,get_settings().backup_max_bytes)
        if digest(copy)!=digest(src):raise ValueError('BackupDigestInvalid')


def retrieve(plan,id,dst,expected_size=None):
    if expected_size is not None:space_check(dst.parent,expected_size)
    kind=plan['destination']
    if kind in ('local','download'):shutil.copyfile(local_file(id),dst)
    elif kind=='mount':shutil.copyfile(mount_target(plan)/filename(id),dst)
    else:rclone(plan,'copyto',remote_object(plan,id),str(dst),'--max-transfer',str(expected_size if expected_size is not None else min(get_settings().backup_max_bytes,max(1,shutil.disk_usage(dst.parent).free-get_settings().backup_min_free_bytes))))
    limit_check(dst,get_settings().backup_max_bytes)


def remove(plan,id):
    kind=plan['destination']
    if kind in ('local','download'):local_file(id).unlink(missing_ok=True)
    elif kind=='mount':(mount_target(plan)/filename(id)).unlink(missing_ok=True)
    else:rclone(plan,'deletefile',remote_object(plan,id))


def test_target(plan):
    # Real small encrypted/random probe, verify readback, then remove only that object.
    id=str(uuid.uuid4())
    with tempfile.TemporaryDirectory(prefix='probe-',dir=spool()) as temp:
        src=Path(temp)/'probe';dst=Path(temp)/'readback';src.write_bytes(os.urandom(64))
        published=False
        try:
            publish(plan,id,src);published=True;retrieve(plan,id,dst)
            if digest(src)!=digest(dst):raise ValueError('BackupDigestInvalid')
        finally:
            if published:remove(plan,id)
