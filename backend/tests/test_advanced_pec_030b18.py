"""Synthetic regression checks; no provider, production DB or network."""
import shutil
import subprocess
from email.message import EmailMessage
from email import policy
from io import BytesIO
from types import SimpleNamespace
from PIL import Image
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from fastapi import HTTPException, Request, Response
from app.database import Base
from app.models import User, Mailbox, Message, MessageRead, OperatorAcknowledgement, PecReceipt
from app.routes.branding import ThemeIn, THEME_PRESETS, _white_contrast, read_theme, save_theme
from app.routes.messages import message_conversation, router as messages_router, list_messages
from app.services.mime import get_display_message, parse_email, attachments, attachment_bytes
from app.services.receipts import extract_receipt, correlate_inbound_receipt, recipient_statuses
from app.services.receipt_signature import verify_receipt_integrity
from app.services.rules import validate_expression, expression_matches
from app.services.threading import identifiers


def message(mid='<one@example.test>', refs=None):
    msg=EmailMessage();msg['Message-ID']=mid;msg['Subject']='Example';msg['From']='a@example.test';msg['To']='b@example.test'
    if refs:msg['References']=refs
    msg.set_content('Test body')
    return msg


def receipt(event='avvenuta-consegna',consegna='b@example.test',ref='<one@example.test>'):
    from xml.sax.saxutils import escape
    e=EmailMessage();e['Subject']='Receipt';e.set_content('Receipt body')
    e.add_attachment(f'<postacert tipo="{event}"><dati><msgid>{escape(ref)}</msgid><destinatari>b@example.test</destinatari><destinatari>c@example.test</destinatari><consegna>{consegna}</consegna></dati></postacert>'.encode(),maintype='application',subtype='xml',filename='daticert.xml')
    return e


@pytest.fixture
def db_env():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine,expire_on_commit=False) as db:
        admin=User(username='admin',email='admin@example.test',password_hash='x',role='admin')
        other=User(username='other',email='other@example.test',password_hash='x',role='admin')
        box=Mailbox(name='Test',email_address='box@example.test',imap_host='imap.test',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.test',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none')
        db.add_all([admin,other,box]);db.commit();yield db,admin,other,box
    engine.dispose()


def request():return Request({'type':'http','method':'PUT','path':'/test','headers':[],'client':('127.0.0.1',1)})


def test_rfc_metadata_and_conversation(db_env):
    db,admin,_,box=db_env
    a=Message(mailbox_id=box.id,**parse_email(message().as_bytes()))
    b=Message(mailbox_id=box.id,**parse_email(message('<two@example.test>','<one@example.test>').as_bytes()))
    c=Message(mailbox_id=box.id,**parse_email(message('<three@example.test>').as_bytes()))
    db.add_all([a,b,c]);db.commit()
    result=message_conversation(a.id,user=admin,db=db)
    assert result['method']=='rfc' and {r['id'] for r in result['items']}=={a.id,b.id}
    assert identifiers('<bad> <a@example.test>')==['<a@example.test>']


def test_acknowledgement_retired_historical_rows_preserved(db_env):
    db,admin,other,box=db_env
    msg=Message(mailbox_id=box.id,workflow_state='unmanaged');db.add(msg);db.flush()
    db.add(MessageRead(user_id=other.id,message_id=msg.id));db.add(OperatorAcknowledgement(user_id=admin.id,message_id=msg.id));db.commit()
    assert not any('personal-read' in r.path for r in messages_router.routes)
    assert len(list(db.scalars(select(OperatorAcknowledgement))))==1
    assert msg.workflow_state=='unmanaged'
    assert db.scalar(select(MessageRead)).user_id==other.id


