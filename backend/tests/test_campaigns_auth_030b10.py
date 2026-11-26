"""0.3.0-beta.10 isolated regression tests: no live SMTP or providers."""
import base64
import csv
import io
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import pytest
from fastapi import HTTPException, Response, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import (User, Mailbox, MailboxGrant, AccessGroup, GroupMember,
                        StrongAuthSettings, BulkSettings, BulkCampaign, BulkRecipient,
                        Passkey, Session, LoginChallenge)
from app.services.bulk_campaigns import prepare, worker_once
from app.services.strong_auth import effective_policy, enrolled, fulfilled, remaining
from app.routes.strong_auth_policies import update_global, PolicyIn
from app.routes.security_factors import finish_login
from app.security import token_hash

# Legacy test fixtures never touch the host or external mailboxes.
@pytest.fixture
def fixture():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    manager=User(username='manager',email='manager@example.com',role='operator',password_hash='unused')
    admin=User(username='admin',email='admin@example.com',role='admin',password_hash='unused')
    db.add_all([admin,manager]);db.flush()
    box=Mailbox(name='Prova',email_address='test@example.com',imap_host='imap.test',imap_username='i',
                imap_password_encrypted='cipher',smtp_host='smtp.test',smtp_username='s',
                smtp_password_encrypted='cipher',initial_sync_policy='none')
    db.add(box);db.flush()
    db.add(MailboxGrant(user_id=manager.id,mailbox_id=box.id,can_manage=True,can_send=True,can_read=True,can_bulk_send=True))
    db.commit()
    try:
        yield db,admin,manager,box
    finally:
        db.close();engine.dispose()


def prepare_csv(rows,subject='Gentile {{Nome}}',body='PEC per {{Nome}}'):
    source='email;Nome\n'+rows
    return prepare('csv','',base64.b64encode(source.encode()).decode(),subject,body)


def test_csv_dynamic_one_message_each():
    result=prepare_csv('a@example.com;Alfa\nb@example.com;Beta')
    assert result['count']==2
    assert len(set(x['email'] for x in result['rows']))==2
    assert [x['subject'] for x in result['rows']]==['Gentile Alfa','Gentile Beta']
    assert result['placeholders']==['Nome']


def test_text_multiline_no_collective_recipients():
    result=prepare('text','a@example.com\nb@example.com','','Avviso','Corpo')
    assert result['count']==2
    assert all('bcc' not in x and 'cc' not in x for x in result['rows'])


def test_missing_placeholder_and_empty_column_blocked():
    with pytest.raises(HTTPException,match='Placeholder senza colonna'):
        prepare_csv('a@example.com;Alfa',subject='{{NonEsiste}}')
    with pytest.raises(HTTPException,match='senza valore'):
        prepare_csv('a@example.com;')


def test_reject_duplicate_mail_and_injection():
    with pytest.raises(HTTPException,match='duplicato'):
        prepare_csv('a@example.com;Uno\nA@EXAMPLE.COM;Due')
    with pytest.raises(HTTPException,match='Oggetto con caratteri'):
        prepare_csv('a@example.com;"Nome\nOggetto"')


def test_csv_size_and_rows_limits():
    with pytest.raises(HTTPException,match='2000'):
        prepare('text','\n'.join(f'x{i}@example.com' for i in range(2001)),'','A','B')


def test_xlsx_column_mapping_and_formula_reject():
    from openpyxl import Workbook
    book=Workbook();sheet=book.active
    sheet.append(['email','Nome'])
    sheet.append(['a@example.com','Luca'])
    stream=io.BytesIO();book.save(stream)
    result=prepare('xlsx','',base64.b64encode(stream.getvalue()).decode(),'Ciao {{Nome}}','Messaggio')
    assert result['rows'][0]['subject']=='Ciao Luca'
    sheet['B2']='=1+1';stream=io.BytesIO();book.save(stream)
    with pytest.raises(HTTPException,match='formule'):
        prepare('xlsx','',base64.b64encode(stream.getvalue()).decode(),'Oggetto','Corpo')


def campaign(db,owner,box,count=2):
    item=BulkCampaign(mailbox_id=box.id,created_by_id=owner.id,name='Campagna',
        subject_template='Oggetto',body_template='Corpo',status='running',recipient_count=count)
    db.add(item);db.flush()
    db.add_all(BulkRecipient(campaign_id=item.id,ordinal=i+1,email=f'c{i}@example.com',
        variables={},subject='Oggetto',body='Corpo') for i in range(count))
    db.add(BulkSettings(id=1,enabled=True,min_interval_seconds=10));db.commit()
    return item


