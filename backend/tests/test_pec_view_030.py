"""0.3.0 PEC envelope, search, and recipient state regressions (no external PEC)."""
from email import policy
from email.message import EmailMessage
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import pytest
from app.database import Base, get_db
from app.dependencies import current_user
from app.main import app
from app.models import User, Mailbox, Message, PecReceipt
from app.services.mime import get_display_message, parse_email, attachments, attachment_bytes
from app.services.storage import store_eml


def mail_bundle(*, inline_type='message/rfc822', xml_type='posta-certificata'):
    inner = EmailMessage()
    inner['From'] = 'sender@pec.test'
    inner['To'] = 'recipient@pec.test'
    inner['Subject'] = 'Comunicazione riservata'
    inner.set_content('Contenuto reale della PEC: assemblea condominiale')
    inner.add_attachment(b'%PDF-test', maintype='application', subtype='pdf', filename='verbale.pdf')
    outer = EmailMessage()
    outer['From'] = 'sender@pec.test'
    outer['To'] = 'recipient@pec.test'
    outer['Subject'] = 'POSTA CERTIFICATA: Comunicazione riservata'
    outer.set_content('Il messaggio originale e incluso in allegato')
    outer.add_attachment(f'<postacert tipo="{xml_type}"/>'.encode(), maintype='application', subtype='xml', filename='daticert.xml')
    if inline_type == 'message/rfc822':
        outer.add_attachment(inner)
        part = list(outer.iter_attachments())[-1]
        part.set_param('name', 'postacert.eml')
        part.replace_header('Content-Disposition', 'attachment; filename="postacert.eml"')
    else:
        outer.add_attachment(inner.as_bytes(policy=policy.SMTP), maintype='application', subtype='octet-stream', filename='postacert.eml')
    return outer.as_bytes(policy=policy.SMTP)


@pytest.mark.parametrize('variant', ['message/rfc822', 'application/octet-stream'])
def test_transport_contains_true_body_and_keeps_files(variant):
    raw = mail_bundle(inline_type=variant)
    display = get_display_message(raw)
    assert display['is_pec_transport'] is True
    assert 'assemblea condominiale' in display['body_text']
    assert 'messaggio originale e incluso' not in display['body_text']
    assert display['original_subject'] == 'Comunicazione riservata'
    assert parse_email(raw)['preview'].startswith('Contenuto reale')
    emls = [a for a in attachments(raw) if (a.get_filename() or '') == 'postacert.eml']
    assert len(emls) == 1 and b'Comunicazione riservata' in attachment_bytes(emls[0])
    pdfs = [a for a in attachments(raw) if (a.get_filename() or '') == 'verbale.pdf']
    assert len(pdfs) == 1 and attachment_bytes(pdfs[0]) == b'%PDF-test'


def test_untrusted_forwarded_eml_not_promoted():
    raw = mail_bundle(xml_type='avvenuta-consegna')
    d = get_display_message(raw)
    assert d['is_pec_transport'] is False
    assert 'originale e incluso' in d['body_text']


def test_html_only_body_is_text_not_executable():
    e=EmailMessage();e['From']='x@example.com';e['To']='y@example.com';e['Subject']='HTML'
    e.add_alternative('<p>Leggi questo</p><script>alert(1)</script><p>Documento</p>', subtype='html')
    body=get_display_message(e.as_bytes())['body_text']
    assert 'Leggi questo' in body and 'Documento' in body and 'alert(1)' not in body


