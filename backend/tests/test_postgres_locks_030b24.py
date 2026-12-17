"""Run only against an explicitly provided isolated PostgreSQL test instance.
No schema changes; synthetic factor-test rows are removed in a finally block.
"""
import os
from uuid import uuid4
from sqlalchemy import create_engine,text
import pytest
from app.services import worker_guard as guard

URL=os.environ.get('XTRAPEC_TEST_PG_URL')
pytestmark=pytest.mark.skipif(not URL,reason='Explicit isolated PostgreSQL test URL not provided')

@pytest.fixture
def pg(monkeypatch):
    e=create_engine(URL)
    assert e.dialect.name=='postgresql'
    monkeypatch.setattr(guard,'engine',e)
    yield e
    e.dispose()


def test_distinct_mailboxes_and_lock_survives_commit(pg):
    a,b=str(uuid4()),str(uuid4())
    with guard.mailbox_session(a) as db:
        assert db is not None
        pid=db.scalar(text('select pg_backend_pid()'));db.commit()
        assert db.scalar(text('select pg_backend_pid()'))==pid;db.commit()
        with guard.mailbox_session(a) as blocked:assert blocked is None
        with guard.mailbox_session(b) as other:assert other is not None
    with guard.mailbox_session(a) as next_db:assert next_db is not None


def test_connection_loss_disallows_reconnect(pg):
    mid=str(uuid4())
    with guard.mailbox_session(mid) as db:
        conn=db.connection();db.commit();conn.invalidate()
        # No replacement physical connection can run SQL without the original lock.
        with pytest.raises(Exception):db.scalar(text('select 1'))
        db.rollback()
    with guard.mailbox_session(mid) as other:assert other is not None


def test_concurrent_passkey_removal_preserves_required_factor(pg, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime, timedelta, timezone
    from threading import Barrier
    from fastapi import HTTPException, Request
    from sqlalchemy import delete, select
    from sqlalchemy.orm import sessionmaker
    from app.models import Passkey, Session, User
    from app.routes import security_factors as factors
    from app.security import hash_password, random_token, token_hash

    maker = sessionmaker(bind=pg, expire_on_commit=False)
    uid, sid = str(uuid4()), str(uuid4())
    keys = [str(uuid4()), str(uuid4())]
    password = 'synthetic-password-42'
    ready = Barrier(2, timeout=10)
    # Isolate the locking invariant from audit configuration in this DB test.
    monkeypatch.setattr(factors, 'audit', lambda *args, **kwargs: None)
    try:
        with maker() as db:
            db.add(User(id=uid, username='factor-test-' + uid, email=uid + '@example.invalid',
                        password_hash=hash_password(password), role='admin', strong_auth_policy='passkey'))
            db.flush()
            db.add(Session(id=sid, user_id=uid, token_hash=token_hash(random_token()),
                           csrf_hash=token_hash(random_token()), mfa_methods=['passkey'],
                           mfa_verified=True, expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)))
            db.add_all([Passkey(id=k, user_id=uid, label='Synthetic', credential_id=k,
                                credential_public_key='synthetic-unused', sign_count=0) for k in keys])
            db.commit()

        def attempt(key_id):
            with maker() as db:
                db.execute(text("SET LOCAL lock_timeout = '10s'"))
                db.execute(text("SET LOCAL statement_timeout = '20s'"))
                user = db.get(User, uid)
                request = Request({'type': 'http'})
                request.state.session = db.get(Session, sid)
                ready.wait()
                try:
                    result = factors.remove_passkey(key_id, factors.RemovePasskey(current_password=password),
                                                    request, user, db)
                    assert result == {'ok': True}
                    return 200
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, keys))
        assert sorted(outcomes) == [200, 409]
        with maker() as db:
            assert len(list(db.scalars(select(Passkey.id).where(Passkey.user_id == uid)))) == 1
    finally:
        with maker() as db:
            db.execute(delete(User).where(User.id == uid))
            db.commit()