def test_theme_persistence_and_invalid_contrast(db_env):
    db,admin,_,_=db_env
    assert read_theme(Response(),db)['login_theme']=='system'
    assert all(_white_contrast(c)>=4.5 for palette in THEME_PRESETS.values() for c in palette)
    saved=save_theme(ThemeIn(preset='forest',login_theme='dark'),request(),admin,db)
    assert saved==read_theme(Response(),db) and saved['primary']==THEME_PRESETS['forest'][0]
    with pytest.raises(HTTPException) as exc:save_theme(ThemeIn(preset='custom',primary='#ffffff'),request(),admin,db)
    assert exc.value.status_code==422
    assert read_theme(Response(),db)==saved


def test_cid_and_attachments():
    m=message();m.add_alternative('<p>Body</p><img src="cid:pic"><img src="https://example.test/spy">',subtype='html')
    out=BytesIO();Image.new('RGB',(4,4),'red').save(out,format='PNG')
    m.get_payload()[1].add_related(out.getvalue(),maintype='image',subtype='png',cid='<pic>')
    m.add_attachment(b'original bytes',maintype='application',subtype='octet-stream',filename='file.bin')
    raw=m.as_bytes(policy=policy.SMTP);html=get_display_message(raw,include_html=True)['body_html']
    assert 'data:image/png;base64,' in html and 'https://example.test' not in html
    assert any(attachment_bytes(a)==b'original bytes' for a in attachments(raw))


def test_recipient_correlation_and_conflict(db_env):
    db,_,_,box=db_env
    sent=Message(mailbox_id=box.id,direction='outbound',internet_message_id='<transport@example.test>',rfc_message_id='<one@example.test>',recipients=['b@example.test','c@example.test'],cc=[],bcc=[],delivery_status='submitted');db.add(sent);db.commit()
    assert extract_receipt(receipt(consegna='').as_bytes())['recipient'] is None
    def add(event,recipient):
        msg=Message(mailbox_id=box.id,direction='inbound');db.add(msg);db.flush();assert correlate_inbound_receipt(db,msg,receipt(event,recipient).as_bytes());db.commit()
    add('avvenuta-consegna','b@example.test');assert sent.delivery_status!='delivered'
    add('avvenuta-consegna','c@example.test');assert sent.delivery_status=='delivered'
    add('errore-consegna','b@example.test');assert sent.delivery_status=='delivery_error'
    rows=list(db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id==sent.id)))
    assert recipient_statuses(sent,rows)==[{'recipient':'b@example.test','status':'conflict'},{'recipient':'c@example.test','status':'delivered'}]
    add('avvenuta-consegna','other@example.test')
    assert len(list(db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id==sent.id))))==3


def test_wildcard_recipient_and_legacy_all():
    msg=SimpleNamespace(subject='test',sender='a@example.test',body_text='body',recipients=['b@pec.test'],cc=['c@other.test'],bcc=[])
    expr={'type':'condition','field':'recipient','operator':'wildcard','value':'*@pec.test'}
    assert expression_matches(validate_expression(expr),msg)
    assert not expression_matches(validate_expression({**expr,'field':'all'}),msg)
    assert not expression_matches(validate_expression({**expr,'operator':'not_contains','value':'pec.test'}),msg)


@pytest.mark.skipif(not shutil.which('openssl'),reason='OpenSSL unavailable')
def test_cms_integrity_only_and_tamper(tmp_path):
    key=tmp_path/'key.pem';cert=tmp_path/'cert.pem';raw=tmp_path/'receipt.mime';signed=tmp_path/'signed.eml'
    raw.write_bytes(receipt().as_bytes(policy=policy.SMTP))
    subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=synthetic-test'],check=True,capture_output=True)
    subprocess.run(['openssl','cms','-sign','-in',str(raw),'-signer',str(cert),'-inkey',str(key),'-outform','SMIME','-out',str(signed)],check=True,capture_output=True)
    assert verify_receipt_integrity(signed)=='integrity_valid'
    data=signed.read_bytes();assert b'Receipt body' in data
    signed.write_bytes(data.replace(b'Receipt body',b'Tampered body',1));assert verify_receipt_integrity(signed)=='invalid'
    assert verify_receipt_integrity(raw)=='unsigned'
