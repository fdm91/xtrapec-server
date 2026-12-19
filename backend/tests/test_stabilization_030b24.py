"""Beta24 regression: all data, providers and storage are synthetic."""
from datetime import datetime, timedelta, timezone
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select
import pytest
from test_completion_030b23 import db, data, request
from app.models import AuditEvent, BulkCampaign, BulkRecipient, BulkSettings, Message, PlatformExtras
from app.routes.platform_extras import Settings, ReputationTest, read, save, test_reputation as preview_reputation
from app.routes.mailboxes import update_mailbox
from app.schemas import MailboxUpdate
from app.services.audit_archive import archive_if_due
from app.services.auditing import audit
from app.services.outgoing import send_outbound
from app.services.reputation import evaluate_sender
from app.services.worker_guard import mailbox_lock_id
from app.services.system_mail import send_email
from app.cli.reconcile_campaigns import automatic_reconciliation


def test_static_donation_api(db):
    admin,_,_=data(db)
    row=PlatformExtras(id=1,donation_url='https://legacy.invalid/old');db.add(row);db.commit()
    assert 'donation_url' not in read(admin,db).model_dump()
    with pytest.raises(ValidationError):Settings(donation_url='https://attacker.invalid')
    saved=save(Settings(reputation_enabled=True),request(),admin,db)
    assert 'donation_url' not in saved.model_dump()
    assert row.donation_url=='https://legacy.invalid/old'  # retained only for legacy rollback


def test_active_toggle_keeps_grants_and_cursors(db,monkeypatch):
    monkeypatch.setattr("app.routes.mailboxes._reverify_existing_imap",lambda *args:None)
    admin,user,box=data(db);box.next_uid=321;box.uidvalidity='42';box.initial_snapshot_uidvalidity='42'
    msg=Message(mailbox_id=box.id,direction='inbound',subject='Existing',raw_path='unchanged.eml');db.add(msg);db.commit()
    disabled=update_mailbox(box.id,MailboxUpdate(active=False),request(),admin,db)
    assert disabled['active'] is False and box.next_uid==321 and box.uidvalidity=='42'
    assert db.get(Message,msg.id).raw_path=='unchanged.eml'
    from app.dependencies import mailbox_permissions
    assert not any(mailbox_permissions(db,user,box))
    assert update_mailbox(box.id,MailboxUpdate(active=True),request(),admin,db)['active'] is True
    assert mailbox_permissions(db,user,box)==(True,True,True)
    events=db.scalars(select(AuditEvent).where(AuditEvent.action=='mailbox.updated')).all()
    assert {(e.details['active_before'],e.details['active_after']) for e in events}=={(True,False),(False,True)}


def test_archive_authenticates_previous_not_mtime(db,tmp_path):
    e=audit(db,'event');db.commit()
    root=tmp_path;now=datetime.now(timezone.utc)
    first=archive_if_due(db,root,1,now);assert first.is_file()
    import os
    os.utime(first,(0,0))
    assert archive_if_due(db,root,1,datetime.now(timezone.utc)) is None
    assert archive_if_due(db,root,1,datetime.now(timezone.utc)+timedelta(hours=2)).is_file()
    db.delete(e);db.commit()
    with pytest.raises(ValueError,match='checkpoint mismatch'):archive_if_due(db,root,1,datetime.now(timezone.utc)+timedelta(hours=3))
    assert len(list(root.glob('audit-*.jsonl')))==2


def test_single_durable_binding_no_second_send(db,tmp_path,monkeypatch):
    admin,_,box=data(db);cfg=BulkSettings(id=1,enabled=True);db.add(cfg)
    campaign=BulkCampaign(mailbox_id=box.id,created_by_id=admin.id,name='Test',subject_template='s',body_template='b',recipient_count=1,status='running');db.add(campaign);db.flush()
    row=BulkRecipient(campaign_id=campaign.id,ordinal=1,email='r@example.org',subject='s',body='b',status='sending',attempted_at=datetime.now(timezone.utc));db.add(row);db.commit()
    monkeypatch.setattr('app.services.storage.get_settings',lambda:SimpleNamespace(storage_root=str(tmp_path)))
    calls=[]
    @contextmanager
    def smtp(_box):
        def send(*a,**kw):calls.append(1);return {}
        yield SimpleNamespace(send_message=send)
    monkeypatch.setattr('app.services.connections.smtp_connect',smtp)
    args=dict(to=[row.email],cc=[],bcc=[],subject=row.subject,body=row.body,campaign_recipient=row)
    assert send_outbound(db,box,admin,None,**args)['delivery_status']=='submitted'
    first=row.message_id
    with pytest.raises(HTTPException) as ex:send_outbound(db,box,admin,None,**args)
    assert ex.value.status_code==409
    db.rollback()
    assert calls==[1] and row.message_id==first
    assert len(db.scalars(select(Message)).all())==1
    # A crash after SMTP commit but before the recipient status commit is recovered, never replayed.
    row.status='unknown';campaign.status='completed_with_errors';db.get(Message,first).delivery_status='unknown';db.commit()
    with patch('app.services.outgoing.send_outbound',side_effect=AssertionError('no replay')):
        assert automatic_reconciliation(db)[1]==1
    assert row.status=='submitted' and db.get(Message,first).delivery_status=='submitted'


def test_reputation_preview_and_allow_precedence(db):
    admin,_,_=data(db)
    draft=ReputationTest(reputation_enabled=True,reputation_allow=['safe@example.org'],reputation_block=['example.org'],sender='safe@example.org')
    assert preview_reputation(draft,admin)=={'decision':'allow','match':'safe@example.org'}
    assert evaluate_sender('Other <other@example.org>',draft.reputation_allow,draft.reputation_block)=={'decision':'block','match':'example.org'}
    assert preview_reputation(ReputationTest(sender='other@example.org'),admin)['decision']=='disabled'
    assert db.get(PlatformExtras,1) is None
    assert evaluate_sender('not an address',[],['example.org'])['decision']=='invalid'


def test_oauth_tls_failure_does_not_authenticate_or_send():
    cfg=SimpleNamespace(provider='exo_oauth',from_address='sender@example.org')
    with patch('app.services.graph_mail.access_token',return_value='synthetic-token'),patch('app.services.system_mail.smtplib.SMTP') as ctor:
        conn=ctor.return_value;conn.starttls.side_effect=OSError('TLS rejected')
        with pytest.raises(OSError):send_email(cfg,'dest@example.org','Subject','Body')
        conn.close.assert_called_once();conn.auth.assert_not_called();conn.login.assert_not_called();conn.send_message.assert_not_called()


def test_mailbox_lock_namespace_stable():
    a=str(uuid4());b=str(uuid4())
    assert mailbox_lock_id(a)==mailbox_lock_id(a) and mailbox_lock_id(a)!=mailbox_lock_id(b)
    assert -(2**63)<=mailbox_lock_id(a)<2**63
