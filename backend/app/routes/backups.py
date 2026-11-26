"""Admin-only backup control plane. Archives never exposed via static paths.
Restore preparation authenticates content; actual application is restricted to a provisioned isolated target.
"""
import hashlib, hmac, json, os, uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
from app.config import get_settings
from app.database import get_db, SessionLocal
from app.dependencies import only_admin,current_user
from app.models import BackupPlan, BackupJob, BackupRemote, User
from app.services.auditing import audit
from app.services import backup_jobs as jobs, backup_targets as targets
from app.services.backup_format import GROUPS, CONFIG_GROUPS, recovery_key, checked_selection, space_check, digest
from pydantic import BaseModel, ConfigDict, Field

router=APIRouter(prefix='/backups',tags=['Backup and restore'])


def enabled():
    if not get_settings().backup_enabled:raise HTTPException(503,'Abilitare il servizio backup nella configurazione Docker.')


def fresh(request):
    enabled();session=request.state.session;at=jobs.utc(session.created_at);now=datetime.now(timezone.utc)
    if not session.mfa_methods or not at or not now-timedelta(minutes=10)<=at<=now+timedelta(seconds=30):raise HTTPException(403,'Per questa operazione effettuare nuovamente il login con MFA o passkey (entro 10 minuti).')


def transaction_lock(db):
    if db.bind.dialect.name=='postgresql':db.execute(text('SELECT pg_advisory_xact_lock(87204119213027)'))


def settings_or_error(data):
    try:return jobs.prepare_settings(data)
    except Exception:raise HTTPException(422,'Destinazione o chiave di backup non disponibile. Verificare la configurazione Docker.')


def require_plan(db,id):
    row=db.scalar(select(BackupPlan).where(BackupPlan.id==id).with_for_update())
    if not row:raise HTTPException(404,'Piano backup non trovato')
    return row


def check_pending(db,plan_id=None):
    q=select(func.count()).select_from(BackupJob).where(BackupJob.status.in_(jobs.ACTIVE))
    if plan_id and db.scalar(q.where(BackupJob.plan_id==plan_id)):raise HTTPException(409,'È già presente un’operazione backup in attesa o in corso.')
    if db.scalar(q)>=100:raise HTTPException(409,'Coda backup piena')


@router.get('')
def catalogue(admin:User=Depends(only_admin),db:Session=Depends(get_db),offset:int=Query(0,ge=0,le=1000000),limit:int=Query(20,ge=1,le=100)):
    cfg=get_settings();key_ok=False;remotes={}
    if cfg.backup_enabled:
        try:recovery_key();key_ok=True
        except Exception:pass
        try:remotes=targets.remote_specs()
        except Exception:pass
    return {'enabled':cfg.backup_enabled,'restore_enabled':cfg.backup_restore_enabled,'key_ready':key_ok,'max_bytes':cfg.backup_max_bytes,'groups':list(GROUPS),'config_groups':list(CONFIG_GROUPS),'remotes':remotes,
            'plans':[jobs.public_plan(p) for p in db.scalars(select(BackupPlan).order_by(BackupPlan.created_at,BackupPlan.id)).all()],
            'total':db.scalar(select(func.count()).select_from(BackupJob)),
            'items':[jobs.public_job(j) for j in db.scalars(select(BackupJob).order_by(BackupJob.created_at.desc(),BackupJob.id.desc()).offset(offset).limit(limit)).all()]}


@router.post('/plans')
def create(data:jobs.PlanIn,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db)
    if db.scalar(select(func.count()).select_from(BackupPlan))>=50:raise HTTPException(409,'Limite piani backup raggiunto')
    row=BackupPlan(name=data.name,settings=settings_or_error(data));db.add(row);db.flush()
    audit(db,'backup.plan_created',admin,request=request,details={'plan_id':row.id,'destination':data.destination,'groups':data.groups,'scheduled':data.scheduled});db.commit();return jobs.public_plan(row)


