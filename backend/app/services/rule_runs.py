"""Historical rule previews and confirmed jobs; bounded, transactionally resumable batches.
No SMTP, notification fanout, provider mutation or untrusted message IDs in requests.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from fastapi import HTTPException
from sqlalchemy import select, delete, func, insert, literal
from sqlalchemy.exc import IntegrityError
from app.models import (AssignmentRule, RuleRun, RuleRunItem, RuleRunResult, Message, MessageLabel,
                        PecReceipt, User, Mailbox, MessageReplyLease, now)
from app.services.rules import rule_matches
from app.services.assignments import assigned_principals, replace_assignments
from app.services.reply_leases import active_lease
from app.services.auditing import audit

BATCH = 25
ACTIVE = ('previewing', 'ready', 'queued', 'running')
TERMINAL = ('completed','cancelled','failed','expired')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',',':'), ensure_ascii=False, default=str).encode()).hexdigest()


def rule_digest(rule):
    from app.routes.workflow import rule_out
    return digest(rule_out(rule))


def utc(stamp):
    return stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp


def out(job):
    if not job:return None
    data={k:getattr(job,k) for k in ('id','rule_id','rule_name','mailbox_id','include_processed','status','total','confirmed_at','scanned','matched','changed','skipped','failed_count','error_code','created_at','updated_at')}
    data['report_available']=bool(job.confirmed_at and job.total is not None and job.status in TERMINAL)
    return data


def finish(db, job, status, actor=None, request=None, error_type=None):
    job.status=status;job.updated_at=now();job.error_code=error_type
    # Preserve unprocessed IDs when a confirmed job stops. For old pre-036 jobs
    # no complete outcome report can be reconstructed; never invent it.
    db.flush()
    if job.confirmed_at and job.total is not None:
        db.execute(insert(RuleRunResult).from_select(
            ['run_id','message_id','outcome','reason'],
            select(RuleRunItem.run_id,RuleRunItem.message_id,literal('not_processed'),literal(error_type or status)).where(RuleRunItem.run_id==job.id)))
    db.execute(delete(RuleRunItem).where(RuleRunItem.run_id==job.id))
    phase='execution' if job.confirmed_at or job.changed or job.skipped or job.failed_count else 'preview'
    audit(db,'rule.run_'+('preview_' if phase=='preview' else '')+status,actor,request=request,mailbox_id=job.mailbox_id,
          details={'run_id':job.id,'rule_id':job.rule_id,'phase':phase,'scanned':job.scanned,'matched':job.matched,'changed':job.changed,'skipped':job.skipped,'failed':job.failed_count,**({'error_type':error_type} if error_type else {})})


def expire(db, job, actor=None):
    # Awaited confirmation expires; stalled runs never resume indefinitely.
    age=now()-utc(job.updated_at)
    if job.status in ACTIVE and age > (timedelta(minutes=30) if job.status=='ready' else timedelta(hours=24)):
        finish(db,job,'expired',actor)
        return True
    return False


def check_rule(db, job, actor):
    from app.routes.workflow import require_curator, validate_rule
    from app.dependencies import mailbox_permissions
    if not actor or not actor.active or actor.admin_disabled or actor.retired_at is not None or actor.password_change_required:
        raise HTTPException(403,'Operatore non autorizzato')
    box=require_curator(db,actor,job.mailbox_id)
    rule=db.scalar(select(AssignmentRule).where(AssignmentRule.id==job.rule_id).with_for_update().execution_options(populate_existing=True))
    if not rule or rule.mailbox_id!=box.id or not rule.active or rule_digest(rule)!=job.rule_digest:
        raise HTTPException(409,'Regola modificata o non più attiva: ripetere anteprima')
    validate_rule(db,box,rule)
    if rule.assign_user_id:
        target=db.get(User,rule.assign_user_id,populate_existing=True)
        if not target or not target.active or target.admin_disabled or target.retired_at is not None or not mailbox_permissions(db,target,box)[0]:
            raise HTTPException(422,'Destinatario senza permesso di lettura sulla casella')
    return box,rule


def start(db, box, rule, actor, include_processed, request=None):
    # Serialize creation for the selected mailbox. Other mailboxes remain independent.
    db.scalar(select(Mailbox.id).where(Mailbox.id==box.id).with_for_update())
    for existing in db.scalars(select(RuleRun).where(RuleRun.mailbox_id==box.id,RuleRun.status.in_(ACTIVE)).with_for_update()):
        if existing.status=='ready' and existing.matched==0:finish(db,existing,'completed',actor)
        elif not expire(db,existing,actor):raise HTTPException(409,'Una esecuzione regole è già attiva per questa casella')
    job=RuleRun(mailbox_id=box.id,rule_id=rule.id,rule_name=rule.name,actor_id=actor.id,include_processed=include_processed,rule_digest=rule_digest(rule))
    db.add(job);db.flush();check_rule(db,job,actor)
    job.total=db.scalar(select(func.count()).select_from(Message).where(Message.mailbox_id==box.id,Message.direction=='inbound',Message.created_at<=job.created_at))
    audit(db,'rule.run_previewed',actor,request=request,mailbox_id=box.id,details={'rule_id':rule.id,'run_id':job.id,'include_processed':include_processed})
    if job.total==0:finish(db,job,'completed',actor,request)
    db.commit();return out(job)


def own_job(db, box_id, job_id, actor, lock=False):
    from app.routes.workflow import require_curator
    require_curator(db,actor,box_id)
    q=select(RuleRun).where(RuleRun.id==job_id,RuleRun.mailbox_id==box_id,RuleRun.actor_id==actor.id)
    if lock:q=q.with_for_update().execution_options(populate_existing=True)
    job=db.scalar(q)
    if not job:raise HTTPException(404,'Esecuzione regola non trovata')
    return job


def confirm(db, box_id, job_id, actor, expected_count, request=None):
    job=own_job(db,box_id,job_id,actor,True)
    if expire(db,job,actor):db.commit();raise HTTPException(409,'Anteprima scaduta: ripetere anteprima')
    if job.status!='ready' or expected_count!=job.matched or job.matched==0:
        raise HTTPException(409,'Anteprima non confermabile: ripetere anteprima')
    check_rule(db,job,actor)
    job.status='queued';job.updated_at=now();job.confirmed_at=job.updated_at
    audit(db,'rule.run_confirmed',actor,request=request,mailbox_id=box_id,details={'rule_id':job.rule_id,'run_id':job.id,'matched':job.matched})
    db.commit();return out(job)


def cancel(db, box_id, job_id, actor, request=None):
    job=own_job(db,box_id,job_id,actor,True)
    if job.status in ACTIVE:finish(db,job,'cancelled',actor,request)
    db.commit();return out(job)


def plan(db, message, rule, include_processed):
    if message.direction!='inbound' or message.mailbox_id!=rule.mailbox_id:
        return None
    if db.scalar(select(PecReceipt.id).where(PecReceipt.receipt_message_id==message.id)):
        return None
    if active_lease(db,db.get(MessageReplyLease,message.id,populate_existing=True)):
        return None
    principals=assigned_principals(db,message)
    if not include_processed and (message.workflow_state!='unmanaged' or message.replied_at or principals['user_ids'] or principals['group_ids']):
        return None
    if not rule_matches(rule,message):return None
    labels=sorted(db.scalars(select(MessageLabel.label_id).where(MessageLabel.message_id==message.id)))
    target={'user_ids':[rule.assign_user_id] if rule.assign_user_id else [],'group_ids':[rule.assign_group_id] if rule.assign_group_id else []}
    assign=bool((rule.assign_user_id or rule.assign_group_id) and target!=principals)
    state=bool(rule.state and rule.state!=message.workflow_state)
    label=bool(rule.label_id and rule.label_id not in labels)
    if not (assign or state or label):return None
    # The plan contains IDs and a hash of operational state, never PEC plaintext.
    snapshot=digest({'principals':principals,'state':message.workflow_state,'labels':labels,'replied':bool(message.replied_at),'eml':message.eml_sha256})
    return snapshot, target, assign, state, label


def step(db, job_id):
    job=db.scalar(select(RuleRun).where(RuleRun.id==job_id).with_for_update().execution_options(populate_existing=True))
    if not job or job.status not in ('previewing','queued','running'):return False
    actor=db.get(User,job.actor_id,populate_existing=True)
    if expire(db,job,actor):db.commit();return False
    try:
        box,rule=check_rule(db,job,actor)
        if job.status=='previewing':
            rows=list(db.scalars(select(Message).where(Message.mailbox_id==box.id,Message.direction=='inbound',Message.id>job.cursor,Message.created_at<=job.created_at).order_by(Message.id).limit(BATCH)))
            for message in rows:
                job.cursor=message.id;job.scanned+=1
                impact=plan(db,message,rule,job.include_processed)
                if impact:
                    db.add(RuleRunItem(run_id=job.id,message_id=message.id,snapshot=impact[0]));job.matched+=1
            if len(rows)<BATCH:
                if job.matched:job.status='ready'
                else:finish(db,job,'completed',actor)
        else:
            job.status='running';job.updated_at=now();db.flush()
            items=list(db.scalars(select(RuleRunItem).where(RuleRunItem.run_id==job.id).order_by(RuleRunItem.message_id).limit(BATCH)))
            for item in items:
                outcome,reason='skipped','state_changed'
                # An expected domain/integrity failure rolls back only this PEC.
                # Database/worker infrastructure failures still stop the job.
                try:
                    with db.begin_nested():
                        message=db.scalar(select(Message).where(Message.id==item.message_id,Message.mailbox_id==box.id).with_for_update().execution_options(populate_existing=True))
                        impact=plan(db,message,rule,job.include_processed) if message else None
                        if not message:reason='message_missing'
                        elif active_lease(db,db.get(MessageReplyLease,message.id,populate_existing=True)):reason='reply_in_progress'
                        elif impact and impact[0]==item.snapshot:
                            _,target,assign,state,label=impact;actions=[]
                            if assign:replace_assignments(db,box,message,allow_admin=True,**target);actions.append('assignment')
                            if state:message.workflow_state=rule.state;actions.append('state')
                            if label:db.add(MessageLabel(message_id=message.id,label_id=rule.label_id));actions.append('label')
                            audit(db,'message.rule_applied',actor,mailbox_id=box.id,message_id=message.id,details={'rule_id':rule.id,'run_id':job.id,'actions':actions,'historical':True})
                            db.flush();outcome,reason='changed','applied_'+'_'.join(actions)
                except HTTPException as exc:
                    reason={'Utente senza lettura autorizzata sulla casella':'target_user_denied','Gruppo senza lettura autorizzata sulla casella':'target_group_denied','Assegnazioni disponibili solo per messaggi PEC operativi':'message_not_eligible'}.get(exc.detail if isinstance(exc.detail,str) else '', 'assignment_rejected')
                    outcome='failed'
                except IntegrityError:
                    outcome,reason='failed','integrity_conflict'
                if outcome=='changed':job.changed+=1
                elif outcome=='skipped':job.skipped+=1
                else:job.failed_count+=1
                if job.confirmed_at and job.total is not None:
                    db.add(RuleRunResult(run_id=job.id,message_id=item.message_id,outcome=outcome,reason=reason))
                db.delete(item)
            if len(items)<BATCH:
                db.flush();finish(db,job,'completed',actor)
        job.updated_at=now();db.commit()
        return job.status in ('previewing','queued','running')
    except Exception as exc:
        db.rollback()
        # A failed transaction cannot consume items or report changes. Do not replay automatically.
        job=db.scalar(select(RuleRun).where(RuleRun.id==job_id).with_for_update().execution_options(populate_existing=True))
        if job and job.status in ACTIVE:
            finish(db,job,'failed',db.get(User,job.actor_id),error_type=({'Operatore non autorizzato':'operator_denied','Regola modificata o non più attiva: ripetere anteprima':'rule_changed','Destinatario senza permesso di lettura sulla casella':'target_user_denied','Utente di destinazione non attivo':'target_user_denied','Gruppo senza accesso controllato alla casella':'target_group_denied','Etichetta non associata alla casella':'label_unavailable'}.get(exc.detail if isinstance(exc.detail,str) else '', 'validation_failed') if isinstance(exc,HTTPException) else 'processing_failed'));db.commit()
        return False


def worker_once(db):
    import time
    # Small bounded work slices between normal PEC sync/send cycles.
    expired=list(db.scalars(select(RuleRun).where(RuleRun.status=='ready',RuleRun.updated_at<now()-timedelta(minutes=30)).limit(20).with_for_update(skip_locked=True)))
    for job in expired:
        if job.matched==0:finish(db,job,'completed',db.get(User,job.actor_id))
        else:expire(db,job,db.get(User,job.actor_id))
    # Repair legacy zero-match ready runs without waiting for expiry.
    for job in db.scalars(select(RuleRun).where(RuleRun.status=='ready',RuleRun.matched==0).limit(20).with_for_update(skip_locked=True)):
        finish(db,job,'completed',db.get(User,job.actor_id))
    # Operational progress retained for seven days; audit is retained under existing policy.
    old=list(db.scalars(select(RuleRun).where(RuleRun.status.in_(TERMINAL),RuleRun.updated_at<now()-timedelta(days=7)).limit(20).with_for_update(skip_locked=True)))
    for job in old:
        db.execute(delete(RuleRunItem).where(RuleRunItem.run_id==job.id));db.execute(delete(RuleRunResult).where(RuleRunResult.run_id==job.id));db.delete(job)
    db.commit()
    deadline=time.monotonic()+2
    for _ in range(8):
        job_id=db.scalar(select(RuleRun.id).where(RuleRun.status.in_(('previewing','queued','running'))).order_by(RuleRun.updated_at,RuleRun.id).limit(1))
        if not job_id:break
        step(db,job_id)
        if time.monotonic()>=deadline:break
