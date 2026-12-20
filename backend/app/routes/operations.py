"""Admin-only operational health and bounded audit integrity verification."""
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import get_settings
from app.dependencies import only_admin
from app.models import User,WorkerHealth,Mailbox,Message,BulkRecipient,EmailOutbox,BrowserPushJob,AuditEvent
from app.services.audit_integrity import status
router=APIRouter(prefix='/operations',tags=['Operations'])

def utc(value):
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def mailbox_state(active, checked, failures, poll_seconds, now):
    if not active:return 'paused'
    if checked is None:return 'unknown'
    if failures>=3:return 'offline'
    if now-utc(checked)>timedelta(seconds=max(180,3*poll_seconds)):return 'stale'
    return 'degraded' if failures else 'online'


@router.get('/health')
def operations_health(user:User=Depends(only_admin),db:Session=Depends(get_db)):
    now=datetime.now(timezone.utc)
    health=db.get(WorkerHealth,1)
    def counts(model,column):return dict(db.execute(select(column,func.count()).group_by(column)).all())
    # Only non-secret columns; one query, no EML/credential loads or provider calls.
    rows=db.execute(select(Mailbox.id,Mailbox.name,Mailbox.active,Mailbox.last_access_check_at,Mailbox.consecutive_access_failures,Mailbox.poll_seconds).order_by(Mailbox.name,Mailbox.id)).all()
    boxes=[{'id':r.id,'name':r.name,'state':mailbox_state(r.active,r.last_access_check_at,r.consecutive_access_failures,r.poll_seconds,now),
            'checked_at':utc(r.last_access_check_at),'failures':r.consecutive_access_failures} for r in rows]
    summary={k:sum(b['state']==k for b in boxes) for k in ('online','offline','unknown','degraded','stale','paused')}
    started=utc(health.started_at) if health else None
    finished=utc(health.finished_at) if health else None
    # A running cycle can legitimately be long; never show it as verified online.
    worker_state='unknown' if not started else ('degraded' if not finished or started>finished else ('stale' if now-finished>timedelta(seconds=max(180,3*get_settings().worker_poll_seconds)) else ('degraded' if health.errors else 'online')))
    from app.services.log_delivery import health as log_health
    from app.services.backup_jobs import health as backup_health
    from app.services.host_storage import snapshot
    from app.services.antivirus import scanner_health
    av_state, av_engine = scanner_health(db, now)
    return {'antivirus': {'state': av_state, 'engine': av_engine}, 'host_storage':snapshot(now=now),'backups':backup_health(db),'checked_at':now,'database':db.bind.dialect.name,'log_delivery':log_health(db,now),'worker':None if health is None else {
      'started_at':started,'finished_at':finished,'duration_ms':health.duration_ms,'errors':health.errors,'state':worker_state},
      'mailboxes':boxes,'mailbox_counts':summary,'offline_mailboxes':summary['offline'],
      'campaign_recipients':counts(BulkRecipient,BulkRecipient.status),
      'email_outbox':counts(EmailOutbox,EmailOutbox.status),
      'browser_push':counts(BrowserPushJob,BrowserPushJob.status)}

@router.get('/audit-integrity')
def audit_integrity(after:str|None=None,limit:int=250,user:User=Depends(only_admin),db:Session=Depends(get_db),recent:bool=False):
    if after and (len(after)>36 or recent):raise HTTPException(422,'Cursore non valido')
    limit=min(max(limit,1),1000)
    q=select(AuditEvent).order_by(AuditEvent.at.desc(),AuditEvent.id.desc()).limit(min(limit,100)) if recent else select(AuditEvent).order_by(AuditEvent.id).limit(limit+1)
    if after:q=q.where(AuditEvent.id>after)
    rows=list(db.scalars(q));items=[{'id':r.id,'status':status(r)} for r in rows[:limit]]
    from app.services.admin_alerts import emit
    for item in items:
        if item['status']=='mismatch':
            # Event id only, not untrusted altered payload or headers.
            eid=item['id']
            emit(db,'audit_integrity_alert',eid,'Integrità audit alterata','Audit integrity mismatch',f'Sigillo HMAC non valido. ID evento: {eid}. Consultare Monitoraggio.',f'Invalid HMAC seal. Event ID: {eid}. Review Monitoring.')
    db.commit()
    counts={k:sum(i['status']==k for i in items) for k in ('valid','mismatch','legacy_unsealed','unavailable')}
    return {'checked_at':datetime.now(timezone.utc),'items':items,'counts':counts,'next_cursor':items[-1]['id'] if not recent and len(rows)>limit else None,'sample':recent}
