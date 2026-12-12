"""Regression tests for first import and the immutable historical UID boundary.

No real IMAP credentials, external providers, or mailboxes are required.
"""
from datetime import date, datetime, timezone
from email.message import EmailMessage
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import AuditEvent, Mailbox, Message
from app.schemas import MailboxIn
from app.services.imap_sync import sync_mailbox


def raw_eml(subject):
    mail = EmailMessage()
    mail['From'] = 'test@example.com'
    mail['To'] = 'inbox@example.org'
    mail['Subject'] = subject
    mail['Date'] = 'Sat, 01 Jan 2000 08:00:00 +0100'  # Intentionally misleading.
    mail.set_content(f'Test body {subject}')
    return mail.as_bytes()


class FakeImap:
    def __init__(self, messages, *, validity=99, uidnext=4):
        # Each message tuple is (server INTERNALDATE, raw EML)
        self.messages = messages
        self.validity = validity
        self.uidnext = uidnext
        self.read_only = False
        self.logout_called = False
        self.fetches = []

    def select(self, folder, readonly=False):
        self.read_only = readonly
        return 'OK', [b'4']

    def response(self, key):
        return key, [str(self.uidnext if key == 'UIDNEXT' else self.validity).encode()]

    def uid(self, command, *args):
        if command == 'search':
            low, high = args[2].split(':')
            upper = 9999999 if high == '*' else int(high)
            matching = [uid for uid in sorted(self.messages) if int(low) <= uid <= upper]
            return 'OK', [' '.join(map(str, matching)).encode()]
        if command == 'fetch':
            uid, query = int(args[0]), args[1]
            self.fetches.append((uid, query))
            if uid not in self.messages:
                return 'OK', []
            received, raw = self.messages[uid]
            if 'RFC822.SIZE' in query:
                imapdate = received.strftime('%d-%b-%Y %H:%M:%S %z')
                return 'OK', [(f'1 (RFC822.SIZE {len(raw)} INTERNALDATE "{imapdate}")'.encode(), b'')]
            assert 'BODY.PEEK[]' in query, 'The worker must not set the server Seen flag.'
            return 'OK', [(b'1 (BODY[] {123}', raw), b')']
        raise AssertionError(command)

    def logout(self):
        self.logout_called = True


