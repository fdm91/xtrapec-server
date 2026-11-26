"""Beta.7: bounded, audit-logged bulk export, no partial authorization leak."""
import asyncio
from pathlib import Path
from unittest.mock import MagicMock, patch
from zipfile import ZipFile
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import User, Mailbox, MailboxGrant, Message, AuditEvent
from app.schemas import BulkDownloadIn
from app.routes.messages import download_selected_eml


@pytest.fixture
def data(tmp_path):
    engine = create_engine('sqlite+pysqlite://', connect_args={'check_same_thread': False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    user = User(username='reader', email='reader@example.test', role='readonly', password_hash='x')
    db.add(user); db.flush()
    box_a = Mailbox(name='A', email_address='a@pec.test', imap_host='imap.test', imap_username='a',
                    imap_password_encrypted='x', smtp_host='smtp.test', smtp_username='a',
                    smtp_password_encrypted='x', initial_sync_policy='none', mode='shared')
    box_b = Mailbox(name='B', email_address='b@pec.test', imap_host='imap.test', imap_username='b',
                    imap_password_encrypted='x', smtp_host='smtp.test', smtp_username='b',
                    smtp_password_encrypted='x', initial_sync_policy='none', mode='shared')
    db.add_all([box_a, box_b]); db.flush()
    db.add(MailboxGrant(user_id=user.id, mailbox_id=box_a.id, can_read=True))
    paths = {}
    messages = []
    for index, box in enumerate([box_a, box_a, box_b], start=1):
        raw = f'From: sender@example.test\nTo: receiver@pec.test\nSubject: PEC {index}\n\nmessage {index}\n'.encode()
        path = tmp_path / f'original-{index}.eml'
        path.write_bytes(raw)
        msg = Message(mailbox_id=box.id, direction='inbound', sender='sender@example.test',
                      recipients=['receiver@pec.test'], raw_path=f'path-{index}', subject=f'PEC {index}')
        db.add(msg); db.flush()
        paths[msg.raw_path] = path
        messages.append(msg)
    db.commit()
    request = MagicMock(); request.client.host = '127.0.0.1'
    try:
        yield db, user, messages, paths, request
    finally:
        db.close(); engine.dispose()


def test_bulk_export_for_read_only_preserves_exact_emls_and_audits(data):
    db, user, messages, paths, req = data
    with patch('app.routes.messages.resolve_eml', side_effect=lambda raw_path: paths[raw_path]):
        response = download_selected_eml(BulkDownloadIn(message_ids=[m.id for m in messages[:2]]), req, user, db)
    assert response.media_type == 'application/zip'
    zip_path = Path(response.path)
    try:
        with ZipFile(zip_path) as archive:
            assert len(archive.namelist()) == 2
            for index, msg in enumerate(messages[:2], start=1):
                assert archive.read(f'{index:03d}-{msg.id}.eml') == paths[msg.raw_path].read_bytes()
        events = db.scalars(select(AuditEvent).where(AuditEvent.action == 'message.download_eml')).all()
        assert len(events) == 2
        assert all(event.details['bulk'] for event in events)
        assert db.query(AuditEvent).filter_by(action='message.download_eml_zip').count() == 1
    finally:
        asyncio.run(response.background())
    assert not zip_path.exists(), 'Temporary ZIP must be deleted after response completion'


def test_bulk_export_rejects_entire_selection_if_one_mailbox_is_forbidden(data):
    db, user, messages, paths, req = data
    with patch('app.routes.messages.resolve_eml', side_effect=lambda raw_path: paths[raw_path]):
        with pytest.raises(HTTPException) as error:
            download_selected_eml(BulkDownloadIn(message_ids=[messages[0].id, messages[2].id]), req, user, db)
    assert error.value.status_code == 403
    assert db.query(AuditEvent).count() == 0


def test_bulk_export_rejects_missing_file_and_excessive_archive(data):
    db, user, messages, paths, req = data
    with patch('app.routes.messages.resolve_eml', side_effect=lambda raw_path: paths[raw_path] if raw_path != messages[1].raw_path else Path('/tmp/non-existent-xtrapec-test.eml')):
        with pytest.raises(HTTPException) as error:
            download_selected_eml(BulkDownloadIn(message_ids=[messages[0].id, messages[1].id]), req, user, db)
    assert error.value.status_code == 404
    paths[messages[0].raw_path].write_bytes(b'X' * 12)
    with paths[messages[0].raw_path].open('r+b') as f:
        f.truncate(101 * 1024 * 1024)
    with patch('app.routes.messages.resolve_eml', side_effect=lambda raw_path: paths[raw_path]):
        with pytest.raises(HTTPException) as error:
            download_selected_eml(BulkDownloadIn(message_ids=[messages[0].id]), req, user, db)
    assert error.value.status_code == 413
    assert db.query(AuditEvent).count() == 0


def test_bulk_export_rejects_duplicates_and_more_than_fifty_ids():
    with pytest.raises(ValidationError):
        BulkDownloadIn(message_ids=['same', 'same'])
    with pytest.raises(ValidationError):
        BulkDownloadIn(message_ids=[str(n) for n in range(51)])
