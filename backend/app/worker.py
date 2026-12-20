"""Serialized DB-backed poller. Keep one replica; PostgreSQL guards accidental overlap."""
import logging
import time
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.config import get_settings
from app.database import SessionLocal, verify_external_connection
from app.models import Mailbox, Session as AuthSession, LdapConfiguration, WorkerHealth
from app.services.worker_guard import worker_guard, mailbox_session
from app.services.imap_sync import sync_mailbox, PrimaryMailboxUnavailable
from app.services.notifications import create_notifications
from app.services.ldap_directory import read_directory
from app.services.ldap_sync import reconcile_directory,configuration_snapshot,lock_current_configuration,StaleDirectorySnapshot
from app.services.system_mail import process_outbox
from app.services.quota_monitor import monitor_quotas
from app.services.bulk_campaigns import worker_once as process_bulk_campaign
from app.services.browser_push import process_push

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
log = logging.getLogger('xtrapec.worker')


_reconcile_cursor=''
_last_reconcile=0.0
_last_archive_attempt=0.0


def _sync_one(box_id, now):
    with mailbox_session(box_id) as db:
        if db is None:return 0
        box=db.get(Mailbox,box_id)
        if not box or not box.active:return 0
        when=box.last_sync_at
        if when and when.tzinfo is None:when=when.replace(tzinfo=timezone.utc)
        if when and now-when<timedelta(seconds=box.poll_seconds):return 0
        try:
            from app.services.provider_runtime import ProviderRuntime
            from app.services.provider_imap import ProviderBlocked
            retention=ProviderRuntime(db)
            # Reconcile durable attempts before ingestion even when new writes are disabled.
            # Do not let an unresolved APPEND cross a cursor or trigger business rules.
            prior=retention.tick(box_id,before_sync=True)
            if retention.journal.uncertain(box_id,append_only=True):
                raise ProviderBlocked('RestoreIngestionReconciliationRequired')
            db.refresh(box)
            if not box.active:return 0
            processed=sync_mailbox(db,box)
            db.refresh(box)
            if prior is None and box.active and box.last_sync_at is not None and not box.last_error:
                retention.tick(box_id)
            if processed:log.info('Synced mailbox=%s messages=%s',box.id,processed)
            return 0
        except Exception as exc:
            db.rollback();box=db.get(Mailbox,box_id)
            if not box or not box.active:return 1
            previous_error=box.last_error
            if isinstance(exc,PrimaryMailboxUnavailable):
                box.consecutive_access_failures=min(1000000,(box.consecutive_access_failures or 0)+1)
                box.last_access_check_at=datetime.now(timezone.utc)
            box.last_sync_at=datetime.now(timezone.utc);box.last_error=type(exc).__name__
            if previous_error!=box.last_error:create_notifications(db,box,'sync_error')
            db.commit();log.warning('Failed mailbox sync=%s type=%s',box_id,type(exc).__name__)
            return 1


def _imap_cycle(now):
    errors=0
    with SessionLocal() as db:
        try:
            from app.services.host_storage import monitor_retention
            monitor_retention(db, get_settings())
        except Exception:
            db.rollback()
            log.exception('Retention monitor failed')
            errors += 1
    with SessionLocal() as db:
        ids=list(db.scalars(select(Mailbox.id).where(Mailbox.active.is_(True)).order_by(Mailbox.name)))
        concurrency=get_settings().worker_imap_concurrency if db.bind.dialect.name=='postgresql' else 1
    if concurrency>1 and ids:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=concurrency,thread_name_prefix='imap') as pool:
            errors+=sum(pool.map(lambda mid:_sync_one(mid,now),ids))
    else:
        errors+=sum(_sync_one(mid,now) for mid in ids)
    return errors


