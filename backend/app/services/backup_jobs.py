"""Persistent opt-in scheduler and bounded archive catalogue. One runner per stack.
A failed/interrupted job is never automatically represented as a good copy.
"""
import fcntl, hashlib, logging, os, shutil, tempfile, time, uuid
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta, date
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, func, text
from app.config import get_settings
from app.database import engine, SessionLocal
from app.models import BackupPlan, BackupJob, User, Notification, SystemMailSettings
from app.services.auditing import audit
from app.services.system_mail import enqueue
from app.services.backup_format import GROUPS, CONFIG_GROUPS, checked_selection, create_archive, extract_verified, public_manifest, recovery_key, digest, safe_relative
from app.services import backup_targets as targets

log=logging.getLogger('xtrapec.backup')
LOCK_ID=87204119213026
ACTIVE=('pending','running')


class PlanIn(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name:str=Field(min_length=1,max_length=120)
    groups:list[str]=Field(min_length=1,max_length=len(GROUPS))
    destination:Literal['local','download','mount','s3','sftp','sharepoint','gdrive']='local'
    remote:str=Field('',max_length=64)
    path:str=Field('',max_length=1024)
    retention_days:int|None=Field(7,ge=1)
    scheduled:bool=False
    hour:str=Field('03:00',pattern=r'^(?:[01][0-9]|2[0-3]):[0-5][0-9]$')
    timezone:str=Field('Europe/Rome',max_length=100)
    @model_validator(mode='after')
    def policy(self):
        self.name=self.name.strip();self.groups=checked_selection(self.groups)
        if not self.name:raise ValueError('BackupNameInvalid')
        try:ZoneInfo(self.timezone)
        except (KeyError,ValueError):raise ValueError('BackupTimezoneInvalid')
        if self.destination=='local':
            if not set(self.groups)<=set(CONFIG_GROUPS) or self.retention_days is None or self.retention_days>7:raise ValueError('BackupLocalPolicyInvalid')
        if self.destination=='download' and self.scheduled:raise ValueError('BackupDownloadScheduleInvalid')
        if self.destination=='download':self.retention_days=None
        if self.destination in ('local','download'):self.remote='';self.path=''
        else:
            if not self.remote:raise ValueError('BackupRemoteInvalid')
            safe_relative(self.path)
        return self


def utc(value):return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value

def public_plan(row):return {'id':row.id,'name':row.name,**{k:v for k,v in row.settings.items() if k not in ('target_fingerprint',)},'last_scheduled_date':row.last_scheduled_date}

def public_job(row):return {'id':row.id,'plan_id':row.plan_id,'name':row.settings.get('name',''), 'groups':row.settings.get('groups',[]),'destination':row.settings.get('destination'), 'operation':row.operation,'automatic':row.automatic,'status':row.status,'created_at':row.created_at,'started_at':row.started_at,'finished_at':row.finished_at,'size_bytes':row.size_bytes,'sha256':row.sha256,'manifest':row.manifest,'error':row.error,'retention_error':row.retention_error,'downloadable':row.status=='ready' and (row.operation in ('stage','import') or row.settings.get('destination') in ('local','download')) and row.operation not in ('test','restore')}


def fingerprint(settings):
    # Freeze destination identity for later retrieval and retention. Never expose credentials.
    import configparser,json
    kind=settings['destination']
    if kind in ('local','download'):data=[kind,str(targets.spool().resolve())]
    elif kind=='mount':data=[kind,str(targets.mount_target(settings).resolve()),settings['remote']]
    else:
        targets.validate_remote(settings)
        options,_=targets.profile_options(settings['remote']);options=dict(options);options.pop('token',None)  # OAuth refresh may update token only
        data=[kind,settings['remote'],settings['path'],options]
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def bound(settings):
    if settings.get('target_fingerprint')!=fingerprint(settings):raise ValueError('BackupTargetChanged')
    return settings


def prepare_settings(plan):
    recovery_key();settings=plan.model_dump();settings['target_fingerprint']=fingerprint(settings);return settings


def queue(db,plan,automatic=False,operation='backup',source_id=None):
    row=BackupJob(id=str(uuid.uuid4()),plan_id=plan.id,settings={**plan.settings,'name':plan.name},automatic=automatic,operation=operation,source_id=source_id,status='pending')
    db.add(row);db.flush();return row


def due(plan,now):
    s=plan.settings
    if not s.get('scheduled'):return False
    local=now.astimezone(ZoneInfo(s['timezone']))
    return local.strftime('%H:%M')>=s['hour'] and (plan.last_scheduled_date is None or plan.last_scheduled_date<local.date().isoformat())


def next_run(plan,now):
    s=plan.settings
    if not s.get('scheduled'):return None
    local=now.astimezone(ZoneInfo(s['timezone']));h,m=map(int,s['hour'].split(':'))
    if due(plan,now):return now
    day=local.date() if local.strftime('%H:%M')<s['hour'] and plan.last_scheduled_date!=local.date().isoformat() else local.date()+timedelta(days=1)
    return datetime.combine(day,datetime.min.time(),tzinfo=local.tzinfo).replace(hour=h,minute=m).astimezone(timezone.utc)


def failure_notice(db,row):
    if not row.automatic:return
    config=db.get(SystemMailSettings,1)
    for user in db.scalars(select(User).where(User.role=='admin',User.active.is_(True),User.admin_disabled.is_(False))):
        db.add(Notification(user_id=user.id,mailbox_id=None,message_id=None,kind='backup_failure',title='Backup automatico non riuscito',in_app_visible=True))
        if config and config.enabled:
            en=user.locale=='en';subject='Automatic backup failed' if en else 'Backup automatico non riuscito'
            body=('Check Administration > Backup and restore. Job: ' if en else 'Controllare Amministrazione > Backup e ripristino. Operazione: ')+row.id
            enqueue(db,key=f'backup:{row.id}:{user.id}',address=user.email,subject=subject,body=body,kind='backup_failure',user_id=user.id)


def finish(db,row,status,error=None):
    row.status=status;row.error=error;row.finished_at=datetime.now(timezone.utc)
    if status=='failed':failure_notice(db,row)
    audit(db,'backup.'+('failed' if status=='failed' else 'completed'),details={'job_id':row.id,'operation':row.operation,'status':status,'automatic':row.automatic,'error':error})
    db.commit()


@contextmanager
def runner_guard():
    # Shared volume lock + dedicated PG session advisory lock. Not HA; retain one coordinator.
    path=targets.spool()/'.runner.lock'
    with path.open('a') as handle:
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:yield False;return
        if engine.dialect.name!='postgresql':yield True;return
        with engine.connect() as conn:
            acquired=bool(conn.scalar(text('SELECT pg_try_advisory_lock(:key)'),{'key':LOCK_ID}));conn.commit()
            try:yield acquired
            finally:
                if acquired and not conn.invalidated:
                    conn.execute(text('SELECT pg_advisory_unlock(:key)'),{'key':LOCK_ID});conn.commit()


@contextmanager
def artifact_lock(id,exclusive=True,blocking=False):
    # Stable UUID locks are separate from the archive, so renames cannot bypass a lock.
    lock=targets.spool()/('.lock-'+str(uuid.UUID(id)))
    with lock.open('a') as handle:
        try:fcntl.flock(handle,(fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)|(0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError:yield False;return
        yield True


def cleanup(db,now):
    # Bounded work, only own catalogue objects. Local config: strict seven-day maximum.
    cutoff=now-timedelta(hours=24)
    rows=db.scalars(select(BackupJob).where(BackupJob.status=='ready').order_by(BackupJob.finished_at,BackupJob.id)).all()
    keep={}
    for row in rows:
        if row.operation=='backup' and row.settings['destination'] not in ('local','download'):
            keep[(row.plan_id,row.settings.get('target_fingerprint'))]=row.id
    for row in rows:
        s=row.settings;kind=s['destination'];finished=utc(row.finished_at)
        if not finished or row.operation in ('test','restore'):continue
        if row.operation in ('stage','import') or kind=='download':expired=finished<cutoff
        else:
            days=s.get('retention_days')
            # No timedelta overflow even for arbitrarily long configured retention.
            expired=days is not None and (now-finished).total_seconds()>=days*86400
            if kind not in ('local','download') and keep.get((row.plan_id,s.get('target_fingerprint')))==row.id:expired=False
        if not expired:continue
        with artifact_lock(row.id) as locked:
            if not locked:continue
            try:
                if row.operation in ('stage','import') or kind in ('local','download'):targets.local_file(row.id).unlink(missing_ok=True)
                else:targets.remove(bound(s),row.id)
                row.status='expired';row.retention_error=None
                audit(db,'backup.expired',details={'job_id':row.id})
            except Exception as exc:row.retention_error=type(exc).__name__
            db.commit()
    # Remove only known private temporary directories left by a dead runner.
    # Imports are streamed by the API and use a separate prefix, not touched here.
    for item in targets.spool().iterdir():
        if item.is_dir() and not item.is_symlink() and item.name.startswith(('snapshot-','job-','readback-','probe-','verify-','rclone-')) and now.timestamp()-item.stat().st_mtime>86400:
            shutil.rmtree(item)
    # A crash during a browser upload can leave an unregistered encrypted file.
    for item in targets.spool().glob('.upload-*.xpb'):
        if item.is_file() and not item.is_symlink() and now.timestamp()-item.stat().st_mtime>86400:
            try:id=str(uuid.UUID(item.name[8:-4]))
            except ValueError:continue
            with artifact_lock(id) as locked:
                if locked:item.unlink(missing_ok=True)


def process_job(db,row):
    cfg=get_settings();s=row.settings;row.status='running';row.started_at=datetime.now(timezone.utc);db.commit()
    try:
        recovery_key()
        with tempfile.TemporaryDirectory(prefix='job-',dir=targets.spool()) as temp:
            work=Path(temp);archive=work/'backup.xpb'
            if row.operation=='test':
                targets.test_target(bound(s));finish(db,row,'ready');return
            if row.operation=='restore':
                from app.services.backup_restore import isolated_target, restore_into
                source=db.get(BackupJob,row.source_id)
                if not source or source.status!='ready' or source.operation not in ('stage','import'):raise ValueError('BackupSourceUnavailable')
                with artifact_lock(source.id) as locked:
                    if not locked:raise ValueError('BackupSourceBusy')
                    source_file=targets.local_file(source.id)
                    if digest(source_file)!=source.sha256:raise ValueError('BackupDigestInvalid')
                    target,root=isolated_target()
                    try:report=restore_into(target,source_file,root,work,s['groups'])
                    finally:target.dispose()
                row.manifest=report;row.sha256=source.sha256;finish(db,row,'ready');return
            if row.operation=='backup':
                bound(s)
                manifest=create_archive(engine,Path(cfg.storage_root),archive,s['groups'],work)
                # A full authenticated readback before a backup is advertised.
                with tempfile.TemporaryDirectory(prefix='verify-',dir=work) as verify:
                    verified,_=extract_verified(archive,Path(verify))
                if manifest!=verified:raise ValueError('BackupDigestInvalid')
                targets.publish(bound(s),row.id,archive)
            elif row.operation=='stage':
                source=db.get(BackupJob,row.source_id)
                if not source or source.status!='ready' or source.operation!='backup':raise ValueError('BackupSourceUnavailable')
                with artifact_lock(source.id) as locked:
                    if not locked:raise ValueError('BackupSourceBusy')
                    targets.retrieve(bound(source.settings),source.id,archive,source.size_bytes)
                if digest(archive)!=source.sha256:raise ValueError('BackupDigestInvalid')
                with tempfile.TemporaryDirectory(prefix='verify-',dir=work) as verify:manifest,_=extract_verified(archive,Path(verify))
                os.link(archive,targets.local_file(row.id))
            elif row.operation=='import':
                archive=targets.local_file(row.id)
                with tempfile.TemporaryDirectory(prefix='verify-',dir=work) as verify:manifest,_=extract_verified(archive,Path(verify))
            else:raise ValueError('BackupOperationInvalid')
            row.size_bytes=archive.stat().st_size;row.sha256=digest(archive);row.manifest=public_manifest(manifest)
            finish(db,row,'ready')
    except Exception as exc:
        db.rollback();row=db.get(BackupJob,row.id)
        if row and row.operation in ('import','stage'):
            targets.local_file(row.id).unlink(missing_ok=True)
        if row:finish(db,row,'failed',type(exc).__name__ if not isinstance(exc,ValueError) else (str(exc) if str(exc).startswith('Backup') and str(exc).isalnum() else 'ValueError'))
        log.warning('Backup job failed id=%s error=%s',row.id if row else 'unknown',type(exc).__name__)


def tick():
    if not get_settings().backup_enabled:return False
    with runner_guard() as acquired:
        if not acquired:return False
        with SessionLocal() as db:
            now=datetime.now(timezone.utc)
            # A previous crashed process left running jobs; do not auto retry ambiguous uploads.
            for row in db.scalars(select(BackupJob).where(BackupJob.status=='running')).all():finish(db,row,'failed','Interrupted')
            if db.bind.dialect.name=='postgresql':db.execute(text('SELECT pg_advisory_xact_lock(87204119213027)'))
            for plan in db.scalars(select(BackupPlan).order_by(BackupPlan.created_at).with_for_update()).all():
                if due(plan,now):
                    if db.scalar(select(func.count()).select_from(BackupJob).where(BackupJob.plan_id==plan.id,BackupJob.status.in_(ACTIVE))):
                        # Keep today's slot due until the existing manual job ends.
                        continue
                    plan.last_scheduled_date=now.astimezone(ZoneInfo(plan.settings['timezone'])).date().isoformat()
                    queue(db,plan,automatic=True)
            db.commit()
            row=db.scalar(select(BackupJob).where(BackupJob.status=='pending').order_by(BackupJob.created_at,BackupJob.id).limit(1))
            if row:process_job(db,row)
            cleanup(db,datetime.now(timezone.utc))
        return True


def run_backups():
    while True:
        try:tick()
        except Exception as exc:log.warning('Backup runner failure: %s',type(exc).__name__)
        time.sleep(15)


def health(db):
    if not get_settings().backup_enabled:return None
    plans=db.scalars(select(BackupPlan)).all();now=datetime.now(timezone.utc)
    if not plans and not db.scalar(select(func.count()).select_from(BackupJob)):return None
    last=db.scalar(select(BackupJob).where(BackupJob.operation=='backup').order_by(BackupJob.created_at.desc(),BackupJob.id.desc()).limit(1))
    good=db.scalar(select(BackupJob).where(BackupJob.operation=='backup',BackupJob.status=='ready').order_by(BackupJob.finished_at.desc()).limit(1))
    verified=db.scalar(select(BackupJob).where(BackupJob.operation.in_(['stage','import']),BackupJob.status.in_(['ready','expired','consumed'])).order_by(BackupJob.finished_at.desc()).limit(1))
    times=[v for p in plans if (v:=next_run(p,now)) is not None]
    return {'last':public_job(last) if last else None,'last_good':public_job(good) if good else None,'next_at':min(times) if times else None,'last_verified_at':verified.finished_at if verified else None,'last_restore_at':db.scalar(select(func.max(BackupJob.finished_at)).where(BackupJob.operation=='restore',BackupJob.status=='ready')),'plans':len(plans),'pending':db.scalar(select(func.count()).select_from(BackupJob).where(BackupJob.status.in_(ACTIVE)))}