def test_bulk_disabled_by_default(fixture):
    db,admin,manager,box=fixture
    item=campaign(db,manager,box)
    db.get(BulkSettings,1).enabled=False;db.commit()
    assert worker_once(db) is None
    assert [r.status for r in db.scalars(select(BulkRecipient))]==['pending','pending']


def test_worker_claims_before_send_and_distinct_mail(fixture,monkeypatch):
    db,admin,manager,box=fixture
    item=campaign(db,manager,box)
    calls=[]
    def fake_send(db, mailbox, user, request, *, to, cc, bcc, subject, body, files, campaign_recipient):
        # Database already committed to sending before touching the SMTP transport.
        assert db.get(BulkRecipient,campaign_recipient.id).status=='sending'
        assert files==[]  # Legacy campaigns with no attachments remain unchanged.
        calls.append((to,cc,bcc))
        return {'delivery_status':'submitted'}
    monkeypatch.setattr('app.services.outgoing.send_outbound',fake_send)
    assert worker_once(db)
    assert calls==[(['c0@example.com'],[],[])]
    assert db.scalars(select(BulkRecipient).order_by(BulkRecipient.ordinal)).first().status=='submitted'
    assert worker_once(db) is None  # Per-campaign rate limiting.
    item.last_attempt_at=datetime.now(timezone.utc)-timedelta(seconds=11);db.commit()
    assert worker_once(db)
    assert calls==[(['c0@example.com'],[],[]),(['c1@example.com'],[],[])]


def test_unknown_result_never_retried(fixture,monkeypatch):
    db,admin,manager,box=fixture
    item=campaign(db,manager,box,count=1)
    calls=[]
    def fail(*args,**kwargs):
        calls.append(1)
        raise HTTPException(502,'uncertain outcome')
    monkeypatch.setattr('app.services.outgoing.send_outbound',fail)
    assert worker_once(db)
    assert db.scalar(select(BulkRecipient)).status=='unknown'
    assert worker_once(db) is None
    assert len(calls)==1


def test_stale_sending_becomes_unknown_and_cannot_replay(fixture,monkeypatch):
    db,admin,manager,box=fixture
    item=campaign(db,manager,box,count=1)
    r=db.scalar(select(BulkRecipient))
    r.status='sending';r.attempted_at=datetime.now(timezone.utc)-timedelta(minutes=8);db.commit()
    monkeypatch.setattr('app.services.outgoing.send_outbound',lambda *a,**kw:pytest.fail('would duplicate'))
    assert worker_once(db) is None
    assert r.status=='unknown'


def test_revoking_manager_pauses_campaign(fixture):
    db,admin,manager,box=fixture
    item=campaign(db,manager,box)
    db.query(MailboxGrant).delete();db.commit()
    assert worker_once(db) is None
    assert item.status=='paused'


def test_policy_merge_global_user_group(fixture):
    db,admin,manager,box=fixture
    group=AccessGroup(name='Team',active=True,strong_auth_policy='passkey')
    db.add(group);db.flush()
    db.add(GroupMember(group_id=group.id,user_id=manager.id))
    manager.strong_auth_policy='totp'
    db.add(StrongAuthSettings(id=1,global_policy='any'));db.commit()
    assert effective_policy(db,manager)=='totp'
    manager.strong_auth_policy=None;db.commit();assert effective_policy(db,manager)=='passkey'
    manager.strong_auth_policy='optional';db.commit();assert effective_policy(db,manager)=='optional'
    manager.strong_auth_policy='totp';db.commit()
    assert not fulfilled('both',['totp'])
    assert fulfilled('both',['totp','passkey'])
    assert remaining('both',['totp'],['totp','passkey'])==['passkey']
    group.active=False;db.commit()
    assert effective_policy(db,manager)=='totp'
    assert effective_policy(db,admin)=='any'


def test_admin_cannot_enable_locking_global_policy(fixture):
    db,admin,manager,box=fixture
    with pytest.raises(HTTPException,match='bloccherebbe'):
        update_global(PolicyIn(policy='both'),Request({'type':'http','headers':[]}),admin,db)
    db.rollback()
    assert db.get(StrongAuthSettings,1) is None


