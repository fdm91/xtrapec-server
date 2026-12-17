"""Committed audit metadata forwarding, bounded TLS/TCP I/O and signed expiry.
Transport success is not collector persistence. Duplicate stable event IDs may occur
on retry after ambiguous writes; no network I/O in an audit transaction.
"""
from datetime import datetime, timezone, timedelta
import hmac
import json
import socket
import ssl
import logging
import time
from sqlalchemy import select, func, or_, text
from app.config import get_settings
from app.models import AuditEvent, AuditForward, AuditExpiry, LogPolicy, BulkRecipient, Message
from app.services.audit_integrity import seal, status
from app.cli.audit_checkpoint import sign

log=logging.getLogger('xtrapec.log_delivery')
# Independent from worker/mailbox locks. Serialize destination edits with enqueue
# without holding a policy row lock during every API request.
POLICY_LOCK=0x585452414C4F4701

def policy_lock(db,exclusive=False):
    if db.get_bind().dialect.name=='postgresql':
        fn='pg_advisory_xact_lock' if exclusive else 'pg_advisory_xact_lock_shared'
        db.execute(text(f'SELECT {fn}(:key)'),{'key':POLICY_LOCK})


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def target(policy):
    return f'{policy.transport}:{policy.host}:{policy.port}'


def enqueue(db,event):
    policy_lock(db)
    cfg=db.scalar(select(LogPolicy).where(LogPolicy.id==1).execution_options(populate_existing=True))
    if cfg and cfg.enabled:
        db.add(AuditForward(event_id=event.id,queued_at=event.at,destination=target(cfg)))


def enqueue_many(db, events):
    policy_lock(db)
    cfg = db.scalar(select(LogPolicy).where(LogPolicy.id == 1).execution_options(populate_existing=True))
    if cfg and cfg.enabled:
        destination = target(cfg)
        db.add_all([AuditForward(event_id=event.id, queued_at=event.at,
                                 destination=destination) for event in events])


def connection(cfg):
    sock=socket.create_connection((cfg.host,cfg.port),timeout=3)
    if cfg.transport=='tcp':return sock
    try:
        context=ssl.create_default_context(cafile=get_settings().syslog_ca_file or None)
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        return context.wrap_socket(sock,server_hostname=cfg.host)
    except Exception:
        sock.close();raise


def frame(event):
    # RFC5424 + RFC6587 octet counting. JSON safely encodes newlines/control chars.
    # Deliberately no free-text details, mail subjects, addresses, bodies or credentials.
    timestamp=utc(event.at).isoformat().replace('+00:00','Z')
    payload={k:getattr(event,k) for k in ('id','action','actor_user_id','actor_username','mailbox_id','message_id','ip','integrity_digest')}
    payload['at']=timestamp
    pri=132 if 'failed' in event.action or 'error' in event.action else 134
    raw=(f'<{pri}>1 {timestamp} - xtrapec - AUDIT - '+json.dumps(payload,ensure_ascii=True,separators=(',',':'))).encode()
    return str(len(raw)).encode()+b' '+raw


def pending_count(db):
    return db.scalar(select(func.count()).select_from(AuditForward).where(AuditForward.sent_at.is_(None))) or 0


def forward_once(db,now=None,limit=100):
    now=now or datetime.now(timezone.utc)
    # Hold the singleton row lock across a bounded batch; prevents concurrent
    # forwarders and races with destination changes. No lock in audit enqueue.
    cfg=db.scalar(select(LogPolicy).where(LogPolicy.id==1).with_for_update(skip_locked=True))
    if not cfg or not cfg.enabled:return 0
    jobs=list(db.scalars(select(AuditForward).where(AuditForward.sent_at.is_(None)).order_by(AuditForward.queued_at,AuditForward.event_id).limit(min(limit,100))))
    if not jobs and cfg.last_check_at and now-utc(cfg.last_check_at)<timedelta(seconds=60):return 0
    if cfg.last_error and cfg.last_check_at and now-utc(cfg.last_check_at)<timedelta(seconds=30):return 0
    cfg.last_check_at=now
    sent=0
    try:
        if any(j.destination!=target(cfg) for j in jobs):raise ValueError('DestinationMismatch')
        with connection(cfg) as sock:
            deadline=time.monotonic()+4
            for job in jobs:
                if time.monotonic()>=deadline:break
                event=db.get(AuditEvent,job.event_id)
                if not event or status(event) not in ('valid','legacy_unsealed'):raise ValueError('AuditIntegrityError')
                sock.sendall(frame(event));job.sent_at=datetime.now(timezone.utc);cfg.last_sent_at=job.sent_at;sent+=1
        cfg.last_error=None
    except Exception as exc:
        cfg.last_error=str(exc) if isinstance(exc,ValueError) and str(exc) in ('DestinationMismatch','AuditIntegrityError') else type(exc).__name__[:100]
    db.commit()
    return sent