@pytest.mark.parametrize('finish', ['commit', 'rollback'])
def test_mapping_transaction_excludes_worker_and_other_admin(pg, finish):
    from sqlalchemy.orm import Session
    from fastapi import HTTPException
    from app.routes.imap_folders import lock_mapping_transaction
    a, b = str(uuid4()), str(uuid4())
    with guard.mailbox_session(a) as worker, Session(pg) as api:
        assert worker is not None
        with pytest.raises(HTTPException) as exc:
            lock_mapping_transaction(api, a)
        assert exc.value.status_code == 409
        api.rollback()
        lock_mapping_transaction(api, b)
        api.rollback()
    with Session(pg) as api, Session(pg) as other:
        lock_mapping_transaction(api, a)
        with guard.mailbox_session(a) as worker:
            assert worker is None
        with guard.mailbox_session(b) as worker:
            assert worker is not None
        with pytest.raises(HTTPException) as exc:
            lock_mapping_transaction(other, a)
        assert exc.value.status_code == 409
        other.rollback()
        getattr(api, finish)()
        lock_mapping_transaction(other, a)
        other.rollback()
    with guard.mailbox_session(a) as worker:
        assert worker is not None


@pytest.mark.parametrize('scenario', ['worker_first', 'apply_first', 'operator_first', 'rollback', 'rollback_batch'])
def test_mapping_apply_race(pg, monkeypatch, scenario):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from fastapi import HTTPException
    from sqlalchemy import delete, select
    from sqlalchemy.orm import sessionmaker
    from app.models import AuditEvent, Mailbox, MailboxFolder, Message, MessageImapLocation, User
    from app.routes import imap_folders as routes
    from app.schemas import FolderMappingIn
    from app.services.folder_mapping import configure_folders
    from test_imap_sources_030b13 import Imap, req

    maker = sessionmaker(bind=pg, expire_on_commit=False)
    uid, bid, other = (str(uuid4()) for _ in range(3))
    entered, release = Event(), Event()
    remote_calls = []

    def connect(box):
        remote_calls.append(box.id)
        if scenario in {'apply_first', 'rollback', 'rollback_batch'}:
            entered.set()
            assert release.wait(10), 'test synchronization timeout'
        return Imap()

    monkeypatch.setattr(routes, 'imap_connect', connect)
    if scenario == 'rollback':
        original_audit = routes.audit

        def fail_audit(db, action, *args, **kwargs):
            original_audit(db, action, *args, **kwargs)
            if action == 'mailbox.folder_mapping_corrected':
                db.flush()
                raise RuntimeError('synthetic rollback')

        monkeypatch.setattr(routes, 'audit', fail_audit)
    elif scenario == 'rollback_batch':
        from app.services import log_delivery

        def fail_enqueue(db, items):
            assert len(items) == 1
            assert db.scalar(select(AuditEvent.id).where(
                AuditEvent.id == items[0].id
            )) == items[0].id
            raise RuntimeError('synthetic rollback')

        monkeypatch.setattr(log_delivery, 'enqueue_many', fail_enqueue)

    def attempt():
        with maker() as db:
            db.execute(text("SET LOCAL lock_timeout = '10s'"))
            db.execute(text("SET LOCAL statement_timeout = '20s'"))
            try:
                result = routes.mapping_apply(bid, fid, payload, req(), db.get(User, uid), db)
                return result['changed']
            except HTTPException as exc:
                db.rollback()
                return exc.status_code
            except RuntimeError as exc:
                if str(exc) != 'synthetic rollback':
                    raise
                return 'rollback'

    try:
        with maker() as db:
            admin = User(id=uid, username='race-' + uid, email=uid + '@example.invalid',
                         role='admin', is_owner=True, password_hash='x')
            box = Mailbox(id=bid, name='Synthetic race', email_address=bid + '@example.invalid',
                          imap_host='imap.invalid', imap_username='synthetic', imap_password_encrypted='x',
                          smtp_host='smtp.invalid', smtp_username='synthetic', smtp_password_encrypted='x',
                          initial_sync_policy='none')
            db.add_all([admin, box]); db.flush()
            folder = configure_folders(db, bid, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
            folder.uidvalidity = '110'
            msg = Message(mailbox_id=bid, direction='inbound', workflow_state='unmanaged',
                          raw_path='synthetic.eml', eml_sha256='a'*64)
            db.add(msg); db.flush()
            fid, mid = folder.id, msg.id
            db.add(MessageImapLocation(message_id=mid, folder_id=fid, uidvalidity='110', imap_uid=8))
            db.commit()
            preview = routes.mapping_preview(bid, fid, 'sent', admin, db)
            assert preview['confirmation']
            payload = routes.MappingApply(target='sent', confirmation=preview['confirmation'])
            db.rollback()

        if scenario == 'worker_first':
            with guard.mailbox_session(bid) as worker:
                assert worker is not None
                assert attempt() == 409
            assert not remote_calls
        elif scenario == 'operator_first':
            # Hold the same row lock used by the workflow endpoint. Observe the
            # actual PostgreSQL lock wait before committing the changed state.
            from time import monotonic, sleep
            with maker() as operator, ThreadPoolExecutor(max_workers=1) as pool:
                msg = operator.scalar(select(Message).where(Message.id == mid).with_for_update())
                pid = operator.scalar(text('select pg_backend_pid()'))
                future = pool.submit(attempt)
                try:
                    deadline = monotonic() + 5
                    while monotonic() < deadline:
                        with pg.connect() as observer:
                            waiting = observer.scalar(text('select exists (select 1 from pg_stat_activity where :pid = any(pg_blocking_pids(pid)))'), {'pid': pid})
                        if waiting:
                            break
                        sleep(.05)
                    else:
                        pytest.fail('mapping_apply did not wait for the operator row lock')
                    msg.workflow_state = 'managed'
                    operator.commit()
                finally:
                    operator.rollback()
                assert future.result(timeout=15) == 409
            assert not remote_calls
        else:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(attempt)
                try:
                    assert entered.wait(10)
                    with guard.mailbox_session(bid) as worker:
                        assert worker is None
                    with guard.mailbox_session(other) as worker:
                        assert worker is not None
                    assert attempt() == 409
                finally:
                    release.set()
                assert future.result(timeout=15) == (1 if scenario == 'apply_first' else 'rollback')
            assert remote_calls == [bid]
        with maker() as db:
            msg, folder = db.get(Message, mid), db.get(MailboxFolder, fid)
            assert msg.direction == ('outbound' if scenario == 'apply_first' else 'inbound')
            assert folder.kind == ('sent' if scenario == 'apply_first' else 'inbound')
            assert msg.workflow_state == {'apply_first': 'not_applicable', 'operator_first': 'managed'}.get(scenario, 'unmanaged')
            assert msg.raw_path == 'synthetic.eml' and msg.eml_sha256 == 'a'*64
            assert len(list(db.scalars(select(AuditEvent.id).where(AuditEvent.mailbox_id == bid)))) == (2 if scenario == 'apply_first' else 0)
        with guard.mailbox_session(bid) as worker:
            assert worker is not None
    finally:
        release.set()
        with maker() as db:
            db.execute(delete(AuditEvent).where(AuditEvent.mailbox_id == bid))
            db.execute(delete(Mailbox).where(Mailbox.id == bid))
            db.execute(delete(User).where(User.id == uid))
            db.commit()


@pytest.mark.skipif(os.getenv('XTRAPEC_MAPPING_BENCH') != '1', reason='Explicit mapping benchmark opt-in')
def test_mapping_c32_performance(pg, monkeypatch, tmp_path):
    from hashlib import sha256
    from time import perf_counter
    from sqlalchemy import delete, select, func, event
    from sqlalchemy.orm import sessionmaker
    from app.config import get_settings
    from app.models import AuditEvent, Mailbox, MailboxFolder, Message, MessageImapLocation, User
    from app.routes import imap_folders as routes
    from app.schemas import FolderMappingIn
    from app.services.folder_mapping import configure_folders
    from app.services.storage import store_eml
    from test_imap_sources_030b13 import Imap, req

    maker = sessionmaker(bind=pg, expire_on_commit=False)
    uid, bid, other = (str(uuid4()) for _ in range(3))
    monkeypatch.setattr(get_settings(), 'storage_root', str(tmp_path))
    monkeypatch.setattr(routes, 'imap_connect', lambda box: Imap())
    stats = {'sql': 0, 'lock_at': None, 'probe_s': 0.0}
    original_lock = routes.lock_mapping_transaction

    def count_sql(*args):
        stats['sql'] += 1

    def observed_lock(db, box_id):
        original_lock(db, box_id)
        stats['lock_at'] = perf_counter()
        start = perf_counter()
        with guard.mailbox_session(box_id) as worker:
            assert worker is None
        with guard.mailbox_session(other) as worker:
            assert worker is not None
            assert worker.scalar(text('select 1')) == 1
        stats['probe_s'] = perf_counter() - start

    monkeypatch.setattr(routes, 'lock_mapping_transaction', observed_lock)
    try:
        with maker() as db:
            admin = User(id=uid, username='bench-' + uid, email=uid + '@example.invalid',
                         role='admin', is_owner=True, password_hash='x')
            box = Mailbox(id=bid, name='Synthetic benchmark', email_address=bid + '@example.invalid',
                          imap_host='imap.invalid', imap_username='synthetic', imap_password_encrypted='x',
                          smtp_host='smtp.invalid', smtp_username='synthetic', smtp_password_encrypted='x',
                          initial_sync_policy='none')
            db.add_all([admin, box]); db.flush()
            folder = configure_folders(db, bid, [FolderMappingIn(remote_name='Sent', kind='inbound')])[0]
            folder.uidvalidity = '110'; folder.next_uid = 5001
            fid = folder.id
            db.flush()
            for i in range(1, 5001):
                raw = f'From: fixture@example.invalid\r\nSubject: synthetic {i}\r\n\r\nBody\r\n'.encode()
                path = store_eml(bid, '110', i, raw)
                mid = str(uuid4())
                db.add(Message(id=mid, mailbox_id=bid, direction='inbound', workflow_state='unmanaged',
                               raw_path=path, eml_sha256=sha256(raw).hexdigest(), size_bytes=len(raw)))
                db.flush()
                db.add(MessageImapLocation(message_id=mid, folder_id=fid, uidvalidity='110', imap_uid=i))
            db.commit()
        event.listen(pg, 'before_cursor_execute', count_sql)
        try:
            for phase in ('preview', 'apply'):
                with maker() as db:
                    admin = db.get(User, uid)
                    db.execute(text("SET LOCAL lock_timeout = '10s'"))
                    db.execute(text("SET LOCAL statement_timeout = '120s'"))
                    stats['sql'] = 0
                    start = perf_counter()
                    if phase == 'preview':
                        preview = routes.mapping_preview(bid, fid, 'sent', admin, db)
                        assert preview['eligible_messages'] == 5000 and preview['confirmation']
                        db.rollback()
                    else:
                        result = routes.mapping_apply(bid, fid, routes.MappingApply(target='sent', confirmation=preview['confirmation']), req(), admin, db)
                        assert result['changed'] == 5000
                    end = perf_counter()
                    print(f'C32 {phase}: elapsed_s={end-start:.3f} lock_upper_s={end-stats["lock_at"]:.3f} sql_calls={stats["sql"]} lock_probe_s={stats["probe_s"]:.3f}', flush=True)
                with guard.mailbox_session(bid) as worker:
                    assert worker is not None
        finally:
            event.remove(pg, 'before_cursor_execute', count_sql)
        with maker() as db:
            assert db.get(MailboxFolder, fid).kind == 'sent'
            assert db.scalar(select(func.count()).select_from(Message).where(Message.mailbox_id == bid, Message.direction == 'outbound')) == 5000
            assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.mailbox_id == bid, AuditEvent.action == 'message.mapping_corrected')) == 5000
    finally:
        with maker() as db:
            db.execute(delete(AuditEvent).where(AuditEvent.mailbox_id == bid))
            db.execute(delete(Mailbox).where(Mailbox.id == bid))
            db.execute(delete(User).where(User.id == uid))
            db.commit()
