"""Synthetic contract, ACL, session revocation and no-secret regressions."""
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, MagicMock
import pytest
from sqlalchemy import create_engine, select, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from app.database import Base, get_db
from app.main import app
from app.models import (User, Session, Mailbox, MailboxGrant, Message, MobilePushDevice,
                        MobilePushJob, Notification, AuditEvent)
from app.security import token_hash, decrypt_secret
from app.services.notifications import create_notifications
from app.services import mobile_push as push, mobile_push_relay as relay
from app.services.backup_format import EXCLUDED, READABLE_SCHEMAS, ENCRYPTED_SCHEMAS, SCHEMA

GRANT = 'G'*43
BINDING = 'b'*43
COOKIE = 'synthetic-session-only'
CSRF = 'synthetic-csrf-only'


@pytest.fixture
def env(monkeypatch):
    # Exercise the dormant protocol only with synthetic test transport.
    monkeypatch.setattr(relay,'ORIGIN','https://gateway.example.invalid')
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    @event.listens_for(engine,'connect')
    def fk(conn,_):conn.execute('PRAGMA foreign_keys=ON')
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    u=User(username='mobile',email='mobile@example.invalid',role='operator',password_hash='x')
    outsider=User(username='outsider',email='other@example.invalid',role='operator',password_hash='x')
    box=Mailbox(name='Synthetic',email_address='mail@example.invalid',mode='controlled',
                imap_host='imap.invalid',imap_username='x',imap_password_encrypted='x',
                smtp_host='smtp.invalid',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
    db.add_all([u,outsider,box]);db.flush()
    grant=MailboxGrant(user_id=u.id,mailbox_id=box.id,can_read=True)
    s=Session(user_id=u.id,token_hash=token_hash(COOKIE),csrf_hash=token_hash(CSRF),
              expires_at=datetime.now(timezone.utc)+timedelta(hours=2))
    msg=Message(mailbox_id=box.id,direction='inbound',sender='sender@example.invalid',
                subject='private synthetic title',assigned_to_user_id=u.id)
    db.add_all([grant,s,msg]);db.commit()
    app.dependency_overrides[get_db]=lambda:db
    expiry=datetime.now(timezone.utc)+timedelta(hours=1)
    verify=Mock(return_value=expiry)
    delivery=Mock(return_value=relay.Outcome.ACCEPTED)
    monkeypatch.setattr(relay,'verify_grant',verify)
    monkeypatch.setattr(relay,'deliver',delivery)
    client=TestClient(app)
    try:yield db,u,outsider,box,msg,s,grant,client,verify,delivery
    finally:
        client.close();app.dependency_overrides.pop(get_db,None);db.close();engine.dispose()


def register(client,grant=GRANT,binding=BINDING):
    return client.put('/api/v1/mobile/devices/current',headers={'X-CSRF-Token':CSRF},
        cookies={'mp_session':COOKIE},json={'contract':2,'grant':grant,'binding':binding})


def test_legacy_and_unauthenticated_never_send_or_verify(env,monkeypatch):
    monkeypatch.setattr(relay,'ORIGIN',None)
    monkeypatch.setattr(relay,'_status_until',float('inf'))
    monkeypatch.setattr(relay,'_status_value',True)
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert c.get('/api/v1/mobile/capabilities').json()=={'contract':1,'passkey':False,'push':False,'push_contract':2}
    assert c.put('/api/v1/mobile/devices/current',json={'contract':2,'grant':GRANT,'binding':BINDING}).status_code==401
    assert c.put('/api/v1/mobile/devices/current',cookies={'mp_session':COOKIE},json={'contract':2,'grant':GRANT,'binding':BINDING}).status_code==403
    response=c.put('/api/v1/mobile/devices/current',cookies={'mp_session':COOKIE},headers={'X-CSRF-Token':CSRF},json={'token':GRANT})
    assert response.status_code==422 and GRANT not in response.text
    assert c.get('/api/v1/mobile/push-status').status_code==401
    assert c.get('/api/v1/mobile/push-status',cookies={'mp_session':COOKIE}).json()=={'contract':2,'push':False}
    response=register(c)
    assert response.status_code==503 and GRANT not in response.text
    assert db.scalar(select(MobilePushDevice)) is None
    verify.assert_not_called();delivery.assert_not_called()


def test_registration_idempotent_encrypted_and_does_not_log_grant(env):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    response=register(c)
    assert response.status_code==200,response.text
    assert response.json()['binding']==BINDING
    assert GRANT not in response.text
    device=db.scalar(select(MobilePushDevice))
    assert device.user_id==u.id and device.session_id==s.id
    assert device.grant_hash==token_hash(GRANT) and GRANT not in device.grant_encrypted
    assert decrypt_secret(device.grant_encrypted)==GRANT
    did=device.id
    assert register(c).status_code==200
    assert [d.id for d in db.scalars(select(MobilePushDevice))]==[did]
    assert all(GRANT not in str(a.details) and BINDING not in str(a.details) for a in db.scalars(select(AuditEvent)))
    delivery.assert_not_called()


def test_eligible_notification_single_generic_delivery_and_dedup(env,monkeypatch):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    jobs=list(db.scalars(select(MobilePushJob)))
    assert len(jobs)==1
    assert db.get(Notification,jobs[0].notification_id).user_id==u.id
    preview='/api/v1/mobile/notification-previews'
    cookies={'mp_session':COOKIE}
    assert c.get(preview).status_code==401
    assert c.get(preview,cookies=cookies).json()=={'items':[]}
    assert push.process_mobile_push(db)==1
    delivery.assert_called_once_with(GRANT,BINDING)
    assert db.scalar(select(MobilePushJob)).status=='accepted'
    assert push.process_mobile_push(db)==0
    assert delivery.call_count==1
    result=c.get(preview,cookies=cookies)
    assert result.status_code==200 and result.headers['cache-control']=='private, no-store'
    assert result.json()=={'items':[{'id':jobs[0].notification_id,
        'title':'Xtrapec - Nuova PEC da sender@example.invalid',
        'body':'Ciao, hai ricevuto una nuova PEC da sender@example.invalid avente per oggetto "private synthetic title"'}]}
    acl.can_read=False;db.commit()
    assert c.get(preview,cookies=cookies).json()=={'items':[]}
    acl.can_read=True;db.commit()
    monkeypatch.setattr(relay,'ORIGIN',None)
    result=c.get(preview,cookies=cookies)
    assert result.status_code==200 and result.headers['cache-control']=='private, no-store'
    assert result.json()=={'items':[]}


@pytest.mark.parametrize('change',['acl','assignment','read','preference','expiry','preview','password','mfa'])
def test_worker_rechecks_current_authority(env,change):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    job=db.scalar(select(MobilePushJob));assert job
    if change=='acl':acl.can_read=False
    elif change=='assignment':msg.assigned_to_user_id=other.id
    elif change=='read':db.get(Notification,job.notification_id).read_at=datetime.now(timezone.utc)
    elif change=='preference':u.notify_new_mail=False
    elif change=='expiry':s.expires_at=datetime.now(timezone.utc)-timedelta(seconds=1)
    elif change=='preview':s.preview_context='preview'
    elif change=='password':u.password_change_required=True
    elif change=='mfa':u.strong_auth_policy='both'
    db.commit()
    assert push.process_mobile_push(db)==0
    delivery.assert_not_called()
    assert db.scalar(select(MobilePushJob)).status=='suppressed'


def test_unregister_cascades_and_revocation_does_not_resend(env,monkeypatch):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    # Simulate the upgrade from an earlier private candidate with a registered
    # device and a pending job. In-app notifications must continue to be created.
    monkeypatch.setattr(relay,'ORIGIN',None)
    device=db.scalar(select(MobilePushDevice))
    assert device is not None and db.scalar(select(MobilePushJob)).status=='pending'
    create_notifications(db,box,'sync_error');db.commit()
    notification=db.scalar(select(Notification).where(Notification.kind=='sync_error',Notification.user_id==u.id))
    assert notification is not None and notification.in_app_visible
    assert push.eligible_devices(db,u,box,'new_mail',msg)==[]
    push.enqueue_mobile_push(db,notification,[device]);db.commit()
    assert len(list(db.scalars(select(MobilePushJob))))==1
    decrypt=Mock(side_effect=AssertionError('disabled push must not decrypt grants'))
    monkeypatch.setattr(push,'decrypt_secret',decrypt)
    assert push.process_mobile_push(db)==0
    assert db.scalar(select(MobilePushJob)).status=='suppressed'
    decrypt.assert_not_called();delivery.assert_not_called()
    assert db.get(Notification,notification.id) is not None
    response=c.delete('/api/v1/mobile/devices/current',cookies={'mp_session':COOKIE},headers={'X-CSRF-Token':CSRF})
    assert response.status_code==200
    assert db.scalar(select(MobilePushDevice)) is None and db.scalar(select(MobilePushJob)) is None
    assert push.process_mobile_push(db)==0
    delivery.assert_not_called()


def test_unknown_is_terminal_and_explicit_revoke_cascades(env):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    delivery.return_value=relay.Outcome.UNKNOWN
    create_notifications(db,box,'sync_error');db.commit()
    assert push.process_mobile_push(db)==0
    assert db.scalar(select(MobilePushJob)).status=='unknown'
    assert push.process_mobile_push(db)==0 and delivery.call_count==1
    delivery.return_value=relay.Outcome.REVOKED
    create_notifications(db,box,'quota');db.commit()
    assert push.process_mobile_push(db)==0
    assert db.scalar(select(MobilePushDevice)) is None
    assert db.scalar(select(MobilePushJob)) is None


def test_logout_fk_and_expired_queue(env):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    db.scalar(select(MobilePushJob)).created_at=datetime.now(timezone.utc)-timedelta(minutes=6)
    db.commit();assert push.process_mobile_push(db)==0
    assert db.scalar(select(MobilePushJob)).status=='expired'
    db.delete(s);db.commit()
    assert db.scalar(select(MobilePushDevice)) is None
    assert db.scalar(select(MobilePushJob)) is None
    delivery.assert_not_called()


def test_gateway_request_fixed_origin_no_mail_content(monkeypatch):
    assert relay.ORIGIN is None and not relay.enabled()
    blocked=Mock(side_effect=AssertionError('disabled relay must not open a session'))
    monkeypatch.setattr(relay.requests,'Session',blocked)
    assert relay.ready() is False
    with pytest.raises(relay.RelayUnavailable):relay._request('status')
    with pytest.raises(relay.RelayUnavailable):relay.verify_grant(GRANT,BINDING)
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.UNKNOWN
    blocked.assert_not_called()
    monkeypatch.setattr(relay,'ORIGIN','https://gateway.example.invalid')
    mock=MagicMock()
    session=mock.__enter__.return_value
    response=session.request.return_value.__enter__.return_value
    response.status_code=202
    response.raw.read.return_value=b'{"contract":2,"accepted":true}'
    monkeypatch.setattr(relay.requests,'Session',lambda:mock)
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.ACCEPTED
    args,kw=session.request.call_args
    assert args==('POST','https://gateway.example.invalid/v1/deliver')
    assert kw['json']=={'contract':2,'binding':BINDING}
    assert kw['headers']['Authorization']=='Bearer '+GRANT
    assert kw['verify'] is True and kw['allow_redirects'] is False
    assert kw['timeout']==(2,4) and session.trust_env is False
    response.status_code=410
    response.raw.read.return_value=b'{"contract":2,"code":"grant_revoked"}'
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.REVOKED
    response.raw.read.return_value=b'{"error":"other"}'
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.UNKNOWN
    before=session.request.call_count
    assert relay.deliver('bad',BINDING)==relay.Outcome.UNKNOWN
    assert session.request.call_count==before


def test_grant_expiry_and_legacy_backup_schema(monkeypatch):
    monkeypatch.setattr(relay,'ORIGIN','https://gateway.example.invalid')
    assert SCHEMA=='039_message_features'
    assert {'036_rule_run_reports','037_mobile_push'}<=READABLE_SCHEMAS
    assert {'036_rule_run_reports','037_mobile_push'}<=ENCRYPTED_SCHEMAS
    assert {'mobile_push_devices','mobile_push_jobs'}<=EXCLUDED
    expiry=int((datetime.now(timezone.utc)+timedelta(hours=1)).timestamp())
    monkeypatch.setattr(relay,'_request',lambda *a:(200,{'contract':2,'valid':True,'expires_at':expiry}))
    assert relay.verify_grant(GRANT,BINDING).timestamp()==expiry
    monkeypatch.setattr(relay,'_request',lambda *a:(200,{'contract':2,'valid':True,'expires_at':expiry+10*86400}))
    with pytest.raises(relay.InvalidGrant):relay.verify_grant(GRANT,BINDING)


def test_registration_rejects_duplicate_fields_and_deep_json(env):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    headers={'X-CSRF-Token':CSRF,'Content-Type':'application/json'}
    duplicate='{"contract":2,"grant":"'+GRANT+'","grant":"'+GRANT+'","binding":"'+BINDING+'"}'
    for raw in (duplicate,'['*1010+']'*1010):
        response=c.put('/api/v1/mobile/devices/current',headers=headers,
                       cookies={'mp_session':COOKIE},content=raw)
        assert response.status_code==422 and GRANT not in response.text
    verify.assert_not_called()
    delivery.assert_not_called()
    assert db.scalar(select(MobilePushDevice)) is None


def test_relay_stream_failure_is_unknown_not_worker_exception(monkeypatch):
    monkeypatch.setattr(relay,'ORIGIN','https://gateway.example.invalid')
    from urllib3.exceptions import ProtocolError
    mock=MagicMock()
    session=mock.__enter__.return_value
    response=session.request.return_value.__enter__.return_value
    response.status_code=202
    monkeypatch.setattr(relay.requests,'Session',lambda:mock)
    response.raw.read.side_effect=ProtocolError('synthetic stream failure')
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.UNKNOWN
    with pytest.raises(relay.RelayUnavailable):relay.verify_grant(GRANT,BINDING)
    response.raw.read.side_effect=None
    response.raw.read.return_value=b'['*1010+b']'*1010
    assert relay.deliver(GRANT,BINDING)==relay.Outcome.UNKNOWN


def test_gateway_origin_and_dns_pinning(monkeypatch):
    for value in ('http://gateway.example.com','https://user@gateway.example.com','https://gateway.example.com/path','https://gateway.example.com?key=x'):
        with pytest.raises(ValueError):relay.validated_origin(value)
    assert relay.validated_origin('https://gateway.example.com:8443/')=='https://gateway.example.com:8443'
    import socket
    def resolved(ip):
        return [(socket.AF_INET,socket.SOCK_STREAM,6,'',(ip,443))]
    for ip in ('127.0.0.1','169.254.169.254','0.0.0.0','224.0.0.1'):
        monkeypatch.setattr(relay.socket,'getaddrinfo',lambda *a,**k:resolved(ip))
        with pytest.raises(relay.RelayUnavailable):relay.resolved_address('gateway.example.com',443)
    monkeypatch.setattr(relay.socket,'getaddrinfo',lambda *a,**k:resolved('192.168.10.8'))
    assert relay.resolved_address('gateway.example.com',443)=='192.168.10.8'


def test_changed_origin_prevents_old_grant_delivery(env,monkeypatch):
    db,u,other,box,msg,s,acl,c,verify,delivery=env
    assert register(c).status_code==200
    create_notifications(db,box,'new_mail',message=msg);db.commit()
    monkeypatch.setattr(relay,'ORIGIN','https://other.example.invalid')
    assert push.process_mobile_push(db)==0
    delivery.assert_not_called()
    assert db.scalar(select(MobilePushDevice)) is None
