from admin_proof_helper import authorize
"""Development checks on synthetic data only. SQLite cannot prove PG concurrency."""
import hashlib,json
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine,select,func
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.config import get_settings
from app.models import User,Mailbox,MailboxGrant,Message,Session,MailSignature,AccessGroup,GroupMember,GroupMailboxGrant,PstImportItem,PecReceipt,InstallationMode
from app.dependencies import mailbox_permissions,may_reply,may_bcc,reject_conflicting_grants
from app.services.assignments import replace_assignments,assigned_principals
from app.services.reply_leases import acquire,release,authorize_send,claim,metadata
from app.services.storage import store_eml
from app.services.mime import parse_email
from app.routes.messages import list_messages
from app.routes.mailboxes import mailbox_summary
from app.routes.retirement import preview,retire,RetireIn,Choice
from app.services.signatures import selected_signature,rendered_body
from app.cli.import_pst import ingest

RAW=b'From: sender@example.org\r\nTo: box@example.org\r\nCc: colleague@example.org\r\nDate: Wed, 25 Nov 2026 10:00:00 +0000\r\nMessage-ID: <original@example.org>\r\nSubject: Historical mail\r\n\r\nBody\r\n'
@pytest.fixture
def lab(tmp_path,monkeypatch):
    monkeypatch.setattr(get_settings(),'storage_root',str(tmp_path/'mail'))
    monkeypatch.setattr(get_settings(),'backup_min_free_bytes',1048576)
    import os,uuid
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
    url=os.getenv('XTRAPEC_TEST_PG_URL')
    if url:
        url=make_url(url)
        assert url.get_backend_name()=='postgresql' and url.host=='qa-pg' and url.database=='qa_synthetic' and url.username=='qa'
        schema='test_'+uuid.uuid4().hex
        base=create_engine(url,hide_parameters=True)
        with base.begin() as conn:conn.execute(text('CREATE SCHEMA '+schema))
        base.dispose()
        eng=create_engine(url,connect_args={'options':'-csearch_path='+schema},hide_parameters=True)
    else:eng=create_engine('sqlite+pysqlite://',poolclass=StaticPool)
    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng,expire_on_commit=False)() as db:
        db.add(InstallationMode(id=1,mode='enterprise'))
        admin=User(username='admin',email='admin@example.org',role='admin',password_hash='x',active=True)
        alice=User(username='alice',email='alice@example.org',role='operator',password_hash='x',active=True)
        bob=User(username='bob',email='bob@example.org',role='operator',password_hash='x',active=True)
        db.add_all([admin,alice,bob]);db.flush()
        box=Mailbox(name='Test',email_address='box@example.org',mode='controlled',initial_sync_policy='none',imap_host='imap.example.org',imap_username='test',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='test',smtp_password_encrypted='x',active=True)
        db.add(box);db.flush()
        db.add_all([MailboxGrant(user_id=u.id,mailbox_id=box.id,can_read=True,can_send=False,can_manage=False,can_reply_only=True,can_claim_unassigned=True) for u in (alice,bob)])
        group=AccessGroup(name='Test group',active=True);db.add(group);db.flush()
        db.add_all([GroupMember(group_id=group.id,user_id=u.id) for u in (alice,bob)])
        db.add(GroupMailboxGrant(group_id=group.id,mailbox_id=box.id,can_read=True,can_send=False,can_manage=False))
        msg=Message(mailbox_id=box.id,direction='inbound',workflow_state='unmanaged',raw_path=store_eml(box.id,'native','test',RAW),eml_sha256=hashlib.sha256(RAW).hexdigest(),size_bytes=len(RAW),**parse_email(RAW));db.add(msg)
        sessions=[]
        for i,u in enumerate((alice,bob,admin)):
            sess=Session(user_id=u.id,token_hash=str(i)*64,csrf_hash='a'*64,expires_at=datetime.now(timezone.utc)+timedelta(hours=1));db.add(sess);db.flush();req=MagicMock();req.client.host='127.0.0.1';req.state.session=sess;sessions.append(req)
        db.commit();yield db,admin,alice,bob,box,group,msg,sessions,tmp_path
    eng.dispose()

