from datetime import datetime, timezone
from types import SimpleNamespace
import hashlib

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import MailScanResult
from app.services import antivirus, release_info

def test_quarantine_text_preview(monkeypatch):
    import json
    from unittest.mock import Mock
    from app.routes import messages

    msg = SimpleNamespace(id='message', mailbox_id='box', body_text='<script>' + 'x' * 100_000)
    db = Mock()
    db.get.return_value = msg
    permitted, audit = Mock(), Mock()
    monkeypatch.setattr(messages, 'permitted', permitted)
    monkeypatch.setattr(messages, 'audit', audit)
    monkeypatch.setattr(messages, 'verdict', lambda *_: 'pending')
    with pytest.raises(HTTPException) as error:
        messages.quarantined_text_preview(msg.id, None, None, db)
    assert error.value.status_code == 409
    monkeypatch.setattr(messages, 'verdict', lambda *_: 'detected')
    response = messages.quarantined_text_preview(msg.id, None, None, db)
    assert json.loads(response.body) == {'text': msg.body_text[:100_000]}
    assert response.headers['cache-control'] == 'no-store'
    permitted.assert_called_with(db, None, msg)

@pytest.mark.parametrize(('reply','status'), [
    ('stream: OK','clean'), ('stream: Eicar-Signature FOUND','detected'),
    ('INSTREAM size limit exceeded. ERROR','limited'),
    ('stream: Heuristics.Limits.Exceeded.MaxFiles FOUND','limited'),
    ('stream: Heuristics.Encrypted.Zip FOUND','encrypted'),
    ('stream: Heuristics.Broken.Executable FOUND','unsupported'),
    ('unexpected','error'),
])
def test_clamd_replies(monkeypatch,reply,status):
    monkeypatch.setattr(antivirus,'_exchange',lambda *args:reply)
    assert antivirus.scan(b'From: fixture@example.org\r\n\r\nbody') == status


def test_encrypted_mime_and_bounded_stream(monkeypatch):
    monkeypatch.setattr(antivirus,'_exchange',lambda *args:'stream: OK')
    monkeypatch.setattr(antivirus,'MAX_BYTES',100)
    assert antivirus.scan(b'a'*101)=='limited'
    assert antivirus.scan(b'Content-Type: multipart/encrypted;\r\n\r\nx')=='encrypted'


def test_quarantine_verdict_expires_when_signatures_change(monkeypatch):
    engine=create_engine('sqlite+pysqlite:///:memory:')
    Base.metadata.create_all(engine)
    monkeypatch.setattr(antivirus,'enabled',lambda:True)
    msg=SimpleNamespace(eml_sha256=hashlib.sha256(b'bytes').hexdigest())
    with Session(engine) as db:
        now=datetime.now(timezone.utc)
        assert antivirus.verdict(db,msg)=='error'
        antivirus._store(db,antivirus.HEALTH,'ready','1/4',now)
        db.commit()
        assert antivirus.verdict(db,msg)=='pending'
        antivirus._store(db,msg.eml_sha256,'clean','1/4',now)
        db.commit()
        antivirus.require_access(db,msg,b'bytes')
        with pytest.raises(HTTPException):antivirus.require_access(db,msg,b'different')
        antivirus._store(db,antivirus.HEALTH,'ready','1/5',now)
        db.commit()
        assert antivirus.verdict(db,msg)=='pending'


def test_exact_smtp_serialization():
    from app.services.outgoing import build_message
    msg=build_message('sender@example.org',['a@example.org'],[],'Test','Lines\nsecond')
    raw=antivirus.smtp_bytes(msg)
    assert b'\r\n\r\nLines\r\nsecond\r\n' in raw
    assert b'\n' not in raw.replace(b'\r\n',b'')


def test_update_keeps_official_release_when_manifest_unavailable(monkeypatch):
    monkeypatch.setattr(release_info,'check',lambda *a,**k:{
        'state':'available','latest_version':'1.2.0','digests':{}})
    def unavailable(*a):raise ValueError('invalid manifest')
    monkeypatch.setattr(release_info,'get_manifest',unavailable)
    value=release_info.checked_release('fdm91','1.1.0','amd64','stable')
    assert value['release_url'].endswith('/fdm91/xtrapec-server/releases/tag/v1.2.0')
    assert value['upgrade']=={'state':'unverified','steps':[]}
