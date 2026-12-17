"""Serialize worker cycles across processes, even across DB commits.

Dedicated connection and session-level PostgreSQL advisory lock. The lock is
not held by an ORM connection that can be returned to the pool on commit.
This prevents the old worker crash-recovery code mistaking another live sender
for a crashed process. It is not horizontal processing or SMTP exactly-once.
"""
from contextlib import contextmanager
from threading import Lock
from sqlalchemy import text
from sqlalchemy.pool import NullPool
from sqlalchemy import create_engine
from app.database import engine

LOCK_ID=87204119213020
_local=Lock()

@contextmanager
def worker_guard():
    if engine.dialect.name!='postgresql':
        # SQLite is isolated development only, no inter-process guarantee.
        acquired=_local.acquire(blocking=False)
        try:yield acquired
        finally:
            if acquired:_local.release()
        return
    dedicated=create_engine(engine.url,poolclass=NullPool,pool_pre_ping=True, hide_parameters=True)
    try:
        with dedicated.connect().execution_options(isolation_level='AUTOCOMMIT') as conn:
            acquired=bool(conn.scalar(text('SELECT pg_try_advisory_lock(:key)'),{'key':LOCK_ID}))
            try:yield acquired
            finally:
                if acquired:conn.execute(text('SELECT pg_advisory_unlock(:key)'),{'key':LOCK_ID})
    finally:dedicated.dispose()


def mailbox_lock_id(mailbox_id: str) -> int:
    """Stable namespace, independent of Python's randomized hash()."""
    from hashlib import sha256
    return int.from_bytes(sha256(('xtrapec:imap:'+mailbox_id).encode()).digest()[:8],'big',signed=True)


@contextmanager
def mailbox_session(mailbox_id: str):
    """Pin a mailbox-specific PostgreSQL session lock to the ORM connection.

    All cursor/message commits use that same physical connection. An invalidated
    connection may NOT be transparently replaced: a new session would not own
    the lock. This permits opt-in IMAP-only workers; no SMTP runs in that role.
    SQLite remains single-process development only.
    """
    from sqlalchemy import event
    from app.database import SessionLocal
    if engine.dialect.name!='postgresql':
        with SessionLocal() as db:yield db
        return
    dedicated=create_engine(engine.url,poolclass=NullPool,pool_pre_ping=False, hide_parameters=True)
    opened=False
    @event.listens_for(dedicated,'connect')
    def prohibit_reconnect(dbapi_connection,connection_record):
        nonlocal opened
        if opened:
            dbapi_connection.close()
            raise RuntimeError('Mailbox lock connection lost; abandon sync')
        opened=True
    try:
        with dedicated.connect() as conn:
            key=mailbox_lock_id(mailbox_id)
            acquired=bool(conn.scalar(text('SELECT pg_try_advisory_lock(:key)'),{'key':key}))
            conn.commit()
            if not acquired:
                yield None;return
            try:
                with SessionLocal(bind=conn) as db:yield db
            finally:
                # PostgreSQL releases the lock when this physical connection dies.
                if not conn.invalidated and not conn.closed:
                    if conn.in_transaction():conn.rollback()
                    conn.execute(text('SELECT pg_advisory_unlock(:key)'),{'key':key})
                    conn.commit()
    finally:dedicated.dispose()


def try_mailbox_transaction_lock(db, mailbox_id: str) -> bool:
    """Share the worker's lock namespace until the API transaction ends.

    SQLite is isolated development only; no cross-process guarantee.
    Call before reading mutable mailbox state, and commit only after all writes.
    """
    if db.get_bind().dialect.name != 'postgresql':
        return True
    return bool(db.scalar(text('SELECT pg_try_advisory_xact_lock(:key)'),
                          {'key': mailbox_lock_id(mailbox_id)}))