def test_unassigned_claim_and_count(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    assert mailbox_summary(admin,db)['total_unassigned']==1
    assert [r['id'] for r in list_messages(direction='inbound',user=alice,db=db)['items']]==[msg.id]
    claim(db,alice,req[0],msg.id)
    assert assigned_principals(db,msg)['user_ids']==[alice.id]
    assert mailbox_summary(admin,db)['total_unassigned']==0
    assert list_messages(direction='inbound',user=bob,db=db)['total']==0

def test_reply_lease_and_sender_policy(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[],group_ids=[group.id]);db.commit()
    result=acquire(db,alice,req[0],msg.id);token=result['token'];assert result['sender']=='sender@example.org'
    assert metadata(db,[msg])[msg.id]['user_id']==alice.id
    with pytest.raises(HTTPException) as ex:acquire(db,bob,req[1],msg.id)
    assert ex.value.status_code==409;db.rollback()
    assert authorize_send(db,box,alice,req[0],['sender@example.org'],['colleague@example.org'],[],None,msg.id,token)[0]=='<original@example.org>'
    for to,cc,bcc,origin in [(['other@example.org'],[],[],msg.id),(['sender@example.org'],[],[],None),(['sender@example.org','other@example.org'],[],[],msg.id)]:
        with pytest.raises(HTTPException):authorize_send(db,box,alice,req[0],to,cc,bcc,None,origin,token)
    box.allow_bcc=False;db.commit()
    with pytest.raises(HTTPException):authorize_send(db,box,alice,req[0],['sender@example.org'],[],['other@example.org'],None,msg.id,token)
    db.rollback();release(db,alice,req[0],msg.id,token);assert not metadata(db,[msg]);assert acquire(db,bob,req[1],msg.id)['token']

def test_inherited_conflict(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    g=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group.id));g.can_send=True;db.flush()
    with pytest.raises(HTTPException) as ex:reject_conflicting_grants(db,user_ids=[alice.id]);assert ex.value.status_code==409
    assert not mailbox_permissions(db,alice,box)[1];assert may_reply(db,alice,box)
    db.rollback()

def test_signature_scope_and_html(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    sig=MailSignature(user_id=alice.id,name='Department',format='html',body='<b>Office</b><script>alert(1)</script><img src="https://example.org/x">');db.add(sig);db.commit()
    row=selected_signature(db,alice,box,sig.id);plain,html=rendered_body('Hello',row)
    assert 'Office' in plain and 'Office' in html and '<script' not in html and 'https://example.org/x' not in html
    with pytest.raises(HTTPException):selected_signature(db,bob,box,sig.id)
    sig.personal=True;db.commit()
    with pytest.raises(HTTPException):selected_signature(db,alice,box,sig.id)

def test_retire_reassign_and_preserve_managed(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[group.id]);managed=Message(mailbox_id=box.id,direction='inbound',workflow_state='managed',assigned_to_user_id=alice.id);db.add(managed);db.commit()
    before=preview('user',alice.id,admin,db);assert before['total']==1
    data=RetireIn(fingerprint=before['fingerprint'],confirmed=True,choices=[Choice(mailbox_id=box.id,kind='user',target_id=bob.id)])
    retire('user',alice.id,data,authorize(db,admin,alice.id,'retire'),admin,db)
    assert not alice.active and alice.retired_at and assigned_principals(db,msg)=={'user_ids':[bob.id],'group_ids':[group.id]} and managed.assigned_to_user_id is None

def test_pst_ledger_idempotent_and_changed_map(lab):
    db,admin,alice,bob,box,group,msg,req,tmp=lab
    # Synthetic conversion output. NOT a real PST parser test.
    root=tmp/'imports';root.mkdir();pst=root/'fake.pst';pst.write_bytes(b'synthetic PST fixture identity');sha=hashlib.sha256(pst.read_bytes()).hexdigest()
    stage=root/('pst-'+sha);folder=stage/'eml'/'Inbox';folder.mkdir(parents=True)
    raw=RAW.replace(b'original@example.org',b'archived@example.org');(folder/'one.eml').write_bytes(raw)
    manifest={'schema':1,'pst':'fake.pst','pst_sha256':sha,'entries':[{'path':'Inbox/one.eml','size':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}]};(stage/'manifest.json').write_text(json.dumps(manifest))
    assert ingest(db,root,sha,box.id,{'Inbox':'inbound'},False)['verified']==1
    assert db.scalar(select(func.count()).select_from(PstImportItem))==0
    assert ingest(db,root,sha,box.id,{'Inbox':'inbound'},True)['imported']==1
    assert ingest(db,root,sha,box.id,{'Inbox':'inbound'},True)['already_completed']
    assert db.scalar(select(func.count()).select_from(Message).where(Message.source_kind=='pst'))==1
    with pytest.raises(ValueError):ingest(db,root,sha,box.id,{'Inbox':'outbound'},True)
    assert box.next_uid==1

def test_shared_draft_group_scope(lab):
    from app.routes.drafts import create_draft,get_draft,list_drafts
    from app.schemas import DraftIn
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[],group_ids=[group.id]);db.commit()
    token=acquire(db,alice,req[0],msg.id)['token']
    draft=create_draft(DraftIn(mailbox_id=box.id,to=['sender@example.org'],subject='Reply',body='Draft',reply_message_id=msg.id,reply_token=token,shared_group_id=group.id),req[0],alice,db)
    release(db,alice,req[0],msg.id,token)
    assert get_draft(draft['id'],bob,db)['can_edit']
    assert draft['id'] in [x['id'] for x in list_drafts(user=bob,db=db)]
    member=db.scalar(select(GroupMember).where(GroupMember.group_id==group.id,GroupMember.user_id==bob.id));db.delete(member);db.commit()
    with pytest.raises(HTTPException) as ex:get_draft(draft['id'],bob,db)
    assert ex.value.status_code==404 and not list_drafts(user=bob,db=db)

