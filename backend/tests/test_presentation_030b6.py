"""Beta.6: MIME HTML safety, conversation scope, audit set filters, one-message batch.

All DB fixtures here are synthetic: no connection to the owner's live mailboxes.
"""
from email.message import EmailMessage
from email import policy
from unittest.mock import MagicMock
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import User, Mailbox, MailboxGrant, Message, AuditEvent, Label
from app.services.html_preview import sanitize_html
from app.services.mime import get_display_message
from app.routes.messages import message_conversation, batch_actions
from app.routes.audit import allowed_query
from app.routes.mailboxes import get_user_grant
from app.schemas import BatchActionIn
from fastapi import HTTPException

@pytest.fixture
def db_case():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    a=User(username='admin',email='admin@example.test',role='admin',password_hash='x')
    u=User(username='worker',email='worker@example.test',role='operator',password_hash='x')
    db.add_all([a,u]);db.flush()
    b1=Mailbox(name='A',email_address='a@pec.test',imap_host='imap.test',imap_username='a',imap_password_encrypted='x',smtp_host='smtp.test',smtp_username='a',smtp_password_encrypted='x',initial_sync_policy='none',mode='shared')
    b2=Mailbox(name='B',email_address='b@pec.test',imap_host='imap.test',imap_username='b',imap_password_encrypted='x',smtp_host='smtp.test',smtp_username='b',smtp_password_encrypted='x',initial_sync_policy='none',mode='shared')
    db.add_all([b1,b2]);db.flush()
    db.add(MailboxGrant(user_id=u.id,mailbox_id=b1.id,can_read=True,can_send=True))
    m1=Message(mailbox_id=b1.id,direction='inbound',sender='sender@example.test',recipients=['a@pec.test'],subject='POSTA CERTIFICATA: Re: Richiesta documenti',workflow_state='unmanaged')
    m2=Message(mailbox_id=b1.id,direction='outbound',sender='a@pec.test',recipients=['sender@example.test'],subject='Re: Richiesta documenti',workflow_state='unmanaged')
    m3=Message(mailbox_id=b2.id,direction='inbound',sender='sender@example.test',recipients=['b@pec.test'],subject='Richiesta documenti',workflow_state='unmanaged')
    db.add_all([m1,m2,m3]);db.flush()
    for message in [m1,m2,m3]:
        db.add(AuditEvent(action='message.read',actor_user_id=a.id,actor_username='admin',mailbox_id=message.mailbox_id,message_id=message.id,details={}))
    db.commit()
    req=MagicMock();req.client.host='127.0.0.1'
    try:yield db,a,u,b1,b2,m1,m2,m3,req
    finally:db.close();engine.dispose()

def test_html_preview_preserves_safe_layout_and_blocks_active_content():
    text='''<h1 style="color:#0055aa;font-size:22px">PEC</h1>
       <table cellpadding="3" style="background-color:#eeeeee"><tr><td>
       <a href="https://example.test/confirm" style="background-color:#2277ff;color:#fff;padding:10px 20px" onclick="alert(1)">Conferma</a>
       </td></tr></table><script>alert('stolen')</script><img src="https://track.invalid/beacon">
       <form action="https://attack.invalid"><input name="secret"/></form>
       <div style="background-image:url(https://track.invalid/beacon)">Fondo</div>'''
    result=sanitize_html(text)
    assert '<table' in result and 'background-color:#eeeeee' in result and '>Conferma</a>' in result
    assert 'noopener noreferrer' in result and 'target="_blank"' in result
    for forbidden in ('<script', '<form', '<input', 'track.invalid','onclick', 'alert(1)','background-image'):
        assert forbidden not in result

def test_html_mime_readable_without_changing_original():
    msg=EmailMessage()
    msg['From']='sender@example.test';msg['To']='recipient@example.test';msg['Subject']='HTML'
    msg.set_content('Testo alternativo')
    msg.add_alternative('<h2 style="color:#0055aa">Titolo</h2><p>Corpo <a href="https://example.test">link</a></p>',subtype='html')
    raw=msg.as_bytes(policy=policy.SMTP)
    display=get_display_message(raw,include_html=True)
    assert display['body_text'].strip()=='Testo alternativo'
    assert '<h2 style="color:#0055aa">Titolo</h2>' in display['body_html']
    assert msg.as_bytes(policy=policy.SMTP)==raw

def test_conversation_combines_inbound_and_outbound_without_cross_mailbox_leak(db_case):
    db,admin,user,box,other,m1,m2,m3,req=db_case
    found=message_conversation(m1.id,limit=100,offset=0,user=user,db=db)
    assert found['total']==2
    assert {m['id'] for m in found['items']}=={m1.id,m2.id}
    with pytest.raises(HTTPException) as error:
        message_conversation(m3.id,limit=100,offset=0,user=user,db=db)
    assert error.value.status_code==403

def test_single_message_batch_and_mandatory_note(db_case):
    db,admin,user,box,other,m1,m2,m3,req=db_case
    assert batch_actions(BatchActionIn(message_ids=[m1.id],action='managed',confirmed=True,note='Gestita nel portale'),req,user,db)['updated']==1
    assert m1.workflow_state=='managed'
    with pytest.raises(HTTPException) as missing:
        batch_actions(BatchActionIn(message_ids=[m1.id], action='managed'), req, user, db)
    assert missing.value.status_code == 422
    with pytest.raises(HTTPException) as blank:
        batch_actions(BatchActionIn(message_ids=[m1.id], action='managed', confirmed=True, note='  '), req, user, db)
    assert blank.value.status_code == 422
    with pytest.raises(HTTPException) as outbound:
        batch_actions(BatchActionIn(message_ids=[m2.id], action='managed', confirmed=True, note='Test'), req, user, db)
    assert outbound.value.status_code == 409
    assert m1.workflow_state == 'managed'
    assert batch_actions(BatchActionIn(message_ids=[m1.id],action='unmanaged'),req,user,db)['updated']==1
    assert m1.workflow_state=='unmanaged'

def test_audit_multibox_filter_respects_current_principal_scope(db_case):
    db,admin,user,box,other,m1,m2,m3,req=db_case
    admin_audit=list(db.scalars(allowed_query(admin,mailbox_ids=[box.id,other.id])))
    assert len(admin_audit)==3
    worker_audit=list(db.scalars(allowed_query(user,mailbox_ids=[box.id,other.id])))
    assert len(worker_audit)==2
    assert all(ev.mailbox_id==box.id for ev in worker_audit)
    assert not list(db.scalars(allowed_query(admin,mailbox_ids=[])))
    with pytest.raises(HTTPException):allowed_query(admin,mailbox_ids=[box.id]*101)

def test_direct_grant_lookup_not_limited_to_first_page(db_case):
    db,admin,user,box,other,m1,m2,m3,req=db_case
    grant=get_user_grant(box.id,user.id,user=admin,db=db)
    assert grant['can_read'] is True
    assert get_user_grant(other.id,user.id,user=admin,db=db)['granted'] is False
