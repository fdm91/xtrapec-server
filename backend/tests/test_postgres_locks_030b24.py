"""Run only against an explicitly provided isolated PostgreSQL test instance.
No tables are created or changed; all operations are session advisory locks.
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
