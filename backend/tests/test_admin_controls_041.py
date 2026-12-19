"""Synthetic fixtures only. No DNS, mailbox, push or live SMTP traffic."""
from types import SimpleNamespace
from datetime import datetime, timezone
from email.message import EmailMessage
from unittest.mock import patch
import pytest
from sqlalchemy import select
from pydantic import ValidationError

from test_completion_030b23 import db, data, request
from app.models import PROVIDER_TABLES, Notification, EmailOutbox, PlatformExtras, Message
from app.services import host_storage as storage, mobile_push_relay as relay
from app.services.system_mail import suppress_pending
from app.services.reputation import SpamPolicy, score_mail, apply_reputation, peer_ip, listed
from app.services.rules import expression_matches
from app.routes.platform_extras import Gateway, save_android, android, android_status, Settings, save, read


def test_storage_exact_threshold_and_staleness(monkeypatch):
    cfg = SimpleNamespace(host_storage_monitor_enabled=False, database_mode='integrated')
    assert storage.retention_block(cfg) == 'HostMonitorUnavailable'
    disk = dict(roles=['host'], used_bytes=95000, available_bytes=5000)
    sample = dict(state='ready', filesystems=[disk], unavailable_roles=[])
    monkeypatch.setattr(storage, 'snapshot', lambda cfg: sample)
    assert storage.retention_block(cfg) is None
    disk['used_bytes'] += 1
    assert storage.retention_block(cfg) == 'HostStorageFull'
    sample['state'] = 'stale'
    assert storage.retention_block(cfg) == 'HostMonitorUnavailable'


def test_mandatory_retention_incidents(db, monkeypatch):
    admin, _, box = data(db)
    cfg = SimpleNamespace(provider_retention_enabled=True)
    monkeypatch.setattr(storage, 'retention_block', lambda cfg: 'HostStorageFull')
    storage.monitor_retention(db, cfg)
    assert not db.scalar(select(Notification))
    db.execute(PROVIDER_TABLES.policy.insert().values(mailbox_id=box.id, actor_id=admin.id, enabled=True,
               provider_fingerprint='a'*64, updated_at=datetime.now(timezone.utc)))
    for _ in range(2):
        storage.monitor_retention(db, cfg)
    suppress_pending(db)
    assert db.scalars(select(EmailOutbox)).one().status == 'pending'
    assert db.scalars(select(Notification)).one().user_id == admin.id
    monkeypatch.setattr(storage, 'retention_block', lambda cfg: None)
    storage.monitor_retention(db, cfg)
    monkeypatch.setattr(storage, 'retention_block', lambda cfg: 'HostMonitorUnavailable')
    storage.monitor_retention(db, cfg)
    assert len(db.scalars(select(EmailOutbox)).all()) == 2
    from app.models import SystemMailSettings
    from app.services.system_mail import process_outbox
    db.add(SystemMailSettings(id=1, enabled=True, send_sync_errors=False))
    db.commit()
    with patch('app.services.system_mail.send_email') as send:
        assert process_outbox(db) == 2
        assert send.call_count == 2
        assert process_outbox(db) == 0


def test_scoring(db):
    admin, _, box = data(db)
    policy = SpamPolicy(scoring=True, threshold=6, urgency=4, mismatch=2, zones=['bl.example.org'])
    save(Settings(reputation_enabled=True, spam_policy=policy), request(), admin, db)
    assert read(admin,db).spam_policy == policy
    msg = Message(mailbox_id=box.id, sender='Alice <a@example.org>', subject='Urgente',
                  workflow_state='unmanaged', raw_path='example', direction='inbound')
    db.add(msg)
    db.flush()
    raw = b'From: a@example.org\nReply-To: b@example.net\n\nhello'
    assert apply_reputation(db, msg, raw)
    assert msg.workflow_state == 'spam'
    msg.workflow_state = 'unmanaged'
    assert not apply_reputation(db, msg, b'X-Trasporto: posta-certificata\n' + raw)
    db.get(PlatformExtras,1).reputation_allow = ['example.org']
    assert not apply_reputation(db, msg, raw)


def test_dnsbl_and_rspamd():
    with pytest.raises(ValidationError):
        SpamPolicy(zones=['http://invalid'])
    assert peer_ip('from host [127.0.0.1] by mx') is None
    with patch('dns.resolver.resolve',return_value=[SimpleNamespace(address='127.255.255.254')]):
        assert not listed('1.2.3.4', 'bl.example.org')
    envelope = EmailMessage()
    envelope['Received'] = 'from host [8.8.4.4] by mx'
    policy = SpamPolicy(scoring=True, zones=['bl.example.org'], rspamd=True)
    with patch('app.services.reputation.listed', return_value=True) as lookup, patch('app.services.reputation.rspamd_score',return_value=2.5):
        result = score_mail(policy, 'a@example.org','','',envelope=envelope,raw=b'')
        lookup.assert_called_once_with('4.4.8.8','bl.example.org')
        assert result['decision']=='spam' and result['score']==6.5


def test_gateway_persistence_and_identity(db, monkeypatch):
    admin, _, _ = data(db)
    with pytest.raises(ValidationError):
        Gateway(enabled=True, gateway_url='http://bad.example.org')
    gateway = Gateway(enabled=True, gateway_url='https://gateway.example.org', project_id='test-project',
                      app_id='1:123456:android:abcdabcd', client_api_key='a'*32)
    save_android(gateway,request(),admin,db)
    assert android(admin,db) == gateway
    monkeypatch.setattr(relay, '_status_until', 0)
    monkeypatch.setattr(relay, '_request', lambda op:(200,dict(contract=relay.CONTRACT,ready=True,
                        project_id="test-project",app_id=gateway.app_id)))
    assert android_status(admin,db)['ready']
    gateway.project_id='other-project'
    save_android(gateway,request(),admin,db)
    assert not android_status(admin,db)['ready']
    assert relay._override.get() is None


def test_distinct_sender():
    msg=SimpleNamespace(sender='Alice <A@EXAMPLE.ORG>', subject='',body_text='')
    node=dict(type='condition',field='sender',operator='equals',value='a@example.org')
    assert not expression_matches(node,msg)
    node['field']='sender_address'
    assert expression_matches(node,msg)
    msg.transport_state='recognized_unverified'
    msg.eml_sha256='abc'
    msg._rule_from=('abc','Bob <bob@example.org>')
    assert not expression_matches(node,msg)
    node['value']='bob@example.org'
    assert expression_matches(node,msg)