@pytest.fixture
def db_env(tmp_path):
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    user=User(username='admin@pec.test',email='admin@pec.test',role='admin',password_hash='stub')
    db.add(user);db.flush()
    box=Mailbox(name='Test',email_address='test@pec.test',imap_host='imap.test',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.test',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
    db.add(box);db.flush()
    app.dependency_overrides[get_db]=lambda: db
    app.dependency_overrides[current_user]=lambda: user
    with patch('app.services.storage.get_settings',return_value=SimpleNamespace(storage_root=str(tmp_path))):
        yield db,user,box
    app.dependency_overrides.clear()
    db.close();engine.dispose()


def test_inbox_hides_system_receipts_and_searches_body(db_env):
    db,user,box=db_env
    normal=Message(mailbox_id=box.id,direction='inbound',sender='ufficio@pec.test',recipients=[],cc=[],bcc=[],subject='Richiesta',body_text='Riunione segreta 2026',preview='Riunione segreta 2026')
    receipt=Message(mailbox_id=box.id,direction='inbound',sender='provider@pec.test',recipients=[],cc=[],bcc=[],subject='CONSEGNA: test',body_text='Riunione segreta 2026')
    sent=Message(mailbox_id=box.id,direction='outbound',sender='test@pec.test',recipients=['x@pec.test'],cc=[],bcc=[],subject='Invio',delivery_status='delivered')
    db.add_all([normal,receipt,sent]);db.flush()
    db.add(PecReceipt(receipt_message_id=receipt.id,receipt_type='avvenuta-consegna',recipient='x@pec.test'))
    db.commit()
    c=TestClient(app)
    assert c.get('/api/v1/messages',params={'direction':'inbound'}).json()['total'] == 1
    assert c.get('/api/v1/messages',params={'direction':'inbound','include_receipts':'true'}).json()['total'] == 2
    response=c.get('/api/v1/messages',params={'direction':'inbound','q':'segreta'})
    assert response.json()['total'] == 1
    assert c.get('/api/v1/messages',params={'direction':'outbound','delivery_status':'delivered'}).json()['total'] == 1
    assert c.get('/api/v1/messages',params={'direction':'outbound','delivery_status':'error'}).json()['total'] == 0
    assert c.get('/api/v1/messages',params={'direction':'outbound','delivery_status':'not-valid'}).status_code == 422


def test_view_embedded_message_has_no_effect_on_stored_raw(db_env, tmp_path):
    db,user,box=db_env
    raw=mail_bundle()
    path=store_eml(box.id,'123',1,raw)
    msg=Message(mailbox_id=box.id,direction='inbound',sender='sender@pec.test',recipients=[],cc=[],bcc=[],subject='POSTA CERTIFICATA',body_text='Il messaggio originale e incluso',raw_path=path)
    db.add(msg);db.commit()
    c=TestClient(app)
    data=c.get('/api/v1/messages/'+msg.id)
    assert data.status_code == 200
    assert data.json()['is_pec_transport'] is True
    assert data.json()['original_subject'] == 'Comunicazione riservata'
    assert 'assemblea' in data.json()['body_text']
    assert c.get('/api/v1/messages/'+msg.id+'/eml').content == raw


def test_message_filters_workflow_date_and_recipient(db_env):
    from app.models import MessageRead
    from datetime import datetime, timezone
    db,user,box=db_env
    date=datetime(2026,11,20,10,30,tzinfo=timezone.utc)
    first=Message(mailbox_id=box.id,direction='inbound',sender='sender@test.it',
                  recipients=['recipient@pec.test'],cc=[],bcc=[],subject='Ottobre',
                  body_text='Ricerca contenuto', received_at=date)
    second=Message(mailbox_id=box.id,direction='inbound',sender='sender@test.it',
                   recipients=['another@pec.test'],cc=[],bcc=[],subject='Dicembre',
                   body_text='Altro testo',received_at=datetime(2026,12,1,10,30,tzinfo=timezone.utc))
    db.add_all([first,second]);db.flush()
    db.add(MessageRead(user_id=user.id,message_id=first.id));db.commit()
    c=TestClient(app)
    api='/api/v1/messages'
    assert c.get(api,params={'direction':'inbound','q':'recipient@pec.test'}).json()['total']==1
    assert c.get(api,params={'direction':'inbound','from_date':'2026-11-20','to_date':'2026-11-20'}).json()['total']==1
    assert c.get(api,params={'direction':'inbound','read_filter':'read'}).status_code==422
    assert c.get(api,params={'direction':'inbound','read_filter':'unread'}).status_code==422
    assert 'is_read' not in c.get(api,params={'direction':'inbound'}).json()['items'][0]
    assert c.get(api,params={'direction':'inbound','read_filter':'wrong'}).status_code==422
    assert c.get(api,params={'direction':'inbound','from_date':'invalid'}).status_code==422


def test_opaque_nested_attachments_downloadable(db_env):
    db,user,box=db_env
    raw=mail_bundle(inline_type='application/octet-stream')
    path=store_eml(box.id,'123',2,raw)
    m=Message(mailbox_id=box.id,direction='inbound',sender='s@pec.test',recipients=[],cc=[],bcc=[],
              subject='PEC',raw_path=path,body_text='X')
    db.add(m);db.commit()
    c=TestClient(app)
    data=c.get(f'/api/v1/messages/{m.id}').json()
    pdf=next(x for x in data['attachments'] if x['filename']=='verbale.pdf')
    assert c.get(f"/api/v1/messages/{m.id}/attachments/{pdf['index']}").content==b'%PDF-test'
    assert c.get(f'/api/v1/messages/{m.id}/eml').content==raw


def test_release_openapi_version_matches_health_metadata():
    from app.config import get_settings
    assert app.version == get_settings().app_version == '1.2.0'
    assert app.openapi()['info']['version'] == app.version
    response = TestClient(app).get('/api/health')
    assert response.status_code == 200, response.text
    assert response.json()['version'] == app.version
