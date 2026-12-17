"""Synthetic acceptance for encrypted PEC, statistics and policy precedence."""
from datetime import datetime, timezone
from pathlib import Path
import pytest
from sqlalchemy import text, select
from cryptography.exceptions import InvalidTag
from app.models import Message, StrongAuthSettings, MailboxEmailPreference
from app.services.pec_crypto import seal_value, open_value
from app.services.storage import resolve_eml
from app.services.strong_auth import effective_policy
from app.routes.messages import list_messages, statistics
from app.routes.notifications import save_email_preferences, update_preferences
from app.schemas import EmailPrefsIn, NotificationPrefsIn
from app.services.assignments import validate_forward
from app.routes.integrations import require_scope
from fastapi import HTTPException
from test_collaboration_040 import lab, RAW


def test_encrypted_db_and_archive(lab):
    db,admin,alice,bob,box,group,msg,req,tmp=lab
    row=db.execute(text('SELECT subject,body_text,sender,recipients,search_tokens FROM messages WHERE id=:id'),{'id':msg.id}).one()
    assert row[0].startswith('xp1:') and row[1].startswith('xp1:')
    assert 'Historical mail' not in str(row) and 'sender@example.org' not in str(row)
    assert msg.subject=='Historical mail'
    assert resolve_eml(msg.raw_path).read_bytes()==RAW
    raw=(tmp/'mail'/msg.raw_path).read_bytes()
    assert raw.startswith(b'XP1\0') and b'Historical mail' not in raw
    assert list_messages(q='Historical',search_mode='fulltext',user=admin,db=db)['total']==1
    assert list_messages(contact_email='sender@example.org',user=admin,db=db)['total']==1
    v=seal_value('secret','messages.subject');assert v!=seal_value('secret','messages.subject')
    assert open_value(v,'messages.subject')=='secret'
    with pytest.raises(InvalidTag):open_value(v,'messages.body_text')
    with pytest.raises(ValueError):open_value('plaintext','messages.subject')
    with pytest.raises(HTTPException) as exc:require_scope(None,box.id,'read',db)
    assert exc.value.status_code==403


def test_stats_and_forward_sent(lab):
    db,admin,alice,bob,box,group,msg,req,tmp=lab
    today=datetime.now(timezone.utc).date().isoformat();msg.received_at=datetime.now(timezone.utc);db.commit()
    result=statistics(admin,db,today,today)
    assert len(result['days'])==1 and result['days'][0]['received']==1
    assert result['mailboxes'][0]['id']==box.id
    msg.direction='outbound';db.commit()
    assert validate_forward(db,admin,box,msg.id).id==msg.id
    with pytest.raises(HTTPException):validate_forward(db,alice,box,msg.id)
    with pytest.raises(HTTPException):statistics(admin,db,'2024-01-01','2026-11-26')


def test_preference_matrix_and_policy(lab):
    db,admin,alice,bob,box,group,msg,req,tmp=lab
    db.add(MailboxEmailPreference(user_id=admin.id,mailbox_id=box.id));db.commit()
    save_email_preferences(EmailPrefsIn(new_mail=False,assigned=False,sync_errors=False,quota_alerts=False),req[2],admin,db)
    p=db.get(MailboxEmailPreference,(admin.id,box.id));assert not any(getattr(p,k) for k in ('new_mail','assigned','sync_errors','quota_alerts'))
    update_preferences(NotificationPrefsIn(notify_new_mail=False,notify_errors=False),req[2],admin,db)
    db.refresh(p);assert not any(getattr(p,'notify_'+k) for k in ('new_mail','assigned','sync_errors','quota_alerts'))
    db.add(StrongAuthSettings(id=1,global_policy='passkey'));group.strong_auth_policy='totp';alice.strong_auth_policy=None;db.commit()
    assert effective_policy(db,alice)=='totp'
    alice.strong_auth_policy='optional';assert effective_policy(db,alice)=='optional'
    admin.strong_auth_policy='optional';assert effective_policy(db,admin)=='any'