@router.put('/plans/{id}')
def change(id:str,data:jobs.PlanIn,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db);row=require_plan(db,id);check_pending(db,id)
    row.name=data.name;row.settings=settings_or_error(data)
    audit(db,'backup.plan_changed',admin,request=request,details={'plan_id':row.id,'destination':data.destination,'groups':data.groups,'scheduled':data.scheduled});db.commit();return jobs.public_plan(row)


@router.post('/plans/{id}/run')
def run(id:str,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db);plan=require_plan(db,id);check_pending(db,id)
    row=jobs.queue(db,plan);audit(db,'backup.requested',admin,request=request,details={'job_id':row.id,'plan_id':plan.id});db.commit();return jobs.public_job(row)


@router.post('/plans/{id}/test')
def test(id:str,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db);plan=require_plan(db,id);check_pending(db,id)
    row=jobs.queue(db,plan,operation='test');audit(db,'backup.test_requested',admin,request=request,details={'job_id':row.id});db.commit();return jobs.public_job(row)


@router.post('/jobs/{id}/stage')
def stage(id:str,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db);check_pending(db);source=db.get(BackupJob,id)
    if not source or source.status!='ready' or source.operation!='backup':raise HTTPException(404,'Backup non disponibile')
    row=BackupJob(id=str(uuid.uuid4()),plan_id=source.plan_id,settings=source.settings,operation='stage',source_id=id,status='pending');db.add(row);db.flush()
    audit(db,'backup.restore_prepared',admin,request=request,details={'job_id':row.id,'source_id':id});db.commit();return jobs.public_job(row)


@router.post('/import')
async def upload(request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request)
    try:length=int(request.headers.get('content-length','0'))
    except ValueError:raise HTTPException(411,'Dimensione backup richiesta')
    if not 0<length<=get_settings().backup_max_bytes:raise HTTPException(413,'Dimensione backup non consentita')
    try:space_check(targets.spool(),length)
    except ValueError:raise HTTPException(507,'Spazio libero insufficiente per il backup')
    check_pending(db);db.rollback() # no transaction held for the full upload
    id=str(uuid.uuid4());temp=targets.spool()/('.upload-'+id+'.xpb');final=targets.local_file(id)
    size=0
    with jobs.artifact_lock(id) as locked:
        if not locked:raise HTTPException(409,'Backup non disponibile')
        try:
            with temp.open('xb') as out:
                os.chmod(temp,0o600)
                async for chunk in request.stream():
                    size+=len(chunk)
                    if size>length:raise HTTPException(413,'Dimensione backup non consentita')
                    try:space_check(temp.parent,len(chunk))
                    except ValueError:raise HTTPException(507,'Spazio libero insufficiente per il backup')
                    out.write(chunk)
                out.flush();os.fsync(out.fileno())
            if size!=length:raise HTTPException(400,'Upload backup incompleto')
            user=current_user(request,db)
            if user.role!='admin':raise HTTPException(403,'Amministratore richiesto')
            transaction_lock(db);check_pending(db);os.link(temp,final)
            row=BackupJob(id=id,settings={'name':'Import','groups':[],'destination':'download'},operation='import',status='pending');db.add(row);db.flush()
            audit(db,'backup.imported',admin,request=request,details={'job_id':id});db.commit();return jobs.public_job(row)
        except BaseException:
            db.rollback();final.unlink(missing_ok=True);raise
        finally:temp.unlink(missing_ok=True)