def test_receipt_arriving_before_sent_message(lab):
    from email.message import EmailMessage
    from app.services.receipts import correlate_inbound_receipt,reconcile_for_outbound
    db,admin,alice,bob,box,group,msg,req,_=lab
    mail=EmailMessage();mail['From']='provider@example.org';mail['To']=box.email_address;mail['Message-ID']='<receipt@example.org>';mail['X-Riferimento-Message-ID']='<sent@example.org>';mail.set_content('Delivery');mail.add_attachment(b'<postacert tipo="avvenuta-consegna"><dati><msgid>&lt;sent@example.org&gt;</msgid><consegna>target@example.org</consegna></dati></postacert>',maintype='application',subtype='xml',filename='daticert.xml');raw=mail.as_bytes()
    incoming=Message(mailbox_id=box.id,direction='inbound',raw_path=store_eml(box.id,'native','receipt',raw),eml_sha256=hashlib.sha256(raw).hexdigest(),size_bytes=len(raw),**parse_email(raw));db.add(incoming);db.flush()
    assert correlate_inbound_receipt(db,incoming,raw)
    sent=Message(mailbox_id=box.id,direction='outbound',internet_message_id='<sent@example.org>',recipients=['target@example.org'],delivery_status='submitted');db.add(sent);db.flush()
    assert reconcile_for_outbound(db,sent)==1;assert sent.delivery_status=='delivered';db.commit()
    assert reconcile_for_outbound(db,sent)==0


def test_retired_principals_hidden_from_current_assignments_without_losing_history(lab):
    from app.services.assignments import assignment_metadata
    from app.routes.messages import get_assignments
    from app.serializers import current_message_outputs
    from app.models import MessageAssignee, MessageGroupAssignee
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[])
    managed=Message(mailbox_id=box.id,direction='inbound',workflow_state='managed',assigned_to_user_id=alice.id)
    outbound=Message(mailbox_id=box.id,direction='outbound',workflow_state='managed')
    db.add_all([managed,outbound]);db.flush()
    db.add_all([MessageAssignee(message_id=outbound.id,user_id=alice.id),MessageAssignee(message_id=outbound.id,user_id=bob.id),MessageGroupAssignee(message_id=outbound.id,group_id=group.id)])
    db.commit()
    before=preview('user',alice.id,admin,db)
    retire('user',alice.id,RetireIn(fingerprint=before['fingerprint'],confirmed=True,choices=[Choice(mailbox_id=box.id,kind='ignore')]),authorize(db,admin,alice.id,'retire'),admin,db)
    assert managed.assigned_to_user_id is None  # operational assignment removed; audit identity retained
    assert assigned_principals(db,managed)=={'user_ids':[],'group_ids':[]}
    assert get_assignments(managed.id,admin,db)['users']==[]
    assert current_message_outputs(db,[managed])[0]['assigned_to_user_id'] is None
    result=assignment_metadata(db,[msg,managed,outbound])
    assert result[msg.id]['assigned_users']==[] and result[managed.id]['assigned_users']==[]
    assert [x['id'] for x in result[outbound.id]['assigned_users']]==[bob.id]
    assert result[outbound.id]['assigned_groups'][0]['id']==group.id
    assert mailbox_summary(admin,db)['total_unassigned']==1
    assert [r['id'] for r in list_messages(direction='inbound',state='unassigned',user=admin,db=db)['items']]==[msg.id]
    assert list_messages(direction='inbound',user=alice,db=db)['total']==0
    # Historical stale links on unresolved work also do not block legitimate claim.
    msg.assigned_to_user_id=alice.id;db.add(MessageAssignee(message_id=msg.id,user_id=alice.id));db.commit()
    assert mailbox_summary(admin,db)['total_unassigned']==1
    claim(db,bob,req[1],msg.id)
    assert assigned_principals(db,msg)['user_ids']==[bob.id]
    assert mailbox_summary(admin,db)['total_unassigned']==0
    with pytest.raises(HTTPException):replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[])