def _run_cycle():
    global _reconcile_cursor,_last_reconcile,_last_archive_attempt
    from app.models import InstallationMode
    with SessionLocal() as db:
        installation=db.get(InstallationMode,1)
        if installation is None and db.bind.dialect.name!='sqlite':raise RuntimeError('Installation mode migration missing')
        if installation and installation.mode=='pending':return 0
        enterprise=installation is None or installation.mode=='enterprise'
    now=datetime.now(timezone.utc)
    errors=_imap_cycle(now) if get_settings().worker_mode=='combined' else 0
    with SessionLocal() as db:
        # Scheduled LDAP reconciliation is opt-in, single-worker only. A failed
        # attempt is timestamped to avoid retry storms; errors never expose bind secrets.
        config = db.get(LdapConfiguration, 1)
        if enterprise and config and config.enabled and config.sync_interval_minutes > 0:
            last = config.last_sync_at
            if last and last.tzinfo is None:
                last = last.replace(tzinfo=timezone.utc)
            if last is None or now - last >= timedelta(minutes=config.sync_interval_minutes):
                snapshot=configuration_snapshot(config)
                try:
                    directory_users, directory_groups = read_directory(config)
                    config=lock_current_configuration(db,snapshot)
                    reconcile_directory(db, config, directory_users, directory_groups)
                except StaleDirectorySnapshot:
                    db.rollback()
                    log.info('Scheduled LDAP result superseded; no changes applied')
                except Exception as exc:
                    errors+=1
                    db.rollback()
                    try:
                        config=lock_current_configuration(db,snapshot)
                        config.last_sync_at = now
                        config.last_sync_error = type(exc).__name__[:100]
                        db.commit()
                    except StaleDirectorySnapshot:
                        db.rollback()
                    log.warning('Scheduled LDAP synchronization failed: %s',type(exc).__name__)
        try:
            monitor_quotas(db, now=now)
        except Exception:
            errors+=1
            log.exception('Quota monitor failed')
            db.rollback()
        try:
            from app.services.host_storage import monitor_storage
            if get_settings().host_storage_monitor_enabled:
                monitor_storage(db, now=datetime.now(timezone.utc))
        except Exception as exc:
            errors+=1;db.rollback();log.warning('Host storage monitor failed: %s',type(exc).__name__)
        # Outbox is independent of PEC SMTP; send failures never interrupt IMAP.
        try:
            process_outbox(db)
        except Exception:
            errors+=1
            log.exception('System notification delivery failed')
            db.rollback()
        try:
            if enterprise:process_bulk_campaign(db)
        except Exception:
            errors+=1
            log.exception('Bulk PEC campaign processing failed')
            db.rollback()
        try:
            from app.cli.reconcile_campaigns import automatic_reconciliation
            if time.monotonic()-_last_reconcile>=60:
                _last_reconcile=time.monotonic()
                _reconcile_cursor,_=automatic_reconciliation(db,after=_reconcile_cursor,limit=1)
        except Exception as exc:
            errors+=1;db.rollback();log.warning('Campaign reconciliation failed: %s',type(exc).__name__)
        try:
            process_push(db)
        except Exception as exc:
            errors+=1
            log.warning('Browser push failed: %s',type(exc).__name__);db.rollback()
        try:
            from app.services.mobile_push import process_mobile_push
            process_mobile_push(db)
        except Exception as exc:
            errors+=1;db.rollback();log.warning('Android push failed: %s',type(exc).__name__)
        try:
            from app.services.rule_runs import worker_once as process_rule_runs
            process_rule_runs(db)
        except Exception as exc:
            errors+=1;db.rollback();log.warning('Historical rule worker failed: %s',type(exc).__name__)
        try:
            from app.services.antivirus import worker_step as scan_mail
            scan_mail(db)
        except Exception as exc:
            errors+=1
            db.rollback()
            log.warning('Antivirus worker failed: %s',type(exc).__name__)
        # Expired authentication sessions are cleaned automatically.
        db.query(AuthSession).filter(AuthSession.expires_at < datetime.now(timezone.utc)).delete()
        db.commit()
    cfg=get_settings()
    if cfg.audit_checkpoint_dir and cfg.audit_checkpoint_interval_hours and (_last_archive_attempt==0 or time.monotonic()-_last_archive_attempt>=cfg.audit_checkpoint_interval_hours*3600):
        _last_archive_attempt=time.monotonic()
        try:
            from pathlib import Path
            from app.services.audit_archive import archive_if_due
            root=Path(cfg.audit_checkpoint_dir)
            with SessionLocal() as archive_db:archive_if_due(archive_db,root,cfg.audit_checkpoint_interval_hours,datetime.now(timezone.utc))
        except Exception as exc:
            errors+=1;log.warning('Audit archive failed: %s',type(exc).__name__)
    return errors


def run_once():
    if get_settings().worker_mode=='imap':
        from app.database import engine
        if engine.dialect.name!='postgresql':raise RuntimeError('Distributed IMAP workers require PostgreSQL')
        from app.models import InstallationMode
        with SessionLocal() as db:
            installation=db.get(InstallationMode,1)
            if not installation:raise RuntimeError('Installation mode migration missing')
            if installation.mode=='pending':return True
        _imap_cycle(datetime.now(timezone.utc))
        return True
    with worker_guard() as acquired:
        if not acquired:return False
        started=datetime.now(timezone.utc); tick=time.monotonic(); errors=1
        with SessionLocal() as db:
            health=db.get(WorkerHealth,1) or WorkerHealth(id=1,errors=0)
            health.started_at=started;db.add(health);db.commit()
        try:
            errors=_run_cycle()
        finally:
            with SessionLocal() as db:
                health=db.get(WorkerHealth,1)
                health.finished_at=datetime.now(timezone.utc)
                health.duration_ms=min(2147483647,int((time.monotonic()-tick)*1000))
                health.errors=errors;db.commit()
        return True


def main():
    log.info('XtraPEC worker started version=%s mode=%s',get_settings().app_version,get_settings().worker_mode)
    with SessionLocal() as db:
        if get_settings().database_mode=='external':verify_external_connection(db.connection())
        from app.services.storage import require_archive_ready
        require_archive_ready(db)
    if get_settings().worker_mode!='imap':
        from threading import Thread
        from app.services.log_delivery import run_forwarder
        Thread(target=run_forwarder,name='audit-forwarder',daemon=True).start()
        from app.services.backup_jobs import run_backups
        Thread(target=run_backups,name='backup-runner',daemon=True).start()
    while True:
        try:
            run_once()
        except Exception:
            log.exception('Worker loop failure')
        time.sleep(get_settings().worker_poll_seconds)


if __name__ == '__main__':
    main()
