import hashlib
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
from email import policy
from email.parser import BytesParser
from sqlalchemy import create_engine,select
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Session
from app.database import Base
from app.models import User,Mailbox,Message,AuditEvent,PecReceipt
from app.services.auditing import audit
from app.services.audit_integrity import status
from app.services.search import encode_cursor,cursor_predicate,word_predicate
from app.services.mime import attachments,attachment_bytes
from app.services.rules import expression_matches,validate_expression
from app.services.worker_guard import worker_guard
from app.services.receipt_signature import verify_receipt_trust
from app.routes.messages import list_messages
from app.routes.operations import audit_integrity,operations_health
from app.cli.reconcile_receipts import reconcile_one
import pytest
from unittest.mock import patch

@pytest.fixture
def env():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        admin=User(username='admin',email='admin@example.org',password_hash='x',role='admin')
        other=User(username='other',email='other@example.org',password_hash='x',role='operator')
        box=Mailbox(name='Test',email_address='test@example.org',imap_host='imap.example.org',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
        db.add_all([admin,other,box]);db.commit();yield db,admin,other,box
    engine.dispose()

def test_cursor_acl_and_total(env):
    db,admin,other,box=env;at=datetime.now(timezone.utc)
    for i in range(7):db.add(Message(mailbox_id=box.id,subject=f'Test {i}',received_at=at,body_text='secret'))
    db.commit();seen=[];cursor=None
    for _ in range(4):
        r=list_messages(direction='inbound',limit=2,cursor=cursor,user=admin,db=db);assert r['total']==7
        seen.extend(i['id'] for i in r['items']);cursor=r['next_cursor']
    assert len(set(seen))==7 and cursor is None
    assert list_messages(direction='inbound',cursor=encode_cursor(db.get(Message,seen[0])),user=other,db=db)['total']==0
    with pytest.raises(ValueError):cursor_predicate('not-a-cursor')
    sql=str(select(Message.id).where(word_predicate('contratto 2026')).compile(dialect=postgresql.dialect()))
    assert 'search_tokens' in sql and '@>' in sql and 'contratto' not in sql

def test_audit_seals_and_legacy(env):
    db,admin,_,box=env;row=audit(db,'test.event',admin,mailbox_id=box.id,details={'a':1,'b':True});db.commit();db.expire_all()
    assert status(db.get(AuditEvent,row.id))=='valid'
    legacy=AuditEvent(action='legacy',details={});db.add(legacy);db.commit()
    assert status(legacy)=='legacy_unsealed'
    row.details={'a':2};db.commit();assert status(row)=='mismatch'
    r=audit_integrity(limit=100,user=admin,db=db);assert r['counts']['mismatch']==1 and r['counts']['legacy_unsealed']==1
    assert operations_health(user=admin,db=db)['worker'] is None

def test_rfc822_exact_crlf_and_encoded():
    import base64
    original=b'From: x@example.org\r\nSubject:  folded\r\n\tvalue\r\nX-Test: odd  spacing\r\n\r\nbody\r\n'
    for encoding,payload in [('7bit',original),('base64',base64.b64encode(original))]:
        raw=(b'MIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=xyz\r\n\r\n--xyz\r\nContent-Type: message/rfc822\r\nContent-Disposition: attachment; filename="original.eml"\r\nContent-Transfer-Encoding: '+encoding.encode()+b'\r\n\r\n'+payload+b'\r\n--xyz--\r\n')
        p=attachments(raw)[0];assert attachment_bytes(p)==original
    broken=raw.replace(b'--xyz--',b'--invalid--');p=attachments(broken)[0]
    with pytest.raises(ValueError):attachment_bytes(p)

def test_sender_domain_not_display_name():
    msg=SimpleNamespace(sender='"legit.example" <someone@evil.example>',subject='',body_text='',recipients=['a@target.example'],cc=[],bcc=[])
    node={'type':'condition','field':'sender_domain','operator':'equals','value':'legit.example'}
    assert not expression_matches(validate_expression(node),msg)
    node['value']='evil.example';assert expression_matches(node,msg)
    node['field']='recipient_domain';node['value']='target.example';assert expression_matches(node,msg)

def test_guard_serializes_local_cycles():
    with worker_guard() as first:
        assert first
        with worker_guard() as second:assert not second
    with worker_guard() as third:assert third

def test_trust_disabled_by_default(tmp_path):
    with patch('app.config.get_settings',return_value=SimpleNamespace(pec_trust_bundle='')):
        assert verify_receipt_trust(tmp_path/'no.eml')=='not_configured'

def test_historical_receipt_exact_candidate(env,tmp_path):
    from email.message import EmailMessage
    db,admin,_,box=env
    msg=EmailMessage();msg['X-Riferimento-Message-ID']='<test@example.org>';msg.set_content('receipt')
    msg.add_attachment(b'<postacert tipo="avvenuta-consegna"><dati><msgid>&lt;test@example.org&gt;</msgid><consegna>r@example.org</consegna></dati></postacert>',maintype='application',subtype='xml',filename='daticert.xml')
    raw=msg.as_bytes();path=tmp_path/'receipt.eml';path.write_bytes(raw)
    inbound=Message(mailbox_id=box.id,direction='inbound',raw_path='receipt.eml',eml_sha256=hashlib.sha256(raw).hexdigest());out=Message(mailbox_id=box.id,direction='outbound',internet_message_id='<test@example.org>',recipients=['r@example.org'],cc=[],bcc=[],delivery_status='unknown');db.add_all([inbound,out]);db.flush()
    from app.services.receipts import extract_receipt
    evidence=extract_receipt(raw);assert evidence
    rec=PecReceipt(receipt_message_id=inbound.id,**evidence);db.add(rec);db.commit()
    with patch('app.cli.reconcile_receipts.resolve_eml',return_value=path):
        assert reconcile_one(db,rec)=='candidate' and rec.outbound_message_id is None
        assert reconcile_one(db,rec,True)=='linked' and rec.outbound_message_id==out.id
        assert out.delivery_status=='delivered'
        assert reconcile_one(db,rec,True)=='already_linked'


@pytest.mark.parametrize('encoding',['utf-8','utf-16','utf-16-le','utf-16-be'])
def test_daticert_parser_rejects_dtd_in_every_encoding(encoding):
    from email.message import EmailMessage
    from app.services.mime import parse_daticert_xml, get_display_message
    from app.services.receipts import extract_receipt
    from app.services.receipt_signature import _signed_matches
    valid = '<?xml version="1.0"?><postacert tipo="accettazione"><msgid>test@example.invalid</msgid><consegna>a@example.invalid</consegna></postacert>'
    forbidden = '<?xml version="1.0"?><!DOCTYPE postacert [<!ENTITY x "test@example.invalid">]><postacert tipo="accettazione"><msgid>&x;</msgid><consegna>a@example.invalid</consegna></postacert>'
    for xml, allowed in ((valid,True),(forbidden,False)):
        data=xml.encode(encoding)
        message=EmailMessage()
        message.set_content('Synthetic receipt')
        message.add_attachment(data,maintype='application',subtype='xml',filename='daticert.xml')
        assert (parse_daticert_xml(data) is not None)==allowed
        result=extract_receipt(message.as_bytes())
        assert (result is not None)==allowed
        if allowed:
            assert _signed_matches(result,result)
            assert not _signed_matches(result,{**result,'recipient':None})
            assert not _signed_matches({**result,'original_message_id':None},{**result,'original_message_id':None})
    outer=EmailMessage()
    outer.set_content('Outer')
    transport=forbidden.replace('accettazione','posta-certificata')
    outer.add_attachment(transport.encode(encoding),maintype='application',subtype='xml',filename='daticert.xml')
    inner=EmailMessage();inner.set_content('Inner')
    outer.add_attachment(inner,filename='postacert.eml')
    assert not get_display_message(outer.as_bytes())['is_pec_transport']
