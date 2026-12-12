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