def test_retired_group_history_not_current_assignment(lab):
    from app.services.assignments import assignment_metadata
    from app.models import MessageGroupAssignee
    db,admin,alice,bob,box,group,msg,req,_=lab
    msg.workflow_state='managed';db.add(MessageGroupAssignee(message_id=msg.id,group_id=group.id));db.commit()
    before=preview('group',group.id,admin,db)
    retire('group',group.id,RetireIn(fingerprint=before['fingerprint'],confirmed=True,choices=[]),req[0],admin,db)
    assert assigned_principals(db,msg)=={'user_ids':[],'group_ids':[]}
    assert assignment_metadata(db,[msg])[msg.id]['assigned_groups']==[]
    assert db.scalar(select(MessageGroupAssignee.id).where(MessageGroupAssignee.message_id==msg.id)) is not None


def test_legacy_pec_reply_full_send_only_and_integrity_fail_closed(lab):
    from email.message import EmailMessage
    from email import policy
    from app.services.reply_leases import original_details
    db,admin,alice,bob,box,group,msg,req,_=lab
    inner=EmailMessage();inner['From']='Original sender <sender@example.org>';inner['To']='box@example.org';inner['Cc']='colleague@example.org';inner['Message-ID']='<inner@example.org>';inner.set_content('Test')
    outer=EmailMessage();outer['From']='Provider <provider@example.org>';outer['To']='box@example.org';outer['Message-ID']='<outer@example.org>';outer.set_content('Transport')
    outer.add_attachment(b'<postacert tipo="posta-certificata"/>',maintype='application',subtype='xml',filename='daticert.xml')
    outer.add_attachment(inner,filename='postacert.eml')
    raw=outer.as_bytes(policy=policy.SMTP)
    msg.raw_path=store_eml(box.id,'native','legacy',raw);msg.eml_sha256=None;msg.rfc_message_id='<outer@example.org>';msg.internet_message_id='<outer@example.org>';box.mode='shared';db.commit()
    reply=acquire(db,admin,req[2],msg.id)
    assert reply['sender']=='sender@example.org' and reply['reference']=='<inner@example.org>' and reply['integrity_verified'] is False
    assert authorize_send(db,box,admin,req[2],['sender@example.org'],['colleague@example.org'],[],None,msg.id,reply['token'])[0]=='<inner@example.org>'
    release(db,admin,req[2],msg.id,reply['token'])
    with pytest.raises(HTTPException) as ex:acquire(db,alice,req[0],msg.id)
    assert ex.value.status_code==409 and 'hash EML storico' in ex.value.detail
    msg.eml_sha256=hashlib.sha256(raw).hexdigest();db.commit()
    assert acquire(db,alice,req[0],msg.id)['integrity_verified'] is True
    msg.eml_sha256='0'*64;db.commit()
    with pytest.raises(HTTPException):acquire(db,admin,req[0],msg.id)
    with pytest.raises(HTTPException):authorize_send(db,box,admin,req[0],['sender@example.org'],[],[],None,msg.id,None)
    msg.eml_sha256=None;msg.raw_path='missing.eml'
    with pytest.raises(HTTPException):original_details(msg,allow_legacy=True)
    # A recognized but malformed transport must not fall back to the provider's address.
    malformed=EmailMessage();malformed['From']='provider@example.org';malformed['Message-ID']='<transport@example.org>';malformed.set_content('Transport');malformed.add_attachment(b'<postacert tipo="posta-certificata"/>',maintype='application',subtype='xml',filename='daticert.xml')
    msg.raw_path=store_eml(box.id,'native','broken',malformed.as_bytes(policy=policy.SMTP))
    with pytest.raises(HTTPException):original_details(msg,allow_legacy=True)
    for index,bad in enumerate([b'From: one@example.org, two@example.org\r\nMessage-ID: <id@example.org>\r\n\r\nBody',b'From: one@example.org\r\nFrom: two@example.org\r\nMessage-ID: <id@example.org>\r\n\r\nBody']):
        msg.raw_path=store_eml(box.id,'native',f'bad-{index}',bad)
        with pytest.raises(HTTPException):original_details(msg,allow_legacy=True)
