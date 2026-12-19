"""Beta.5 tests: state notes, read-only, rollback, batch ACL, receipt exclusion, shared SMTP credentials."""
from unittest.mock import MagicMock
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.models import User, Mailbox, MailboxGrant, Message, PecReceipt, AuditEvent, Label, MessageLabel
from app.routes.messages import set_state, batch_actions, message_history, list_messages
from app.routes.mailboxes import create_mailbox, update_mailbox
from app.routes.workflow import attach_label
from app.schemas import StateIn, BatchActionIn, MailboxIn, MailboxUpdate
from app.security import decrypt_secret

@pytest.fixture
def records():
    engine=create_engine('sqlite+pysqlite://',connect_args={'check_same_thread':False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db=sessionmaker(bind=engine,expire_on_commit=False)()
    operator=User(username='operator',email='operator@example.org',role='operator',active=True,password_hash='x')
    reader=User(username='reader',email='reader@example.org',role='operator',active=True,password_hash='x')
    db.add_all([operator,reader]);db.flush()
    box=Mailbox(name='Test',email_address='test@pec.example.org',imap_host='imap.example.org',imap_username='test',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='test',smtp_password_encrypted='x',mode='shared',initial_sync_policy='none')
    db.add(box);db.flush()
    db.add_all([MailboxGrant(user_id=operator.id,mailbox_id=box.id,can_read=True,can_send=True),MailboxGrant(user_id=reader.id,mailbox_id=box.id,can_read=True,can_send=False,can_manage=False)])
    mails=[Message(mailbox_id=box.id,direction='inbound',sender='a@pec.example.org',recipients=['test@pec.example.org'],subject=f'Message {n}',workflow_state='unmanaged') for n in range(3)]
    db.add_all(mails);db.flush()
    label=Label(mailbox_id=box.id,name='Urgente',color='#247a98');db.add(label)
    db.add(PecReceipt(receipt_message_id=mails[2].id,receipt_type='accettazione'));db.commit()
    request=MagicMock();request.client.host='127.0.0.1'
    try: yield db,operator,reader,box,mails,label,request
    finally:db.close();engine.dispose()

def test_managed_requires_note_and_confirmation(records):
    db,operator,reader,box,mails,label,request=records
    with pytest.raises(HTTPException) as exc:
        set_state(mails[0].id,StateIn(state='managed'),request,operator,db)
    assert exc.value.status_code==422
    assert mails[0].workflow_state=='unmanaged'
    result=set_state(mails[0].id,StateIn(state='managed',confirmed=True,note='Protocollata e verificata'),request,operator,db)
    assert result['workflow_state']=='managed'
    event=db.scalar(select(AuditEvent).where(AuditEvent.message_id==mails[0].id))
    assert event.details['note']=='Protocollata e verificata'
    result=set_state(mails[0].id,StateIn(state='unmanaged'),request,operator,db)
    assert result['workflow_state']=='unmanaged'

def test_reader_cannot_change_status_or_labels(records):
    db,operator,reader,box,mails,label,request=records
    for operation in (lambda:set_state(mails[0].id,StateIn(state='spam'),request,reader,db),
                      lambda:attach_label(mails[0].id,label.id,request,reader,db)):
        with pytest.raises(HTTPException) as exc:operation()
        assert exc.value.status_code==403
    assert mails[0].workflow_state=='unmanaged'
    assert not db.scalars(select(MessageLabel)).all()

def test_receipts_have_no_workflow_state_and_are_not_modifiable(records):
    db,operator,reader,box,mails,label,request=records
    with pytest.raises(HTTPException) as exc:set_state(mails[2].id,StateIn(state='unmanaged'),request,operator,db)
    assert exc.value.status_code==409
    payload=list_messages(direction='inbound',include_receipts=True,user=operator,db=db)
    receipt=next(m for m in payload['items'] if m['id']==mails[2].id)
    assert receipt['workflow_state'] is None and receipt['is_receipt'] is True

def test_batch_is_atomic_on_receipt_and_requires_note(records):
    db,operator,reader,box,mails,label,request=records
    with pytest.raises(HTTPException) as missing:
        batch_actions(BatchActionIn(message_ids=[m.id for m in mails[:2]],action='managed'),request,operator,db)
    assert missing.value.status_code == 422
    assert all(m.workflow_state=='unmanaged' for m in mails)
    with pytest.raises(HTTPException) as blank:
        batch_actions(BatchActionIn(message_ids=[m.id for m in mails[:2]],action='managed',confirmed=True,note='   '),request,operator,db)
    assert blank.value.status_code == 422
    with pytest.raises(HTTPException) as exc:
        batch_actions(BatchActionIn(message_ids=[m.id for m in mails],action='managed',note='Verificata',confirmed=True),request,operator,db)
    assert exc.value.status_code==409
    assert all(m.workflow_state=='unmanaged' for m in mails)
    r=batch_actions(BatchActionIn(message_ids=[m.id for m in mails[:2]],action='managed',note='Verificata',confirmed=True),request,operator,db)
    assert r['updated']==2
    assert all(m.workflow_state=='managed' for m in mails[:2])
    hist=message_history(mails[0].id,user=operator,db=db)
    assert hist['total']>=1 and hist['items'][0]['details']['note']=='Verificata'

def test_batch_no_write_for_reader(records):
    db,operator,reader,box,mails,label,request=records
    with pytest.raises(HTTPException) as exc:
        batch_actions(BatchActionIn(message_ids=[m.id for m in mails[:2]],action='spam'),request,reader,db)
    assert exc.value.status_code==403

def test_batch_labels_for_same_mailbox(records):
    db,operator,reader,box,mails,label,request=records
    payload=BatchActionIn(message_ids=[m.id for m in mails[:2]],action='add_label',label_id=label.id)
    assert batch_actions(payload,request,operator,db)['updated']==2
    assert len(db.scalars(select(MessageLabel)).all())==2

def test_shared_smtp_password_create_and_update(records,monkeypatch):
    monkeypatch.setattr("app.routes.mailboxes._reverify_existing_imap",lambda *args:None)
    db,operator,reader,box,mails,label,request=records
    data=MailboxIn(name='Other',email_address='other@pec.example.org',imap_host='imap.example.org',imap_username='x',imap_password='some-secret',smtp_host='smtp.example.org',smtp_same_credentials=True,initial_sync_policy='none')
    admin=User(username='owner',email='owner@example.org',role='admin',active=True,password_hash='x');db.add(admin);db.flush()
    from app.routes.mailboxes import _issue_discovery
    data.discovery_proof=_issue_discovery(data,admin,[{'remote_name':'INBOX'}])
    response=create_mailbox(data,request,admin,db)
    other=db.get(Mailbox,response['id'])
    assert other.smtp_username=='x' and decrypt_secret(other.smtp_password_encrypted)=='some-secret'
    update_mailbox(other.id,MailboxUpdate(imap_password='another-secret',smtp_same_credentials=True),request,admin,db)
    assert decrypt_secret(other.smtp_password_encrypted)=='another-secret'

def test_shared_label_single_identity_multiple_mailboxes(records):
    from app.schemas import LabelIn
    from app.routes.workflow import create_label,list_labels,attach_label
    from app.models import LabelMailbox
    db,operator,reader,box,mails,existing,request=records
    other=Mailbox(name='Finance',email_address='finance@pec.example.org',imap_host='imap.example.org',imap_username='x',imap_password_encrypted='x',smtp_host='smtp.example.org',smtp_username='x',smtp_password_encrypted='x',initial_sync_policy='none',mode='shared')
    db.add(other);db.flush()
    db.add(MailboxGrant(user_id=operator.id,mailbox_id=other.id,can_read=True,can_manage=True))
    original=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==operator.id,MailboxGrant.mailbox_id==box.id))
    original.can_manage=True
    db.commit()
    new=create_label(box.id,LabelIn(name='Condivisa',color='#abcdef',mailbox_ids=[other.id]),request,operator,db)
    assert new['mailbox_ids']==[box.id,other.id]
    assert len(db.scalars(select(Label).where(Label.name=='Condivisa')).all())==1
    assert len(db.scalars(select(LabelMailbox).where(LabelMailbox.label_id==new['id'])).all())==1
    assert any(label['id']==new['id'] for label in list_labels(other.id,operator,db))
    other_msg=Message(mailbox_id=other.id,direction='inbound',sender='a@pec.example.org',recipients=['finance@pec.example.org'],subject='Finance')
    db.add(other_msg);db.commit()
    assert attach_label(other_msg.id,new['id'],request,operator,db)['ok']
    assert db.scalar(select(MessageLabel).where(MessageLabel.message_id==other_msg.id)) is not None
