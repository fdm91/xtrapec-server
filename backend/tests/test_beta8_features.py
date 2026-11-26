"""Isolated regression tests for beta.8 scheduling and quota semantics."""
from unittest.mock import Mock, patch
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import LdapConfiguration, User, AuditEvent
from app.services.imap_quota import quota_from_connection
from app.services.ldap_sync import reconcile_directory
from app.routes.ldap_directory import DirectorySettings


def test_quota_90_percent():
    c=Mock();c.getquotaroot.return_value=('OK',[b'INBOX',b'QUOTAROOT INBOX ""',b'QUOTA "" (STORAGE 900 1000)'])
    assert quota_from_connection(c,'INBOX') == {'used_kib':900,'limit_kib':1000,'percent':90.0}


def test_quota_unsupported():
    c=Mock();c.getquotaroot.return_value=('NO',[b'unsupported'])
    assert quota_from_connection(c,'INBOX') is None


def test_ldap_schedule_disabled_by_default():
    assert DirectorySettings.model_fields['sync_interval_minutes'].default == 0


def test_empty_directory_fails_closed_without_changes():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(User(username='local',email='local@example.test',password_hash='x'))
        db.commit()
        try:
            reconcile_directory(db,Mock(),[],[])
            assert False, 'Empty LDAP result must fail closed'
        except ValueError:
            pass
        assert len(db.scalars(select(User)).all()) == 1
        assert not db.scalars(select(AuditEvent)).all()
    engine.dispose()