def health(db,now):
    cfg=db.get(LogPolicy,1)
    if not cfg:return {'enabled':False,'pending':0,'retention_days':0}
    pending=pending_count(db)
    state='paused' if not cfg.enabled else ('unknown' if not cfg.last_check_at else ('stale' if now-utc(cfg.last_check_at)>timedelta(seconds=180) else ('offline' if cfg.last_error else ('degraded' if pending else 'online'))))
    return {'enabled':cfg.enabled,'state':state,'checked_at':cfg.last_check_at,'last_sent_at':cfg.last_sent_at,'error':cfg.last_error,'pending':pending,'retention_days':cfg.retention_days,'last_prune_at':cfg.last_prune_at,'last_pruned':cfg.last_pruned,'retention_error':cfg.retention_error}


def expiry_payload(row):
    return {'purpose':'audit-retention-v1','id':row.event_id,'at':utc(row.event_at).isoformat(),'expired_at':utc(row.expired_at).isoformat(),'original':row.original_digest,'actual':row.actual_digest,'days':row.retention_days}


def valid_expiry(row):
    return bool(row and 1 <= row.retention_days <= 36500 and utc(row.event_at)<=utc(row.expired_at)-timedelta(days=row.retention_days) and hmac.compare_digest(sign(expiry_payload(row)),row.signature))


def prune_once(db,now=None,limit=500):
    now=now or datetime.now(timezone.utc)
    cfg=db.scalar(select(LogPolicy).where(LogPolicy.id==1).with_for_update(skip_locked=True))
    if not cfg or not cfg.retention_days:return 0
    if not 1 <= cfg.retention_days <= 36500:raise ValueError('Invalid audit retention policy')
    if cfg.last_prune_at and now-utc(cfg.last_prune_at)<timedelta(minutes=5):return 0
    # Never expire unsent queued events. If forwarding is currently enabled,
    # preserve legacy/non-exported events too: operator must archive them separately.
    q=select(AuditEvent).outerjoin(AuditForward,AuditForward.event_id==AuditEvent.id).where(AuditEvent.at<=now-timedelta(days=cfg.retention_days))
    q=q.where(AuditForward.sent_at.is_not(None)) if cfg.enabled else q.where(or_(AuditForward.event_id.is_(None),AuditForward.sent_at.is_not(None)))
    # Keep evidence for unresolved outbound attempts, even past normal retention.
    unresolved=select(Message.id).where(Message.delivery_status.in_(("unknown","sending")))
    claims=select(BulkRecipient.message_id).where(BulkRecipient.message_id.is_not(None),BulkRecipient.status.in_(("unknown","sending")))
    q=q.where(or_(AuditEvent.message_id.is_(None),~AuditEvent.message_id.in_(unresolved))).where(or_(AuditEvent.message_id.is_(None),~AuditEvent.message_id.in_(claims)))
    rows=list(db.scalars(q.order_by(AuditEvent.at,AuditEvent.id).limit(min(limit,500))))
    cfg.last_prune_at=now;cfg.last_pruned=0;cfg.retention_error=None
    if any(status(e) not in ('valid','legacy_unsealed') for e in rows):
        cfg.retention_error='AuditIntegrityError';db.commit();return 0
    # Before deleting, authenticate exact previous checkpoint if configured.
    from pathlib import Path
    root=get_settings().audit_checkpoint_dir
    if root and rows:
        from app.services.audit_archive import verify
        try:
            paths=sorted(Path(root).glob('audit-*.jsonl'))
            if not paths or not verify(db,paths[-1])['matches']:raise ValueError('CheckpointMismatch')
        except Exception:
            cfg.retention_error='CheckpointMismatch';db.commit();return 0
    for e in rows:
        proof=AuditExpiry(event_id=e.id,event_at=e.at,expired_at=now,original_digest=e.integrity_digest,actual_digest=seal(e),retention_days=cfg.retention_days,signature='')
        proof.signature=sign(expiry_payload(proof));db.add(proof)
        # Explicit delete works also on SQLite tests without cascade enabled.
        job=db.get(AuditForward,e.id)
        if job:db.delete(job);db.flush()
        db.delete(e)
    cfg.last_pruned=len(rows)
    if rows:
        from app.services.auditing import audit
        audit(db,'audit.retention_expired',details={'count':len(rows),'retention_days':cfg.retention_days})
    db.commit();return len(rows)


def run_forwarder():
    from app.database import SessionLocal
    last_prune=0.0
    while True:
        try:
            with SessionLocal() as db:forward_once(db)
            if time.monotonic()-last_prune>=60:
                last_prune=time.monotonic()
                with SessionLocal() as db:prune_once(db)
        except Exception as exc:
            log.warning('Log delivery/retention failed: %s',type(exc).__name__)
        time.sleep(2)
