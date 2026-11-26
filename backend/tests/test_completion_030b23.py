"""Synthetic beta23 tests, never contact production or a provider."""
from datetime import datetime,timezone
from types import SimpleNamespace
from uuid import uuid4
from email.message import EmailMessage
from unittest.mock import patch,MagicMock
from fastapi import Request,HTTPException
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
import pytest
from app.database import Base
from app.models import User,Mailbox,MailboxGrant,Message,AccessGroup,PlatformExtras,AuditEvent,BulkCampaign,BulkRecipient,ClientIPSettings
from app.services.client_ip import resolve_client_ip,normalize_networks
from app.dependencies import mailbox_permissions,need_mailbox
from app.routes.messages import _visibility_query,permitted
from app.routes.mailboxes import list_mailboxes
from app.routes.access_groups import update_group,GroupUpdate,list_members,add_member,list_groups
from app.routes.browser_push import dismiss_prompt
from app.services.auditing import audit
from app.services.audit_archive import create,verify
from app.services.reputation import normalize_list,apply_reputation
from app.services.receipt_signature import verify_historical
from app.services.system_mail import send_email
from app.cli.reconcile_campaigns import automatic_reconciliation
from app.config import get_settings

@pytest.fixture
def db():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as s:yield s
    engine.dispose()

def request(peer='172.26.0.4',**headers):
    return Request({'type':'http','method':'POST','path':'/test','headers':[(k.replace('_','-').encode(),v.encode()) for k,v in headers.items()],'client':(peer,1234)})

