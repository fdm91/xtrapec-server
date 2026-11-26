from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
import json
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database import Base
from app.models import User, Mailbox, Message, AuditEvent, BulkCampaign, BulkRecipient
from app.services.ldap_endpoints import select_host
from app.services.ldap_cache import server_unreachable
from app.routes.operations import mailbox_state, operations_health, audit_integrity
from app.services.auditing import audit
from app.cli.audit_checkpoint import create, verify
from app.cli.reconcile_campaigns import reconcile_one
from app.services.rules import validate_expression,expression_matches

@pytest.fixture
def db():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as session:yield session
    engine.dispose()


def box(name):
    return Mailbox(name=name,email_address=f'{name}@example.org',imap_host='imap.example.org',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')


def test_ordered_failover_only_before_bind():
    cfg=SimpleNamespace(host='dc01.example.org',secondary_host='dc02.example.org',port=636)
    with patch('app.services.ldap_endpoints.tcp_unreachable',side_effect=[False]) as probe:
        assert select_host(cfg)==cfg.host and probe.call_count==1
    with patch('app.services.ldap_endpoints.tcp_unreachable',side_effect=[True,False]) as probe:
        assert select_host(cfg)==cfg.secondary_host and probe.call_count==2
    with patch('app.services.ldap_endpoints.tcp_unreachable',side_effect=[True,True]):
        with pytest.raises(ConnectionError):select_host(cfg)
    with patch('app.services.ldap_cache.tcp_unreachable',side_effect=[True,False]):assert not server_unreachable(cfg)
    with patch('app.services.ldap_cache.tcp_unreachable',side_effect=[True,True]):assert server_unreachable(cfg)
    cfg.secondary_host=None
    with patch('app.services.ldap_endpoints.tcp_unreachable') as probe:
        assert select_host(cfg)==cfg.host;probe.assert_not_called()


def test_health_states_and_timestamps(db):
    now=datetime.now(timezone.utc)
    assert mailbox_state(True,None,0,120,now)=='unknown'
    assert mailbox_state(False,now,3,120,now)=='paused'
    assert mailbox_state(True,now,0,120,now)=='online'
    assert mailbox_state(True,now,1,120,now)=='degraded'
    assert mailbox_state(True,now,3,120,now)=='offline'
    assert mailbox_state(True,now-timedelta(minutes=10),0,120,now)=='stale'
    a,b,c=box('a'),box('b'),box('c');a.last_access_check_at=now;b.last_access_check_at=now;b.consecutive_access_failures=3
    db.add_all([a,b,c]);db.commit()
    health=operations_health(user=None,db=db)
    assert health['checked_at']>=now and health['mailbox_counts']['online']==1 and health['mailbox_counts']['offline']==1 and health['mailbox_counts']['unknown']==1
    assert {x['name']:x['state'] for x in health['mailboxes']}=={'a':'online','b':'offline','c':'unknown'}
    assert all('imap_password_encrypted' not in x for x in health['mailboxes'])


def test_recent_audit_sample_bounded(db):
    for i in range(110):audit(db,'sample',details={'n':i})
    db.commit()
    recent=audit_integrity(limit=1000,recent=True,user=None,db=db)
    assert recent['sample'] and recent['next_cursor'] is None and len(recent['items'])==100
    assert recent['counts']['valid']==100 and recent['checked_at'].tzinfo
    manual=audit_integrity(limit=50,user=None,db=db)
    assert len(manual['items'])==50 and manual['next_cursor'] and not manual['sample']


def test_external_checkpoint_detects_deletion_and_modified_seal(db,tmp_path):
    a=audit(db,'a');b=AuditEvent(action='historical',details={});db.add(b);db.commit()
    p=tmp_path/'anchor.json';create(db,p,datetime.now(timezone.utc))
    assert verify(db,p)['matches'];assert p.stat().st_mode&0o777==0o600
    with pytest.raises(FileExistsError):create(db,p,datetime.now(timezone.utc))
    audit(db,'later');db.commit();assert verify(db,p)['matches']
    db.delete(a);db.commit();assert not verify(db,p)['matches']
    obj=json.loads(p.read_text());obj['payload']['count']=99;p.write_text(json.dumps(obj))
    with pytest.raises(ValueError):verify(db,p)


def test_campaign_recovery_requires_exact_sealed_audit(db):
    user=User(username='owner21',email='owner21@example.org',role='admin',password_hash='x');mail=box('camp21')
    db.add_all([user,mail]);db.flush()
    campaign=BulkCampaign(mailbox_id=mail.id,created_by_id=user.id,name='Test',subject_template='x',body_template='y',recipient_count=1,status='completed_with_errors')
    msg=Message(mailbox_id=mail.id,direction='outbound',created_by_id=user.id,internet_message_id='<test21@example.org>',recipients=['r@example.org'],cc=[],bcc=[],delivery_status='submitted')
    db.add_all([campaign,msg]);db.flush()
    row=BulkRecipient(campaign_id=campaign.id,ordinal=1,email='r@example.org',subject='x',body='y',status='unknown',message_id=msg.id,attempted_at=datetime.now(timezone.utc))
    db.add(row);db.flush();db.commit()
    assert reconcile_one(db,campaign,row,True)=='no_exact_evidence'
    audit(db,'message.send_started',user,mailbox_id=mail.id,message_id=msg.id,details={'bulk_recipient_id':row.id,'bulk_campaign_id':campaign.id})
    audit(db,'message.smtp_submitted',user,mailbox_id=mail.id,message_id=msg.id,details={'refused_count':0});db.commit()
    assert reconcile_one(db,campaign,row)=='candidate_smtp_submitted' and row.status=='unknown'
    row.email='someoneelse@example.org';assert reconcile_one(db,campaign,row,True)=='no_exact_evidence';row.email='r@example.org'
    assert reconcile_one(db,campaign,row,True)=='recovered_smtp_submitted' and row.status=='submitted' and campaign.status=='completed'
    assert reconcile_one(db,campaign,row,True)=='no_exact_evidence'


def test_advanced_rules():
    message=SimpleNamespace(sender='"trusted@example.org" <evil@example.org>',subject='notabill invoice',body_text='Test contract.',size_bytes=1234,recipients=[],cc=[],bcc=[])
    def check(field,op,value):return expression_matches(validate_expression({'type':'condition','field':field,'operator':op,'value':value}),message)
    assert check('sender_address','equals','evil@example.org') and not check('sender_address','equals','trusted@example.org')
    assert check('size_bytes','gte','1234') and not check('size_bytes','lte','1233') and check('size_bytes','gte','0')
    assert check('subject','word','invoice') and not check('subject','word','bill')
    with pytest.raises(ValueError):check('subject','gte','1234')
    with pytest.raises(ValueError):check('size_bytes','contains','1234')
