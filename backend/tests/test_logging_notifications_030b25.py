"""Synthetic regression tests: no production collector or PEC provider."""
from datetime import datetime, timezone, timedelta
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import select, func
from fastapi import HTTPException
from pydantic import ValidationError
import pytest
from test_completion_030b23 import db, data, request
from app.models import Notification, Message, MailboxGrant, AuditEvent, AuditForward, AuditExpiry, LogPolicy, AccessGroup, GroupMember
from app.routes.notifications import list_notifications, dismiss_one, dismiss_all, read_all, visible
from app.routes.access_groups import add_member
from app.routes.log_policy import Settings, save
from app.services.auditing import audit
from app.services.audit_integrity import seal
from app.services.log_delivery import forward_once, prune_once, frame, health, valid_expiry
from app.services.audit_archive import create, verify
from app.cli import audit_checkpoint


def test_notifications_exact_pagination_and_dismissal(db):
    admin,user,box=data(db)
    stamp=datetime.now(timezone.utc)
    db.add_all([Notification(user_id=user.id,mailbox_id=box.id,kind='quota',title='Test',created_at=stamp+timedelta(seconds=i)) for i in range(650)])
    other=Notification(user_id=admin.id,mailbox_id=box.id,kind='quota',title='Other');db.add(other);db.commit()
    r=list_notifications(user,db,625,25)
    assert r['unread']==r['total']==650 and len(r['items'])==25
    with pytest.raises(HTTPException) as err:dismiss_one(other.id,request(),user,db)
    assert err.value.status_code==404
    assert read_all(request(),user,db)['count']==650
    assert list_notifications(user,db)['unread']==0
    dismiss_one(r['items'][0]['id'],request(),user,db)
    assert list_notifications(user,db)['total']==649
    assert dismiss_all(request(),user,db)['count']==649
    assert list_notifications(user,db)['total']==0
    assert list_notifications(admin,db)['total']==1
    assert db.scalar(select(func.count()).select_from(Notification))==651


def test_notification_visibility_before_page_and_after_revocation(db):
    admin,user,box=data(db);box.mode='controlled'
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==user.id));grant.can_manage=False
    msg=Message(mailbox_id=box.id,direction='inbound',subject='secret',raw_path='synthetic.eml');db.add(msg);db.flush()
    hidden=Notification(user_id=user.id,mailbox_id=box.id,message_id=msg.id,kind='new_mail',title='secret')
    visible_item=Notification(user_id=user.id,mailbox_id=box.id,kind='quota',title='quota');db.add_all([hidden,visible_item]);db.commit()
    assert list_notifications(user,db)['total']==1 and not visible(db,user,hidden)
    msg.assigned_to_user_id=user.id;db.commit()
    assert list_notifications(user,db)['total']==2 and visible(db,user,hidden)
    grant.can_read=False;db.commit()
    assert list_notifications(user,db)['total']==0 and dismiss_all(request(),user,db)['count']==0
    assert hidden.in_app_visible


def test_admin_member_rejected(db):
    admin,user,box=data(db);g=AccessGroup(name='Local',source='local');db.add(g);db.commit()
    with pytest.raises(HTTPException) as err:add_member(g.id,admin.id,request(),admin,db)
    assert err.value.status_code==409
    assert add_member(g.id,user.id,request(),admin,db)['ok']
    assert db.scalar(select(func.count()).select_from(GroupMember))==1


def test_log_policy_validation_and_target_protection(db):
    admin,_,_=data(db)
    for n in (-1,36501,1.5):
        with pytest.raises(ValidationError):Settings(retention_days=n)
    with pytest.raises(ValidationError):Settings(enabled=True,host='https://invalid')
    for n in (0,1,183,184,36500):
        assert Settings(retention_days=n).retention_days == n
    cfg=Settings(enabled=True,host='collector.example.org',retention_days=1)
    save(cfg,request(),admin,db)
    assert db.scalar(select(func.count()).select_from(AuditForward))==1
    with pytest.raises(HTTPException) as err:save(Settings(enabled=True,host='different.example.org'),request(),admin,db)
    assert err.value.status_code==409