def test_two_factors_require_two_unique_challenges(fixture):
    db,admin,manager,box=fixture
    manager.totp_secret_encrypted='placeholder-only-not-checked-in-service'
    manager.strong_auth_policy='both'
    db.add(Passkey(user_id=manager.id,label='Device',credential_id='fake-id',credential_public_key='fake-key'))
    token=LoginChallenge(user_id=manager.id,token_hash=token_hash('start'),purpose='login',
        expires_at=datetime.now(timezone.utc)+timedelta(minutes=5))
    db.add(token);db.commit()
    request=Request({'type':'http','headers':[]})
    response=Response()
    part=finish_login(db,manager,token,response,request,'totp')
    assert part['mfa_required'] is True and part['methods']==['passkey']
    assert not db.scalars(select(Session)).all()
    from app.routes.security_factors import challenge
    second=challenge(db,part['challenge_token'],'login')
    finished=finish_login(db,manager,second,response,request,'passkey')
    assert finished['ok'] is True and finished['user']['mfa_setup_required'] is False
    session=db.scalar(select(Session))
    assert session.mfa_verified and session.mfa_methods==['passkey','totp']


def test_csv_formula_injection_is_escaped():
    from app.routes.bulk_campaigns import protect_cell
    assert protect_cell('=1+1')=="'=1+1"
    assert protect_cell('+SUM(1)')=="'+SUM(1)"
    assert protect_cell('safe')=='safe'


def test_campaign_smtp_persists_distinct_message_eml_before_network(fixture, monkeypatch, tmp_path):
    """Integration with real composition/storage, but a completely mocked SMTP socket."""
    from contextlib import contextmanager
    from types import SimpleNamespace
    from app.models import Message
    from app.services.outgoing import send_outbound
    db,admin,manager,box=fixture
    item=campaign(db,manager,box,count=2)
    monkeypatch.setattr('app.services.storage.get_settings',lambda: SimpleNamespace(storage_root=str(tmp_path)))
    sent=[]
    @contextmanager
    def fake_smtp(mailbox):
        class Conn:
            def send_message(self,mime,from_addr,to_addrs):
                assert len(to_addrs)==1 and not mime.get('Bcc') and not mime.get('Cc')
                assert db.scalar(select(BulkRecipient).where(BulkRecipient.status=='sending')).message_id
                sent.append((str(mime['Message-ID']),list(to_addrs)))
                return {}
        yield Conn()
    monkeypatch.setattr('app.services.connections.smtp_connect',fake_smtp)
    assert worker_once(db)
    item.last_attempt_at=datetime.now(timezone.utc)-timedelta(seconds=20);db.commit()
    assert worker_once(db)
    assert len(sent)==2
    assert sent[0][0]!=sent[1][0]
    assert [x[1] for x in sent]==[['c0@example.com'],['c1@example.com']]
    rows=db.scalars(select(BulkRecipient).order_by(BulkRecipient.ordinal)).all()
    assert all(r.status=='submitted' and r.message_id for r in rows)
    msgs=[db.get(Message,r.message_id) for r in rows]
    assert all(m.delivery_status=='submitted' and m.raw_path for m in msgs)
    assert all((tmp_path/m.raw_path).is_file() for m in msgs)
    assert len(set(m.internet_message_id for m in msgs))==2


def test_campaign_smtp_uncertainty_persists_message_no_replay(fixture, monkeypatch, tmp_path):
    from contextlib import contextmanager
    from types import SimpleNamespace
    from app.models import Message
    import smtplib
    db,admin,manager,box=fixture
    campaign(db,manager,box,count=1)
    monkeypatch.setattr('app.services.storage.get_settings',lambda: SimpleNamespace(storage_root=str(tmp_path)))
    calls=[]
    @contextmanager
    def fake_smtp(mailbox):
        class Conn:
            def send_message(self,mime,from_addr,to_addrs):
                calls.append(1)
                raise smtplib.SMTPServerDisconnected('connection lost after DATA')
        yield Conn()
    monkeypatch.setattr('app.services.connections.smtp_connect',fake_smtp)
    assert worker_once(db)
    row=db.scalar(select(BulkRecipient))
    assert row.status=='unknown' and row.message_id
    assert db.get(Message,row.message_id).delivery_status=='unknown'
    assert worker_once(db) is None
    assert len(calls)==1


def test_template_expansion_memory_limit():
    content='\n'.join(f'user{i}@example.com' for i in range(150))
    with pytest.raises(HTTPException, match='20 MiB'):
        prepare('text',content,'','Oggetto','A'*180000)
