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