def test_syslog_committed_queue_retry_and_frame(db,monkeypatch):
    cfg=LogPolicy(id=1,enabled=True,host='collector.example.org',transport='tls');db.add(cfg);db.commit()
    e=audit(db,'test.failed',details={'secret':'do not export this'});db.commit()
    record=frame(e);n,body=record.split(b' ',1)
    assert int(n)==len(body) and b'do not export' not in body and e.id.encode() in body
    bad=audit(db,'rolled.back');db.rollback()
    assert db.get(AuditForward,bad.id) is None
    @contextmanager
    def unavailable(cfg):raise OSError('secret not in error');yield
    monkeypatch.setattr('app.services.log_delivery.connection',unavailable)
    now=datetime.now(timezone.utc)
    assert forward_once(db,now)==0
    assert health(db,now)['state']=='offline' and cfg.last_error=='OSError'
    sent=[]
    @contextmanager
    def available(cfg):yield SimpleNamespace(sendall=sent.append)
    monkeypatch.setattr('app.services.log_delivery.connection',available)
    assert forward_once(db,now+timedelta(seconds=31))==1 and sent==[record]
    assert db.get(AuditForward,e.id).sent_at and health(db,now+timedelta(seconds=31))['state']=='online'


def old_event(db,when,action='test.old',message_id=None):
    e=audit(db,action,message_id=message_id);e.at=when;e.integrity_digest=seal(e);db.flush();return e


@pytest.mark.parametrize('days', [1, 183, 184])
def test_retention_proof_and_checkpoints(db,tmp_path,monkeypatch,days):
    monkeypatch.setattr('app.services.log_delivery.get_settings',lambda:SimpleNamespace(audit_checkpoint_dir=None))
    now=datetime.now(timezone.utc)
    db.add(LogPolicy(id=1,retention_days=days,enabled=False));db.commit()
    e=old_event(db,now-timedelta(days=days));recent=old_event(db,now-timedelta(days=days,seconds=-1));db.commit()
    path=create(db,tmp_path);v1=tmp_path/'checkpoint.json';audit_checkpoint.create(db,v1,now-timedelta(seconds=1))
    assert prune_once(db,now)==1
    assert db.get(AuditEvent,e.id) is None and db.get(AuditEvent,recent.id)
    proof=db.get(AuditExpiry,e.id);assert valid_expiry(proof) and verify(db,path)['matches'] and audit_checkpoint.verify(db,v1)['matches']
    proof.actual_digest='0'*64;db.commit();assert not verify(db,path)['matches']


def test_retention_preserves_unsent_and_uncertain(db,monkeypatch):
    monkeypatch.setattr('app.services.log_delivery.get_settings',lambda:SimpleNamespace(audit_checkpoint_dir=None))
    admin,user,box=data(db);m=Message(mailbox_id=box.id,direction='outbound',subject='uncertain',raw_path='test.eml',delivery_status='unknown');db.add(m);db.flush()
    now=datetime.now(timezone.utc);db.add(LogPolicy(id=1,enabled=True,retention_days=184,host='collector.example.org'));db.commit()
    sent=old_event(db,now-timedelta(days=200));pending=old_event(db,now-timedelta(days=200));uncertain=old_event(db,now-timedelta(days=200),message_id=m.id);db.flush()
    for event in (sent,uncertain):db.get(AuditForward,event.id).sent_at=now
    db.commit()
    assert prune_once(db,now)==1
    assert not db.get(AuditEvent,sent.id) and db.get(AuditEvent,pending.id) and db.get(AuditEvent,uncertain.id)


@pytest.mark.parametrize('enabled', [False, True])
def test_batch_audit_forwarding_and_rollback(db, enabled):
    from app.services.auditing import audit_many
    from app.services.audit_integrity import status
    admin, _, box = data(db)
    db.add(LogPolicy(id=1, enabled=enabled, host='collector.example.org', transport='tls'))
    db.commit()
    entries = [(None, {'index': i}) for i in range(25)]
    events = audit_many(db, 'test.batch', admin, request=request(), mailbox_id=box.id, entries=entries)
    ids = [e.id for e in events]
    db.commit()
    assert len(set(ids)) == 25
    for i, eid in enumerate(ids):
        event = db.get(AuditEvent, eid)
        assert status(event) == 'valid'
        assert event.details['index'] == i and event.actor_user_id == admin.id
        job = db.get(AuditForward, eid)
        assert bool(job) == enabled
        if job:
            assert job.destination.startswith('tls:collector.example.org:')
    pending = audit_many(db, 'test.rollback', admin, entries=entries)
    pending_ids = [e.id for e in pending]
    db.flush()
    db.rollback()
    assert all(db.get(AuditEvent, eid) is None and db.get(AuditForward, eid) is None for eid in pending_ids)