def data(db):
    admin=User(username='admin',email='a@example.org',role='admin',password_hash='x')
    operator=User(username='user',email='u@example.org',role='operator',password_hash='x')
    box=Mailbox(name='Sample',email_address='box@example.org',imap_host='imap.example.org',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
    db.add_all([admin,operator,box]);db.flush();db.add(MailboxGrant(user_id=operator.id,mailbox_id=box.id,can_read=True,can_send=True,can_manage=True));db.commit();return admin,operator,box

def test_proxy_chain_and_spoofing(db):
    cfg={'source':'xff','trusted_proxies':['172.26.0.4/32','172.27.0.2/32']}
    r=request(x_forwarded_for='192.0.2.99, 203.0.113.9, 172.27.0.2')
    assert resolve_client_ip(r,settings=cfg)['ip']=='203.0.113.9'
    assert resolve_client_ip(request('203.0.113.7',x_forwarded_for='192.0.2.1'),settings=cfg)['ip']=='203.0.113.7'
    assert resolve_client_ip(request(x_forwarded_for='broken, 172.27.0.2'),settings=cfg)['reason']=='missing_or_invalid_header'
    assert resolve_client_ip(request(x_forwarded_for='172.27.0.2'),settings=cfg)['reason']=='all_hops_trusted'
    with pytest.raises(ValueError):normalize_networks(['0.0.0.0/0'])
    with pytest.raises(ValueError):normalize_networks(['::/0'])
    db.add(ClientIPSettings(id=1,**cfg));db.commit();a=audit(db,'test',request=r);assert a.ip=='203.0.113.9'

def test_mailbox_disable_preserves_data(db):
    admin,user,box=data(db);msg=Message(mailbox_id=box.id,direction='inbound',subject='Original');db.add(msg);db.commit()
    assert mailbox_permissions(db,user,box)==(True,True,True)
    box.active=False;db.commit()
    assert not any(mailbox_permissions(db,user,box));assert list_mailboxes(user=user,db=db)==[]
    assert list_mailboxes(user=admin,db=db)[0]['active'] is False
    for actor in (user,admin):
        assert db.scalars(_visibility_query(db,actor)).all()==[]
        with pytest.raises(HTTPException):permitted(db,actor,msg)
    assert db.get(Message,msg.id) is not None
    box.active=True;db.commit();assert db.scalars(_visibility_query(db,user)).all()==[msg]

def test_group_actions_and_push_dismissal(db):
    admin,user,_=data(db);g=AccessGroup(name='Old',source='local');ldap=AccessGroup(name='LDAP',source='ldap');db.add_all([g,ldap]);db.commit()
    assert update_group(g.id,GroupUpdate(name='New'),request(),admin,db)['name']=='New'
    with pytest.raises(HTTPException):update_group(ldap.id,GroupUpdate(name='Forbidden'),request(),admin,db)
    add_member(g.id,user.id,request(),admin,db);assert list_members(g.id,0,20,admin,db)['items'][0]['id']==user.id
    summary=list_groups(admin=admin,db=db,paginated=True,summary=True,q='New',offset=0,limit=20);assert summary['items'][0]['member_count']==1 and 'member_ids' not in summary['items'][0]
    dismiss_prompt(request(),user,db);db.expire_all();assert db.get(User,user.id).push_prompt_dismissed

def test_checkpoint_exact_membership(db,tmp_path):
    a=audit(db,'a');db.add(AuditEvent(action='legacy',details={}));db.commit()
    dest=create(db,tmp_path);assert dest.stat().st_mode&0o777==0o600;assert verify(db,dest)['matches']
    audit(db,'new');db.commit();assert verify(db,dest)['matches']
    db.delete(a);db.commit();assert not verify(db,dest)['matches']
    dest.write_bytes(dest.read_bytes().replace(b'"count":2',b'"count":9'))
    with pytest.raises(ValueError):verify(db,dest)

def test_local_reputation(db):
    _,_,box=data(db);cfg=PlatformExtras(id=1,reputation_enabled=True,reputation_allow=['allowed@example.org'],reputation_block=['example.org']);db.add(cfg);db.commit()
    def check(sender,expected):
        msg=EmailMessage();msg['From']=sender;msg.set_content('Example');row=Message(mailbox_id=box.id,sender=sender,direction='inbound',workflow_state='unmanaged');db.add(row);db.flush()
        assert apply_reputation(db,row,msg.as_bytes())==expected
        assert row.workflow_state==('spam' if expected else 'unmanaged')
    check('allowed@example.org',False);check('unknown@example.org',True);check('unknown@other.example',False)
    assert normalize_list(['Example.ORG','example.org'])==['example.org']
    with pytest.raises(ValueError):normalize_list(['*.example.org'])

def test_exchange_oauth_no_basic_auth():
    cfg=SimpleNamespace(provider='exo_oauth',from_address='sender@example.org')
    with patch('app.services.graph_mail.access_token',return_value='synthetic-token') as token,patch('app.services.system_mail.smtplib.SMTP') as ctor:
        conn=ctor.return_value;conn.send_message.return_value={};send_email(cfg,'dest@example.org','Subject','Body')
        token.assert_called_once_with(cfg,'https://outlook.office365.com/.default');ctor.assert_called_once_with('smtp.office365.com',587,timeout=20)
        assert conn.auth.call_args.args[0]=='XOAUTH2';assert conn.auth.call_args.args[1]().endswith('synthetic-token\x01\x01');conn.login.assert_not_called();conn.starttls.assert_called_once();conn.send_message.assert_called_once()

def test_historical_missing_evidence_fails_closed(tmp_path,monkeypatch):
    cfg=get_settings();monkeypatch.setattr(cfg,'pec_historical_bundle','');assert verify_historical(tmp_path/'msg.eml',str(uuid4()))['historical']=='not_configured'
    for key,value in [('pec_historical_bundle','/invalid/pec'),('pec_tsa_bundle','/invalid/tsa'),('pec_timestamp_dir',str(tmp_path))]:monkeypatch.setattr(cfg,key,value)
    assert verify_historical(tmp_path/'msg.eml',str(uuid4()))['historical']=='timestamp_missing'

def test_auto_reconcile_exact_proof(db):
    admin,_,box=data(db);campaign=BulkCampaign(mailbox_id=box.id,created_by_id=admin.id,name='Test',subject_template='s',body_template='b',recipient_count=1,status='completed_with_errors');msg=Message(mailbox_id=box.id,direction='outbound',created_by_id=admin.id,internet_message_id='<test@example.org>',recipients=['r@example.org'],cc=[],bcc=[],delivery_status='submitted');db.add_all([campaign,msg]);db.flush();row=BulkRecipient(campaign_id=campaign.id,ordinal=1,email='r@example.org',subject='s',body='b',status='unknown',message_id=msg.id,attempted_at=datetime.now(timezone.utc));db.add(row);db.commit()
    assert automatic_reconciliation(db)[1]==0
    audit(db,'message.send_started',admin,mailbox_id=box.id,message_id=msg.id,details={'bulk_recipient_id':row.id,'bulk_campaign_id':campaign.id});audit(db,'message.smtp_submitted',admin,mailbox_id=box.id,message_id=msg.id,details={'refused_count':0});db.commit()
    with patch('app.services.outgoing.send_outbound',side_effect=AssertionError('Must never resend')):assert automatic_reconciliation(db)[1]==1
    assert row.status=='submitted' and campaign.status=='completed'