@pytest.fixture
def db():
    engine = create_engine('sqlite+pysqlite://', connect_args={'check_same_thread': False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


def box_for(db, policy, cutoff=None):
    box = Mailbox(name='Inbox', email_address='inbox@example.org',
                  imap_host='imap.example.org', imap_username='test', imap_password_encrypted='secret',
                  smtp_host='smtp.example.org', smtp_username='test', smtp_password_encrypted='secret',
                  initial_sync_policy=policy, initial_sync_cutoff_date=cutoff)
    db.add(box)
    db.commit()
    return box


def run_sync(db, box, fake):
    with patch('app.services.imap_sync.imap_connect', return_value=fake), \
         patch('app.services.imap_sync.store_eml', side_effect=lambda *args: '/data/test.eml'), \
         patch('app.services.imap_sync.get_settings', return_value=SimpleNamespace(max_message_bytes=1000000)):
        return sync_mailbox(db, box)


def messages():
    return {
        1: (datetime(2026, 11, 20, 22, 59, tzinfo=timezone.utc), raw_eml('Before')),
        2: (datetime(2026, 11, 20, 23, 10, tzinfo=timezone.utc), raw_eml('After midnight Rome')),
        3: (datetime(2026, 11, 21, 8, 30, tzinfo=timezone.utc), raw_eml('Later')),
        # Arrived just after SELECT; UID 4 is NOT part of the historical set.
        4: (datetime(2026, 11, 19, 12, 0, tzinfo=timezone.utc), raw_eml('New with misleading old date')),
    }


@pytest.mark.parametrize('policy,cutoff,expected', [
    ('none', None, set()),
    ('all', None, {1, 2, 3}),
    ('until_date', date(2026, 11, 20), {1}),
    ('until_date', date(2026, 11, 21), {1, 2, 3}),
])
def test_three_policies_and_new_arrival_isolation(db, policy, cutoff, expected):
    box = box_for(db, policy, cutoff)
    fake = FakeImap(messages(), uidnext=4)
    assert run_sync(db, box, fake) == 4
    rows = list(db.scalars(select(Message)))
    actual_managed = {row.imap_uid for row in rows if row.workflow_state == 'managed'}
    assert actual_managed == expected
    assert box.initial_snapshot_max_uid == 3
    assert box.initial_sync_imported_count == 3
    assert box.initial_sync_managed_count == len(expected)
    assert box.initial_sync_completed_at is not None
    assert fake.read_only and fake.logout_called
    assert run_sync(db, box, fake) == 0
    assert db.query(Message).count() == 4  # idempotency
    assert db.query(AuditEvent).filter_by(action='mailbox.initial_sync_completed').count() == 1
    assert db.query(AuditEvent).filter_by(action='message.initial_auto_managed').count() == len(expected)


def test_snapshot_survives_restart_and_preserves_new_uids(db):
    box = box_for(db, 'all')
    # This test artificially truncates the batch to simulate a restart with a
    # persisted UID boundary. UIDs 4 and 5 are added while importing.
    import app.services.imap_sync as service
    fake = FakeImap({k: messages()[k] for k in (1, 2, 3)}, uidnext=4)
    with patch.object(service, 'BATCH_SIZE', 1):
        assert run_sync(db, box, fake) == 1
        assert box.initial_snapshot_max_uid == 3
        assert box.initial_sync_completed_at is None
        fake.messages[4] = (datetime.now(timezone.utc), raw_eml('Just arrived'))
        fake.messages[5] = (datetime.now(timezone.utc), raw_eml('Also arrived'))
        run_sync(db, box, fake)
        run_sync(db, box, fake)
        assert box.initial_sync_completed_at is not None
        run_sync(db, box, fake)
        run_sync(db, box, fake)
    actual = {m.imap_uid: m.workflow_state for m in db.scalars(select(Message))}
    assert actual == {1: 'managed', 2: 'managed', 3: 'managed', 4: 'unmanaged', 5: 'unmanaged'}
    assert box.initial_sync_imported_count == 3


def test_uidvalidity_change_during_initial_import_stops_safely(db):
    box = box_for(db, 'all')
    fake = FakeImap(messages(), uidnext=4)
    import app.services.imap_sync as service
    with patch.object(service, 'BATCH_SIZE', 1):
        run_sync(db, box, fake)
    fake.validity += 1
    with pytest.raises(RuntimeError, match='manual recovery required'):
        run_sync(db, box, fake)
    assert box.initial_sync_completed_at is None
    assert db.query(Message).count() == 1


def test_large_message_cannot_be_silently_skipped(db):
    box = box_for(db, 'all')
    fake = FakeImap({1: (datetime.now(timezone.utc), raw_eml('too large'))}, uidnext=2)
    with patch('app.services.imap_sync.imap_connect', return_value=fake), \
         patch('app.services.imap_sync.store_eml', side_effect=lambda *args: '/data/test.eml'), \
         patch('app.services.imap_sync.get_settings', return_value=SimpleNamespace(max_message_bytes=16)):
        with pytest.raises(RuntimeError, match='MAX_MESSAGE_BYTES'):
            sync_mailbox(db, box)
    assert box.next_uid == 1
    assert box.initial_sync_completed_at is None
    assert db.query(Message).count() == 0


def test_mailbox_create_policy_validation():
    base = dict(name='test', email_address='test@pec.example', imap_host='imap.example',
                imap_username='admin', imap_password='test', smtp_host='smtp.example',
                smtp_username='admin', smtp_password='test')
    with pytest.raises(ValidationError):
        MailboxIn.model_validate(base)  # explicit choice required
    with pytest.raises(ValidationError):
        MailboxIn.model_validate({**base, 'initial_sync_policy': 'until_date'})
    with pytest.raises(ValidationError):
        MailboxIn.model_validate({**base, 'initial_sync_policy': 'none',
                                  'initial_sync_cutoff_date': '2026-11-20'})
    assert MailboxIn.model_validate({**base, 'initial_sync_policy': 'until_date',
                                     'initial_sync_cutoff_date': '2026-11-20'}).initial_sync_cutoff_date == date(2026, 11, 20)



@pytest.mark.parametrize('fault', ['metadata', 'body', 'truncated', 'search'])
def test_incomplete_imap_response_retains_cursor_and_retries(db, fault):
    class Incomplete(FakeImap):
        def uid(self, command, *args):
            status, data = super().uid(command, *args)
            if command == 'search':
                return (status, [None]) if fault == 'search' else (status, data)
            if fault == 'metadata' and 'RFC822.SIZE' in args[1]:
                return 'OK', [None]
            if 'BODY.PEEK[]' in args[1]:
                if fault == 'body':
                    return 'OK', [None]
                if fault == 'truncated':
                    return 'OK', [(data[0][0], data[0][1][:-1]), b')']
            return status, data

    box = box_for(db, 'all')
    source = {1: messages()[1], 2: messages()[2]}
    with pytest.raises(RuntimeError, match='IMAP'):
        run_sync(db, box, Incomplete(source, uidnext=3))
    assert box.next_uid == 1
    assert box.initial_sync_completed_at is None
    assert db.query(Message).count() == 0
    assert run_sync(db, box, FakeImap(source, uidnext=3)) == 2
    assert {row.imap_uid for row in db.scalars(select(Message))} == {1, 2}


def test_confirmed_expunge_during_body_fetch(db):
    class Expunging(FakeImap):
        def uid(self, command, *args):
            if command == 'fetch' and args[0] == '1' and 'BODY.PEEK[]' in args[1]:
                self.messages.pop(1)
                return 'OK', [None]
            return super().uid(command, *args)

    box = box_for(db, 'all')
    assert run_sync(db, box, Expunging({1: messages()[1], 2: messages()[2]}, uidnext=3)) == 1
    assert {row.imap_uid for row in db.scalars(select(Message))} == {2}
    assert box.next_uid == 3
    assert box.initial_sync_completed_at is not None
