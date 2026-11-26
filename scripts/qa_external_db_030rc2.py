"""Isolated runner only, with synthetic PostgreSQL credentials and QA DNS names."""
import socket
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from app.database import engine, verify_external_connection
from app.config import get_settings

cfg=get_settings()
assert cfg.database_mode=='external' and cfg.postgres_host=='qa-pg' and cfg.postgres_db=='xtrapec_qa_external' and cfg.postgres_user=='qa_external'
with engine.connect() as conn:
    verify_external_connection(conn,cfg)
    assert conn.scalar(text('SELECT version_num FROM alembic_version'))=='024_storage_monitor'
    assert conn.scalar(text("SELECT to_regclass('public.storage_alert_state') IS NOT NULL"))
assert socket.gethostbyname('qa-pg')==socket.gethostbyname('qa-pg-wrong')
wrong=create_engine(engine.url.set(host='qa-pg-wrong'),hide_parameters=True)
try:
    try:
        with wrong.connect():
            raise AssertionError('TLS hostname mismatch was accepted')
    except OperationalError as exc:
        detail=str(exc.orig).lower()
        assert 'certificate' in detail and ('host name' in detail or 'hostname' in detail), 'Expected certificate hostname verification failure'
finally:
    wrong.dispose();engine.dispose()
print('External PostgreSQL verify-full PASS; wrong DNS hostname rejected; migration head 024_storage_monitor')