@router.get('/jobs/{id}/download')
def download(id:str,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request)
    if request.headers.get('sec-fetch-site') not in (None,'same-origin','none') or request.headers.get('range'):raise HTTPException(400,'Richiesta download non consentita')
    row=db.get(BackupJob,id)
    if not row or not jobs.public_job(row)['downloadable']:raise HTTPException(404,'Backup non disponibile')
    path=targets.local_file(id);transient=row.settings.get('destination')=='download' or row.operation in ('import','stage')
    lock=jobs.artifact_lock(id);acquired=lock.__enter__()
    if not acquired:
        lock.__exit__(None,None,None);raise HTTPException(409,'Backup non disponibile')
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size!=row.size_bytes or not row.sha256 or digest(path)!=row.sha256:raise HTTPException(404,'Backup non disponibile')
        audit(db,'backup.download',admin,request=request,details={'job_id':id});db.commit()
    except BaseException:
        lock.__exit__(None,None,None);raise
    def stream():
        complete=False
        try:
            # Never buffer an entire database archive in browser memory.
            with path.open('rb') as fh:
                while chunk:=fh.read(1024*1024):yield chunk
            complete=True
        finally:
            try:
                if transient and complete:
                    path.unlink(missing_ok=True)
                    with SessionLocal() as d:
                        item=d.get(BackupJob,id)
                        if item:item.status='consumed';d.commit()
            finally:lock.__exit__(None,None,None)
    return StreamingResponse(stream(),media_type='application/octet-stream',headers={'Content-Length':str(row.size_bytes),'Content-Disposition':f'attachment; filename="{targets.filename(id)}"','Cache-Control':'no-store','X-Accel-Buffering':'no'})


class RestoreIn(BaseModel):
    model_config=ConfigDict(extra='forbid')
    groups:list[str]=Field(min_length=1,max_length=len(GROUPS))
    confirmation:str


@router.post('/jobs/{id}/restore')
def restore(id:str,data:RestoreIn,request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request);transaction_lock(db);check_pending(db)
    if not get_settings().backup_restore_enabled:raise HTTPException(503,'Clone di ripristino non configurato')
    if data.confirmation!='ISOLATED-OFFLINE-CLONE':raise HTTPException(422,'Conferma ripristino non valida')
    source=db.get(BackupJob,id)
    if not source or source.status!='ready' or source.operation not in ('stage','import') or not source.manifest:raise HTTPException(404,'Backup non disponibile')
    try:groups=checked_selection(data.groups)
    except ValueError:raise HTTPException(422,'Selezione backup non valida')
    if not set(groups)<=set(source.manifest['groups']):raise HTTPException(422,'Selezione backup non valida')
    if db.scalar(select(func.count()).select_from(BackupJob).where(BackupJob.operation=='restore',BackupJob.status.in_(jobs.ACTIVE))):raise HTTPException(409,'È già presente un’operazione backup in attesa o in corso.')
    row=BackupJob(id=str(uuid.uuid4()),plan_id=source.plan_id,source_id=id,operation='restore',settings={'name':source.settings.get('name','Restore'),'destination':'download','groups':groups},status='pending');db.add(row);db.flush()
    audit(db,'backup.restore_requested',admin,request=request,details={'job_id':row.id,'source_id':id,'groups':groups});db.commit();return jobs.public_job(row)


@router.post('/remotes')
async def add_remote(request:Request,admin:User=Depends(only_admin),db:Session=Depends(get_db)):
    fresh(request)
    # Do not let Pydantic echo credential fields in validation responses.
    try:
        length=int(request.headers.get('content-length','0'))
        if not 0<length<=65536:raise ValueError('size')
        body=bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body)>65536:raise ValueError('size')
        from app.services.backup_remote_config import parse_remote,encode
        alias,kind,options=parse_remote(json.loads(body))
        encrypted=encode(options)
    except Exception:raise HTTPException(422,'Configurazione del servizio remoto non valida. Verificare credenziali e parametri.')
    transaction_lock(db)
    if db.get(BackupRemote,alias) or alias in targets.external_profiles():raise HTTPException(409,'Nome profilo remoto già utilizzato')
    if db.scalar(select(func.count()).select_from(BackupRemote))>=50:raise HTTPException(409,'Limite profili remoti raggiunto')
    db.add(BackupRemote(alias=alias,kind=kind,encrypted_options=encrypted));db.flush()
    audit(db,'backup.remote_created',admin,request=request,details={'alias':alias,'kind':kind});db.commit()
    return {'alias':alias,'kind':kind}