def test_archive_guard_current_schema(tmp_path,monkeypatch):
    from unittest.mock import MagicMock
    from app.config import get_settings
    from app.services import storage
    from app.services.backup_format import SCHEMA, ENCRYPTED_SCHEMAS
    assert storage.ARCHIVE_SCHEMA == SCHEMA == '039_message_features'
    assert set(storage.OFFLINE_ARCHIVE_SCHEMAS) == ENCRYPTED_SCHEMAS
    cfg=get_settings()
    root=tmp_path/'mail'
    monkeypatch.setattr(cfg,'storage_root',str(root))
    monkeypatch.setattr(cfg,'app_encryption_key','YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE=')
    db=MagicMock()
    db.bind.dialect.name='postgresql'
    marker=root/storage.MARKER
    for revision in ('032_pec_encryption','036_rule_run_reports','037_mobile_push','038_provider_retention','038_unknown',None):
        db.scalar.return_value=revision
        with pytest.raises(RuntimeError,match='PEC encryption migration required'):
            storage.require_archive_ready(db)
        assert not marker.exists()
    db.scalar.side_effect=['039_message_features',None,None]
    storage.require_archive_ready(db)
    original=marker.read_bytes()
    assert original == storage.blind('archive-marker','version-1').encode()
    db.scalar.side_effect=['039_message_features']
    storage.require_archive_ready(db)
    assert marker.read_bytes()==original
    marker.write_bytes(b'tampered')
    db.scalar.side_effect=['039_message_features']
    with pytest.raises(RuntimeError,match='Run offline PEC archive encryption'):
        storage.require_archive_ready(db)
    assert marker.read_bytes()==b'tampered'
    marker.unlink()
    unexpected=root/'unexpected.eml'
    unexpected.write_bytes(b'plaintext sentinel')
    db.scalar.side_effect=['039_message_features',None,None]
    with pytest.raises(RuntimeError,match='Run offline PEC archive encryption'):
        storage.require_archive_ready(db)
    assert not marker.exists() and unexpected.read_bytes()==b'plaintext sentinel'
    unexpected.unlink()
    db.scalar.side_effect=['039_message_features','existing-message']
    with pytest.raises(RuntimeError,match='Run offline PEC archive encryption'):
        storage.require_archive_ready(db)
    assert not marker.exists()
    db.scalar.side_effect=['039_message_features',None,'existing-draft']
    with pytest.raises(RuntimeError,match='Run offline PEC archive encryption'):
        storage.require_archive_ready(db)
    assert not marker.exists()


def test_offline_encryption_current_schema(tmp_path,monkeypatch):
    import hashlib
    from unittest.mock import MagicMock
    from app.config import get_settings
    from app.cli.encrypt_pec_archive import migrate
    from app.services import storage
    monkeypatch.setattr(get_settings(),'app_encryption_key','YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE=')
    root=tmp_path/'mail'
    root.mkdir()
    relative='synthetic.eml'
    message=root/relative
    raw=b'Subject: synthetic\r\n\r\narchive sentinel'
    message.write_bytes(raw)
    marker=root/storage.MARKER
    db=MagicMock()
    refs=[(relative,len(raw),hashlib.sha256(raw).hexdigest())]
    for revision in storage.OFFLINE_ARCHIVE_SCHEMAS:
        db.scalar.return_value=revision
        db.execute.side_effect=[refs,[]]
        assert migrate(db,root)=={'verified':1,'plaintext':1,'encrypted':0}
        assert message.read_bytes()==raw and not marker.exists()
    db.scalar.return_value='038_unknown'
    with pytest.raises(RuntimeError,match='Migrate DB first'):
        migrate(db,root,True)
    assert message.read_bytes()==raw and not marker.exists()
    db.scalar.return_value='039_message_features'
    db.execute.side_effect=[refs,[]]
    assert migrate(db,root,True)=={'verified':1,'plaintext':1,'encrypted':0}
    assert message.read_bytes()!=raw and storage.decode_file(message.read_bytes(),relative)==raw
    assert marker.read_bytes()==storage.blind('archive-marker','version-1').encode()
    ciphertext=message.read_bytes()
    db.execute.side_effect=[refs,[]]
    assert migrate(db,root,True)=={'verified':1,'plaintext':0,'encrypted':1}
    assert message.read_bytes()==ciphertext
    orphan=root/'orphan.eml'
    orphan.write_bytes(b'unexpected')
    db.execute.side_effect=[refs,[]]
    with pytest.raises(ValueError,match='Archive inventory mismatch'):
        migrate(db,root,True)
    assert orphan.read_bytes()==b'unexpected' and message.read_bytes()==ciphertext
