"""Beta19 synthetic regressions; no provider calls or real data."""
import base64
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session as DbSession
from app.database import Base
from app.models import (User, Mailbox, BulkSettings, BulkRecipient, BulkCampaign, Contact, SharedContact, IntegrationSettings, Session, Message, BrowserPushSubscription)
from app.routes.bulk_campaigns import CampaignAttachmentIn, ConfirmIn, PrepareIn, create_campaign, start_campaign, pause_campaign
from app.services.bulk_campaigns import prepare_attachments, files_for_recipient, worker_once
from app.routes.contacts import list_contacts, resolve_contact_names, ContactResolveIn
from app.services.browser_push import validate_endpoint, validate_subscription, authorized, generate_keys
from app.services.graph_mail import send_graph
from app.security import decrypt_secret, encrypt_secret

@pytest.fixture
def env():
    e=create_engine('sqlite://');Base.metadata.create_all(e)
    with DbSession(e,expire_on_commit=False) as db:
        admin=User(username='admin',email='admin@example.org',password_hash='x',role='admin')
        other=User(username='other',email='other@example.org',password_hash='x',role='operator')
        box=Mailbox(name='Test',email_address='box@example.org',imap_host='imap.example.org',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
        db.add_all([admin,other,box,BulkSettings(id=1,enabled=True,min_interval_seconds=10)]);db.commit();yield db,admin,other,box
    e.dispose()

def request():return Request({'type':'http','method':'POST','path':'/test','headers':[],'client':('127.0.0.1',1)})

def attach(name,target=None):return CampaignAttachmentIn(filename=name,content_type='text/plain',content_base64=base64.b64encode(name.encode()).decode(),recipient_email=target)

def payload(box,attachments):return PrepareIn(mailbox_id=box.id,name='Test',source_format='text',content='a@example.org\nb@example.org',subject_template='Subject',body_template='Body',attachments=attachments)

def test_campaign_attachments_isolate_recipients(env):
    db,admin,_,box=env
    c=create_campaign(payload(box,[attach('common.txt'),attach('private-a.txt','a@example.org')]),request(),admin,db)
    assert {x[0] for x in files_for_recipient(db,c['id'],'a@example.org')}=={'common.txt','private-a.txt'}
    assert [x[0] for x in files_for_recipient(db,c['id'],'b@example.org')]==['common.txt']
    with pytest.raises(HTTPException):create_campaign(payload(box,[attach('bad.txt','c@example.org')]),request(),admin,db)
    assert len(db.scalars(select(BulkCampaign)).all())==1
    with pytest.raises(HTTPException):prepare_attachments([attach(str(i)) for i in range(6)],[{'email':'a@example.org'}])

def test_schedule_pause_due_and_separate_sends(env):
    db,admin,_,box=env
    c=create_campaign(payload(box,[attach('common.txt'),attach('a.txt','a@example.org')]),request(),admin,db)
    now=datetime.now(timezone.utc)
    with pytest.raises(HTTPException):start_campaign(c['id'],ConfirmIn(confirmed=True,scheduled_at=now-timedelta(minutes=1)),request(),admin,db)
    assert start_campaign(c['id'],ConfirmIn(confirmed=True,scheduled_at=now+timedelta(hours=1)),request(),admin,db)['status']=='scheduled'
    with patch('app.services.outgoing.send_outbound') as send:
        assert worker_once(db) is None;send.assert_not_called()
    assert pause_campaign(c['id'],request(),admin,db)['status']=='paused'
    start_campaign(c['id'],ConfirmIn(confirmed=True,scheduled_at=now+timedelta(hours=1)),request(),admin,db)
    campaign=db.get(BulkCampaign,c['id']);campaign.scheduled_at=now-timedelta(seconds=1);db.commit()
    with patch('app.services.outgoing.send_outbound',return_value={'delivery_status':'submitted'}) as send:
        assert worker_once(db);first=send.call_args.kwargs;assert first['to']==['a@example.org'];assert {a[0] for a in first['files']}=={'common.txt','a.txt'}
        campaign.last_attempt_at=now-timedelta(minutes=1);db.commit()
        assert worker_once(db);second=send.call_args.kwargs;assert second['to']==['b@example.org'];assert [a[0] for a in second['files']]==['common.txt']
        assert send.call_count==2
    assert {r.status for r in db.scalars(select(BulkRecipient))}=={'submitted'}

def test_shared_opt_in_and_personal_precedence(env):
    db,admin,other,_=env
    db.add_all([Contact(owner_id=admin.id,name='Private admin',email='hidden@example.org'),Contact(owner_id=other.id,name='Personal',email='common@example.org'),SharedContact(name='Company',email='common@example.org'),SharedContact(name='Shared',email='shared@example.org')]);db.commit()
    with pytest.raises(HTTPException):list_contacts(user=other,db=db,scope='shared',offset=0,limit=20)
    assert len(list_contacts(user=other,db=db,scope='all',offset=0,limit=20))==1
    db.add(IntegrationSettings(id=1,shared_contacts_enabled=True));db.commit()
    result=list_contacts(user=other,db=db,scope='all',offset=0,limit=20)
    assert {r['email']:r['name'] for r in result}=={'common@example.org':'Personal','shared@example.org':'Shared'}
    assert len(list_contacts(user=other,db=db,scope='shared',offset=0,limit=20))==2

@pytest.mark.parametrize('url',['http://fcm.googleapis.com/fcm/send/x','https://fcm.googleapis.com.evil.org/fcm/send/x','https://fcm.googleapis.com:443/fcm/send/x','https://fcm.googleapis.com/fcm/send/../x','https://fcm.googleapis.com/fcm/send/x?foo=bar','https://127.0.0.1/fcm/send/x'])
def test_push_endpoint_rejects_untrusted_hosts(url):
    with pytest.raises(HTTPException):validate_endpoint(url)

def test_push_vapid_keys_and_session_revocation(env):
    db,admin,_,box=env
    admin.totp_secret_encrypted='synthetic'
    ses=Session(user_id=admin.id,token_hash='test',csrf_hash='test',mfa_methods=['totp'],expires_at=datetime.now(timezone.utc)+timedelta(minutes=5));msg=Message(mailbox_id=box.id,direction='inbound');db.add_all([ses,msg]);db.flush()
    private,public=generate_keys();assert decrypt_secret(private)
    endpoint='https://fcm.googleapis.com/fcm/send/synthetic';auth=base64.urlsafe_b64encode(b'x'*16).decode().rstrip('=')
    data=validate_subscription(endpoint,public,auth);assert data['endpoint']==endpoint
    with pytest.raises(HTTPException):validate_subscription(endpoint,public,'bad')
    sub=BrowserPushSubscription(user_id=admin.id,session_id=ses.id,endpoint_hash='fake',subscription_encrypted='x');db.add(sub);db.commit()
    assert authorized(db,sub,admin,box,msg)
    ses.expires_at=datetime.now(timezone.utc)-timedelta(minutes=1);db.commit();assert not authorized(db,sub,admin,box,msg)

def test_graph_fixed_destination_and_202():
    class Resp:
        def __init__(self,status,raw=b''):self.status=status;self.raw=raw
        def read(self,n):return self.raw[:n]
        def __enter__(self):return self
        def __exit__(self,*args):pass
    c=SimpleNamespace(graph_tenant='11111111-1111-1111-1111-111111111111',graph_client='22222222-2222-2222-2222-222222222222',graph_secret_encrypted=encrypt_secret('synthetic-secret'),from_address='sender@example.org')
    with patch('app.services.graph_mail.build_opener') as op:
        op.return_value.open.side_effect=[Resp(200,b'{"access_token":"synthetic-token","token_type":"Bearer"}'),Resp(202)]
        send_graph(c,'recipient@example.org','Subject','Body')
        first,second=[x.args[0] for x in op.return_value.open.call_args_list]
        assert first.full_url.startswith('https://login.microsoftonline.com/')
        assert second.full_url=='https://graph.microsoft.com/v1.0/users/sender%40example.org/sendMail'
        assert json.loads(second.data)['message']['toRecipients']==[{'emailAddress':{'address':'recipient@example.org'}}]
    with patch('app.services.graph_mail.build_opener') as op:
        op.return_value.open.side_effect=[Resp(200,b'{"access_token":"synthetic-token","token_type":"Bearer"}'),Resp(200)]
        with pytest.raises(RuntimeError):send_graph(c,'recipient@example.org','Subject','Body')


@pytest.mark.parametrize('change',['password','remembered','preview','retired'])
def test_browser_push_suppresses_restricted_sessions(env,change):
    from app.services.browser_push import authorized_platform,process_push
    from app.models import Notification,BrowserPushJob
    db,admin,_,box=env
    admin.totp_secret_encrypted='synthetic'
    ses=Session(user_id=admin.id,token_hash='test',csrf_hash='test',mfa_methods=['totp'],expires_at=datetime.now(timezone.utc)+timedelta(minutes=5))
    msg=Message(mailbox_id=box.id,direction='inbound')
    private,public=generate_keys()
    db.add_all([ses,msg,IntegrationSettings(id=1,push_enabled=True,vapid_private_encrypted=private,vapid_public=public,push_contact='test@example.org')]);db.flush()
    sub=BrowserPushSubscription(user_id=admin.id,session_id=ses.id,endpoint_hash='fake',subscription_encrypted='x')
    notice=Notification(user_id=admin.id,mailbox_id=box.id,message_id=msg.id,kind='new_mail',title='Synthetic',in_app_visible=True)
    db.add_all([sub,notice]);db.flush()
    job=BrowserPushJob(subscription_id=sub.id,notification_id=notice.id)
    db.add(job);db.commit()
    assert authorized(db,sub,admin,box,msg) and authorized_platform(db,sub,admin)
    if change=='password':admin.password_change_required=True
    elif change=='remembered':ses.remembered=True
    elif change=='preview':ses.preview_context='preview'
    elif change=='retired':admin.retired_at=datetime.now(timezone.utc)
    db.commit()
    assert not authorized(db,sub,admin,box,msg) and not authorized_platform(db,sub,admin)
    with patch('app.services.browser_push.send_push') as send:
        assert process_push(db)==0
        send.assert_not_called()
    assert db.get(BrowserPushJob,job.id).status=='suppressed'


def test_web_push_rebind_drops_pending_old_binding(env):
    from app.models import Notification,BrowserPushJob
    from app.routes.browser_push import subscribe,SubscriptionIn
    db,admin,_,box=env
    admin.totp_secret_encrypted='synthetic'
    s1=Session(user_id=admin.id,token_hash='first',csrf_hash='first',mfa_methods=['totp'],expires_at=datetime.now(timezone.utc)+timedelta(minutes=5))
    s2=Session(user_id=admin.id,token_hash='second',csrf_hash='second',mfa_methods=['totp'],expires_at=datetime.now(timezone.utc)+timedelta(minutes=5))
    private,public=generate_keys()
    db.add_all([s1,s2,IntegrationSettings(id=1,push_enabled=True,vapid_private_encrypted=private,vapid_public=public,push_contact='test@example.org')]);db.commit()
    data=SubscriptionIn(endpoint='https://fcm.googleapis.com/fcm/send/synthetic',keys={'p256dh':public,'auth':base64.urlsafe_b64encode(b'x'*16).decode().rstrip('=')})
    req=request();req.state.session=s1
    assert subscribe(data,req,admin,db)=={'ok':True}
    sub=db.scalar(select(BrowserPushSubscription))
    n=Notification(user_id=admin.id,mailbox_id=box.id,kind='sync_error',title='Synthetic');db.add(n);db.flush()
    db.add(BrowserPushJob(subscription_id=sub.id,notification_id=n.id));db.commit()
    assert subscribe(data,req,admin,db)=={'ok':True}
    assert db.scalar(select(BrowserPushJob)) is not None
    req.state.session=s2
    assert subscribe(data,req,admin,db)=={'ok':True}
    assert db.scalar(select(BrowserPushJob)) is None
    assert db.scalar(select(BrowserPushSubscription)).session_id==s2.id
