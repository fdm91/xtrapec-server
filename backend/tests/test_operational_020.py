"""v0.2.0 smoke/regressions: no real PEC, no secrets, no SMTP network."""
import base64
from datetime import datetime, timedelta, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from types import SimpleNamespace
from unittest.mock import patch
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from fastapi.testclient import TestClient
from app.database import Base, get_db
from app.dependencies import current_user, need_mailbox
from app.main import app
from app.models import (ApiToken, AssignmentRule, AuditEvent, Contact, Draft, Label, Mailbox,
                        MailboxGrant, Message, MessageLabel, PecReceipt, User)
from app.schemas import AttachmentIn, RuleIn
from app.routes.audit import allowed_query, safe_csv
from app.services.outgoing import decode_attachment, build_message, safe_filename
from app.services.rules import rule_matches, apply_inbound_rules
from app.services.receipts import correlate_inbound_receipt, extract_receipt
from app.security import random_token, token_hash


@pytest.fixture
def env(tmp_path):
    engine = create_engine('sqlite+pysqlite://', connect_args={'check_same_thread': False},
                           poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    db = factory()
    admin = User(username='admin@pec.test', email='admin@pec.test', first_name='Admin', role='admin',
                 password_hash='stub')
    guest = User(username='guest', email='guest@example.net', first_name='Operator', role='operator',
                 password_hash='stub')
    db.add_all([admin, guest]); db.flush()
    box = Mailbox(name='Test PEC', email_address='test@pec.test',
                  imap_host='imap.test', imap_username='u', imap_password_encrypted='x',
                  smtp_host='smtp.test', smtp_username='u', smtp_password_encrypted='x',
                  initial_sync_policy='none', mode='controlled')
    db.add(box); db.flush()
    db.add(MailboxGrant(user_id=guest.id, mailbox_id=box.id, can_read=True))
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[current_user] = lambda: admin
    with patch('app.services.storage.get_settings', return_value=SimpleNamespace(storage_root=str(tmp_path))):
        yield db, admin, guest, box, tmp_path
    app.dependency_overrides.clear()
    db.close(); engine.dispose()


def mail(sender='s@example.org', mid='<test-id@example.org>', recipient='d@pec.test'):
    obj=EmailMessage()
    obj['From']=sender;obj['To']=recipient;obj['Subject']='Test';obj['Message-ID']=mid
    obj.set_content('test body')
    return obj


def receipt_eml(original='<sent123@pec.test>', event='accettazione', recipient='other@pec.test',
                *, valid_xml=True):
    obj=mail(mid='<receipt@pec.test>')
    obj['X-Riferimento-Message-ID']=original
    if valid_xml:
        from xml.sax.saxutils import escape
        xml_original = escape(original)
        xml=(f'<?xml version="1.0" encoding="utf-8"?><postacert tipo="{event}">'
             f'<dati><destinatari>{recipient}</destinatari><msgid>{xml_original}</msgid></dati></postacert>')
        obj.add_attachment(xml.encode(), maintype='application', subtype='xml', filename='daticert.xml')
    return obj.as_bytes()


def test_forwarded_header_not_sufficient_to_fake_pec_receipt():
    assert extract_receipt(receipt_eml(valid_xml=False)) is None
    assert extract_receipt(receipt_eml())['receipt_type'] == 'accettazione'
    forged = mail(mid='<forged@example.com>')
    forged['X-Riferimento-Message-ID'] = '<ref@example.com>'
    forged.add_attachment(b'<!DOCTYPE postacert [<!ENTITY x "bad">]><postacert tipo="accettazione"/>',
                          maintype='application', subtype='xml', filename='daticert.xml')
    assert extract_receipt(forged.as_bytes()) is None


def test_recipients_must_all_have_delivery_receipts(env):
    db, admin, guest, box, root = env
    outgoing = Message(mailbox_id=box.id, direction='outbound', sender=box.email_address,
                       recipients=['a@pec.test', 'b@pec.test'], cc=[], bcc=[],
                       subject='Avviso', internet_message_id='<sent123@pec.test>', delivery_status='submitted')
    db.add(outgoing);db.flush()
    for index, (kind, recipient) in enumerate([('accettazione','a@pec.test'),
                                                ('avvenuta-consegna','a@pec.test'),
                                                ('avvenuta-consegna','b@pec.test')]):
        incoming=Message(mailbox_id=box.id,direction='inbound',sender='posta-certificata@test',
                         recipients=[],cc=[],bcc=[],subject=f'Receipt {index}')
        db.add(incoming);db.flush()
        assert correlate_inbound_receipt(db,incoming,receipt_eml(event=kind,recipient=recipient))
        db.flush()
        assert outgoing.delivery_status == ['accepted','accepted','delivered'][index]
    assert db.query(PecReceipt).count() == 3


def test_unmatched_receipt_remains_unlinked(env):
    db,admin,guest,box,root = env
    incoming=Message(mailbox_id=box.id,direction='inbound',sender='no',recipients=[],cc=[],bcc=[],subject='Receipt')
    db.add(incoming);db.flush()
    assert correlate_inbound_receipt(db,incoming,receipt_eml('<unmatched@pec.test>'))
    assert db.scalar(select(PecReceipt)).outbound_message_id is None
    assert not correlate_inbound_receipt(db,incoming,receipt_eml('<unmatched@pec.test>'))


def test_rule_first_priority_wins_and_labels_accumulate(env):
    db,admin,guest,box,root = env
    label=Label(mailbox_id=box.id,name='Contabilita',color='#247a98');db.add(label);db.flush()
    r1=AssignmentRule(mailbox_id=box.id,name='subject',active=True,priority=1,
                      match_field='subject',match_text='FATTURA',assign_user_id=guest.id,
                      state='managed',label_id=label.id)
    r2=AssignmentRule(mailbox_id=box.id,name='body',active=True,priority=2,
                      match_field='all',match_text='fattura',state='spam')
    db.add_all([r1,r2]);db.flush()
    msg=Message(mailbox_id=box.id,direction='inbound',sender='x',recipients=[],cc=[],bcc=[],
                subject='Fattura servizio',body_text='',workflow_state='unmanaged')
    db.add(msg);db.flush()
    assert rule_matches(r1,msg)
    assert apply_inbound_rules(db,msg)
    assert msg.workflow_state == 'managed' and msg.assigned_to_user_id == guest.id
    assert db.query(MessageLabel).count() == 1
    assert db.query(AuditEvent).filter_by(action='message.rule_applied').count() == 1


def test_validation_rejects_rule_without_effect():
    with pytest.raises(ValueError):
        RuleIn(name='No action',match_field='all',match_text='test')


def test_outgoing_message_preserves_bcc_only_in_envelope():
    msg=build_message('from@pec.test',['to@pec.test'],['copy@pec.test'],'Titolo','Corpo',
                      '<previous@pec.test>', [('f.txt','text/plain',b'Hello')])
    raw=msg.as_bytes()
    parsed=BytesParser(policy=policy.default).parsebytes(raw)
    assert parsed['In-Reply-To'] == '<previous@pec.test>'
    assert parsed['Bcc'] is None
    assert len(list(parsed.iter_attachments())) == 1


def test_attachment_validation_and_traversal():
    assert safe_filename('../../foo.txt') == 'foo.txt'
    a=AttachmentIn(filename='file.txt',content_base64=base64.b64encode(b'body').decode())
    assert decode_attachment(a)[2] == b'body'
    with pytest.raises(Exception):
        decode_attachment(AttachmentIn(filename='test',content_base64='!!!!'))


def test_csv_formula_injection_guard():
    assert safe_csv('=2+2').startswith("'")
    assert safe_csv('@SUM(1)').startswith("'")
    assert safe_csv('ordinary') == 'ordinary'


def test_controlled_audit_only_manager_and_admin(env):
    db, admin, guest, box, root = env
    event = AuditEvent(action='message.read', actor_username='system', mailbox_id=box.id)
    db.add(event);db.flush()
    assert len(list(db.scalars(allowed_query(admin)))) == 1
    assert len(list(db.scalars(allowed_query(guest)))) == 0


def test_contact_and_draft_endpoints(env):
    db,admin,guest,box,tmp_path=env
    client = TestClient(app)
    response=client.post('/api/v1/contacts',json={'name':'Esempio','email':'info@example.com'})
    assert response.status_code == 201, response.text
    assert len(client.get('/api/v1/contacts').json()) == 1
    draft=client.post('/api/v1/drafts',json={'mailbox_id':box.id,'to':['a@example.com'],'subject':'Draft','body':'Content'})
    assert draft.status_code == 201,draft.text
    draft_id=draft.json()['id']
    attached=client.post(f'/api/v1/drafts/{draft_id}/attachments', json={
        'filename':'attachment.txt','content_type':'text/plain','content_base64':base64.b64encode(b'a'*99).decode()})
    assert attached.status_code == 201,attached.text
    listed=client.get('/api/v1/drafts').json()
    assert len(listed)==1 and len(listed[0]['attachments'])==1
    forbidden=client.delete('/api/v1/drafts/not-existing')
    assert forbidden.status_code==404


def test_integration_bearer_restriction(env):
    db,admin,guest,box,tmp_path=env
    secret='mp_'+random_token()
    token=ApiToken(label='Test integration',token_hash=token_hash(secret),
                   mailbox_ids=[box.id],scopes=['read'],created_by_id=admin.id,
                   expires_at=datetime.now(timezone.utc)+timedelta(days=1))
    db.add(token);db.commit()
    client = TestClient(app)
    unauthorized=client.get('/api/v1/external/mailboxes')
    assert unauthorized.status_code == 401
    allowed=client.get('/api/v1/external/mailboxes',headers={'Authorization':'Bearer '+secret})
    assert allowed.status_code==200 and allowed.json()[0]['id']==box.id
    denied=client.post('/api/v1/external/send',headers={'Authorization':'Bearer '+secret},json={
        'mailbox_id':box.id,'to':['someone@example.com'],'subject':'Hi','body':'Hello'})
    assert denied.status_code==403


def test_scoped_token_cannot_access_another_mailbox(env):
    db,admin,guest,box,tmp_path=env
    secret='mp_'+random_token()
    other=Mailbox(name='Other',email_address='other@pec.test',imap_host='imap.test',imap_username='test',
                  imap_password_encrypted='x',smtp_host='smtp.test',smtp_username='test',
                  smtp_password_encrypted='x',initial_sync_policy='none')
    db.add(other)
    db.add(ApiToken(label='Scoped',token_hash=token_hash(secret),mailbox_ids=[box.id],scopes=['read','download'],
                    created_by_id=admin.id,expires_at=datetime.now(timezone.utc)+timedelta(days=3)))
    db.commit()
    client = TestClient(app)
    result=client.get(f'/api/v1/external/messages?mailbox_id={other.id}',headers={'Authorization':'Bearer '+secret})
    assert result.status_code==403


def test_api_send_persists_eml_and_audit_without_bcc_header(env):
    db, admin, guest, box, tmp_path = env
    sent = []
    class SMTP:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def send_message(self, mime, **kwargs):
            sent.append((mime, kwargs))
            return {}
    payload = {'mailbox_id': box.id, 'to': ['one@example.com'], 'cc': [], 'bcc': ['blind@example.com'],
               'subject': 'Invio testato', 'body': 'Contenuto', 'attachments': [{
                   'filename':'example.txt','content_type':'text/plain',
                   'content_base64':base64.b64encode(b'paper trail').decode('ascii')}]}
    with patch('app.services.connections.smtp_connect', return_value=SMTP()):
        resp = TestClient(app).post('/api/v1/messages/send', json=payload)
    assert resp.status_code == 201, resp.text
    assert resp.json()['delivery_status'] == 'submitted'
    assert len(sent)==1
    assert 'blind@example.com' in sent[0][1]['to_addrs']
    assert sent[0][0]['Bcc'] is None
    saved=db.get(Message,resp.json()['id'])
    assert saved.raw_path and saved.delivery_status=='submitted'
    assert db.query(AuditEvent).filter_by(action='message.smtp_submitted').count()==1


def test_ambiguous_smtp_failure_never_retries_or_claims_delivery(env):
    db, admin, guest, box, tmp_path = env
    calls=[]
    class SMTP:
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def send_message(self, mime, **kwargs):
            calls.append('attempted')
            raise TimeoutError('network EOF after message may have been accepted')
    payload = {'mailbox_id': box.id, 'to': ['one@example.com'], 'cc': [], 'bcc': [],
               'subject': 'No retries', 'body': 'Body'}
    with patch('app.services.connections.smtp_connect', return_value=SMTP()):
        response=TestClient(app).post('/api/v1/messages/send',json=payload)
    assert response.status_code == 502
    assert len(calls)==1
    saved=db.scalar(select(Message).where(Message.direction == 'outbound'))
    assert saved is not None and saved.delivery_status=='unknown'
    assert db.query(AuditEvent).filter_by(action='message.smtp_unconfirmed').count()==1


def test_manager_cannot_assign_to_send_only_user(env):
    db,admin,guest,box,tmp_path=env
    msg=Message(mailbox_id=box.id, direction='inbound', sender='incoming@example.com',
                recipients=[box.email_address],cc=[],bcc=[],subject='Review')
    db.add(msg)
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==guest.id,
                                                MailboxGrant.mailbox_id==box.id))
    grant.can_read=False
    grant.can_send=True
    db.commit()
    resp=TestClient(app).patch(f'/api/v1/messages/{msg.id}/assign',json={'user_id':guest.id})
    assert resp.status_code == 400
    db.refresh(msg)
    assert msg.assigned_to_user_id is None


def test_smtp_post_acceptance_database_error_preserves_attempt(env):
    db,admin,guest,box,tmp_path=env
    from sqlalchemy.exc import OperationalError
    calls=[]
    class SMTP:
        def __enter__(self):return self
        def __exit__(self,*_):return False
        def send_message(self,*a,**kw):calls.append(1);return {}
    payload={'mailbox_id':box.id,'to':['one@example.com'],'cc':[],'bcc':[],'subject':'Synthetic','body':'Body'}
    from app.services import receipts
    real=receipts.recalc_delivery
    count=[0]
    def fail_once(*args):
        count[0]+=1
        if count[0]==1:raise OperationalError('synthetic',{},Exception('synthetic'))
        return real(*args)
    with patch('app.services.connections.smtp_connect',return_value=SMTP()),patch('app.services.receipts.recalc_delivery',side_effect=fail_once):
        resp=TestClient(app).post('/api/v1/messages/send',json=payload)
    assert resp.status_code==502,resp.text
    saved=db.scalar(select(Message).where(Message.direction=='outbound'))
    assert saved.delivery_status=='unknown' and saved.raw_path and saved.id==resp.json()['detail']['message_id']
    assert calls==[1]
