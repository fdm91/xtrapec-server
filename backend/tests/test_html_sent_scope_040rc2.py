"""RC2 ACL and MIME regressions; no real mail, provider or production database."""
from email import policy
from email.parser import BytesParser
from contextlib import contextmanager
from sqlalchemy import select
from sqlalchemy.dialects import postgresql
from fastapi import HTTPException
import pytest
from test_collaboration_040 import lab
from app.models import (Message, MessageAssignee, MessageGroupAssignee, GroupMember,
                        GroupMailboxGrant, MailboxGrant, PecReceipt, Notification, MailSignature, Draft)
from app.services.assignments import replace_assignments,assigned_principals
from app.routes.messages import list_messages,permitted, get_message, message_conversation, download_eml, get_receipts, _visibility_query, set_assignments
from app.services.outgoing import send_outbound
from app.services.reply_leases import acquire
from app.services.storage import resolve_eml
from app.schemas import AssignmentsIn, DraftIn
from app.routes.composition import body_preview,BodyPreviewIn
from app.routes.drafts import create_draft, get_draft, update_draft, list_drafts, send_draft


def full_send(db,user,box):
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==user.id,MailboxGrant.mailbox_id==box.id))
    grant.can_reply_only=False;grant.can_send=True;db.commit()


@pytest.fixture
def smtp(monkeypatch):
    messages=[]
    class Server:
        def send_message(self,message,**kwargs):
            messages.append(message.as_bytes());return {}
    @contextmanager
    def connect(_):yield Server()
    monkeypatch.setattr('app.services.connections.smtp_connect',connect)
    return messages


def send(db,box,user,req,**kwargs):
    return send_outbound(db,box,user,req,to=['receiver@example.org'],cc=[],bcc=[],subject='Scope test',body='Hello',**kwargs)


def denied(db,user,msg):
    with pytest.raises(HTTPException) as exc:permitted(db,user,msg)
    assert exc.value.status_code==403


def test_new_sent_audience_and_revocation(lab,smtp):
    db,admin,alice,bob,box,group,msg,req,_=lab
    full_send(db,alice,box)
    sent=db.get(Message,send(db,box,alice,req[0])['id'])
    assert assigned_principals(db,sent)['group_ids']==[group.id]
    assert permitted(db,bob,sent)==box
    assert list_messages(direction='outbound',q='Scope test',user=bob,db=db)['total']==1
    db.delete(db.scalar(select(GroupMember).where(GroupMember.group_id==group.id,GroupMember.user_id==bob.id)));db.commit()
    denied(db,bob,sent)
    assert list_messages(direction='outbound',user=bob,db=db)['total']==0
    assert permitted(db,alice,sent)==box and permitted(db,admin,sent)==box
    assert len(smtp)==1


def test_new_sent_without_groups_and_import_assignments(lab,smtp):
    db,admin,alice,bob,box,group,msg,req,_=lab
    full_send(db,alice,box)
    db.delete(db.scalar(select(GroupMember).where(GroupMember.group_id==group.id,GroupMember.user_id==alice.id)));db.commit()
    sent=db.get(Message,send(db,box,alice,req[0])['id']);assert assigned_principals(db,sent)['group_ids']==[]
    denied(db,bob,sent)
    imported=Message(mailbox_id=box.id,direction='outbound',subject='Imported secret',delivery_status='imported');db.add(imported);db.commit()
    denied(db,alice,imported);denied(db,bob,imported)
    with pytest.raises(HTTPException):set_assignments(imported.id,AssignmentsIn(user_ids=[bob.id]),req[1],bob,db)
    set_assignments(imported.id,AssignmentsIn(user_ids=[bob.id]),req[0],admin,db)
    assert permitted(db,bob,imported)==box;denied(db,alice,imported)
    rows=list_messages(direction='outbound',user=bob,db=db)['items'];assert [r['id'] for r in rows]==[imported.id] and rows[0]['assigned_users'][0]['id']==bob.id
    # Existing total-access behavior is unchanged.
    box.mode='shared';db.commit();assert permitted(db,bob,sent)==box


def test_reply_does_not_expand_to_unrelated_sender_group(lab,smtp):
    db,admin,alice,bob,box,group,original,req,_=lab
    replace_assignments(db,box,original,user_ids=[alice.id],group_ids=[]);db.commit()
    lease=acquire(db,alice,req[0],original.id)
    result=send_outbound(db,box,alice,req[0],to=['sender@example.org'],cc=[],bcc=[],subject='Private reply',body='Secret original',reply_message_id=original.id,reply_token=lease['token'])
    sent=db.get(Message,result['id']);assert assigned_principals(db,sent)['group_ids']==[]
    denied(db,bob,sent)
    assert list_messages(direction='outbound',q='Secret original',user=bob,db=db)['total']==0
    # Same RFC conversation is not an ACL bypass.
    with pytest.raises(HTTPException):message_conversation(sent.id,user=bob,db=db)
    with pytest.raises(HTTPException):get_message(sent.id,req[1],bob,db)
    assert len(smtp)==1


def test_group_reply_only_original_groups(lab,smtp):
    db,admin,alice,bob,box,group,original,req,_=lab
    replace_assignments(db,box,original,user_ids=[],group_ids=[group.id]);db.commit()
    lease=acquire(db,alice,req[0],original.id)
    sent=db.get(Message,send_outbound(db,box,alice,req[0],to=['sender@example.org'],cc=[],bcc=[],subject='Group reply',body='Group data',reply_message_id=original.id,reply_token=lease['token'])['id'])
    assert assigned_principals(db,sent)['group_ids']==[group.id];assert permitted(db,bob,sent)==box
    # Compile the correlated query for PostgreSQL; not actual PG execution.
    sql=str(_visibility_query(db,bob).compile(dialect=postgresql.dialect()))
    assert 'EXISTS' in sql and 'pec_receipts' in sql


def test_receipts_follow_sent_acl_even_with_old_direct_assignment(lab,smtp):
    db,admin,alice,bob,box,group,original,req,_=lab
    sent=Message(mailbox_id=box.id,direction='outbound',created_by_id=alice.id,subject='Secret sent')
    receipt=Message(mailbox_id=box.id,direction='inbound',assigned_to_user_id=bob.id,subject='Receipt containing secret')
    unlinked=Message(mailbox_id=box.id,direction='inbound',assigned_to_user_id=bob.id,subject='Unlinked receipt')
    db.add_all([sent,receipt,unlinked]);db.flush()
    db.add_all([PecReceipt(receipt_message_id=receipt.id,outbound_message_id=sent.id,receipt_type='delivery'),PecReceipt(receipt_message_id=unlinked.id,receipt_type='acceptance')]);db.commit()
    denied(db,bob,sent);denied(db,bob,receipt);denied(db,bob,unlinked)
    assert permitted(db,alice,receipt)==box
    assert not {receipt.id,unlinked.id}&{r['id'] for r in list_messages(direction='inbound',include_receipts=True,user=bob,db=db)['items']}
    with pytest.raises(HTTPException):get_receipts(sent.id,user=bob,db=db)
    from app.routes.notifications import list_notifications,visible
    n=Notification(user_id=bob.id,mailbox_id=box.id,message_id=receipt.id,kind='new_mail',title='Old notification');db.add(n);db.commit()
    assert not visible(db,bob,n) and list_notifications(bob,db)['total']==0
    replace_assignments(db,box,sent,user_ids=[bob.id],group_ids=[]);db.commit();assert permitted(db,bob,receipt)==box
    replace_assignments(db,box,sent,user_ids=[],group_ids=[]);db.commit();denied(db,bob,receipt)


def test_html_preview_mime_and_draft_roundtrip(lab,smtp):
    db,admin,alice,bob,box,group,original,req,_=lab;full_send(db,alice,box)
    sig=MailSignature(user_id=alice.id,name='Office',format='html',body='<b>Signature</b>');db.add(sig);db.commit()
    markup='<p>Hello <strong>world</strong></p><script>bad()</script><img src="https://evil.invalid/track" onerror="bad()"><a href="https://example.org">Link</a>'
    preview=body_preview(BodyPreviewIn(mailbox_id=box.id,body='FAKE TEXT',body_html=markup,signature_id=sig.id),alice,db)
    assert 'world' in preview['body_text'] and 'Signature' in preview['body_text'] and 'FAKE' not in preview['body_text']
    assert '<strong>world</strong>' in preview['body_html'] and 'href=' not in preview['body_html'] and 'bad()' not in preview['body_html'] and 'evil.invalid' not in preview['body_html']
    payload=DraftIn(mailbox_id=box.id,to=['receiver@example.org'],subject='HTML test',body='FAKE TEXT',body_html=markup,signature_id=sig.id)
    result=create_draft(payload,req[0],alice,db);saved=get_draft(result['id'],alice,db)
    assert saved['body_html'] and '<script' not in saved['body_html'] and 'Signature' not in saved['body'] and 'FAKE' not in saved['body']
    # Reopen and send; no duplicated signature and MIME alternatives match.
    delivered=send_draft(result['id'],req[0],alice,db)
    parsed=BytesParser(policy=policy.default).parsebytes(smtp[0]);plain=parsed.get_body(preferencelist=('plain',)).get_content();html=parsed.get_body(preferencelist=('html',)).get_content()
    assert 'world' in plain and plain.count('Signature')==1 and html.count('Signature')==1 and '<strong>world</strong>' in html
    assert 'https://example.org' in html and 'evil.invalid' not in html and '<script' not in html and 'FAKE' not in plain
    sent=db.get(Message,delivered['id']);assert resolve_eml(sent.raw_path).read_bytes()==smtp[0]


def test_forward_draft_does_not_lose_origin_and_remains_private(lab,smtp):
    db,admin,alice,bob,box,group,original,req,_=lab;full_send(db,alice,box)
    replace_assignments(db,box,original,user_ids=[alice.id],group_ids=[]);db.commit()
    payload=DraftIn(mailbox_id=box.id,to=['receiver@example.org'],subject='Forward',body='Quoted private body',forward_message_id=original.id)
    d=create_draft(payload,req[0],alice,db);assert get_draft(d['id'],alice,db)['forward_message_id']==original.id
    with pytest.raises(HTTPException):update_draft(d['id'],payload.model_copy(update={'forward_message_id':None}),req[0],alice,db)
    db.rollback()
    replace_assignments(db,box,original,user_ids=[bob.id],group_ids=[]);db.commit()
    with pytest.raises(HTTPException):get_draft(d['id'],alice,db)
    assert list_drafts(user=alice,db=db,offset=0,limit=25)==[]
    replace_assignments(db,box,original,user_ids=[alice.id],group_ids=[]);db.commit()
    sent=db.get(Message,send_draft(d['id'],req[0],alice,db)['id']);denied(db,bob,sent)


def test_forwarded_receipt_does_not_inherit_stale_assignment(lab,smtp):
    from app.services.assignments import default_sent_assignments
    db,admin,alice,bob,box,group,original,req,_=lab
    receipt=Message(mailbox_id=box.id,direction='inbound',subject='Old receipt')
    sent=Message(mailbox_id=box.id,direction='outbound',created_by_id=alice.id,subject='Private forward')
    db.add_all([receipt,sent]);db.flush()
    db.add_all([PecReceipt(receipt_message_id=receipt.id,receipt_type='delivery'),MessageGroupAssignee(message_id=receipt.id,group_id=group.id)]);db.flush()
    default_sent_assignments(db,box,sent,alice,forward_message_id=receipt.id)
    assert assigned_principals(db,sent)['group_ids']==[]
    denied(db,bob,sent)



def test_partial_smtp_submission_reports_refused_count(lab, monkeypatch):
    db,admin,alice,bob,box,group,original,req,_=lab
    full_send(db,alice,box)
    sent_messages=[]
    class Server:
        def send_message(self, message, **kwargs):
            sent_messages.append(message.as_bytes())
            return {'refused@example.org': (550, b'Rejected')}
    @contextmanager
    def connect(_):
        yield Server()
    monkeypatch.setattr('app.services.connections.smtp_connect', connect)
    result=send_outbound(db,box,alice,req[0],to=['receiver@example.org','refused@example.org'],
                         cc=[],bcc=[],subject='Partial',body='Synthetic')
    assert result['smtp_refused_count']==1
    assert result['delivery_status']=='partial'
    assert len(sent_messages)==1


def test_draft_mutation_rejects_stale_revision(lab, smtp):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import update
    from app.routes.drafts import _lock_draft_for_mutation
    db,admin,alice,bob,box,group,original,req,_=lab
    full_send(db,alice,box)
    data=DraftIn(mailbox_id=box.id,to=['receiver@example.org'],subject='Old',body='Original')
    saved=create_draft(data,req[0],alice,db)
    stale=db.get(Draft,saved['id'])
    assert stale.subject=='Old'
    # Simulate a committed change not refreshed into this identity map.
    db.execute(update(Draft).where(Draft.id==stale.id).values(
        subject='New',updated_at=datetime.now(timezone.utc)+timedelta(seconds=1)
    ).execution_options(synchronize_session=False))
    db.commit()
    with pytest.raises(HTTPException) as exc:
        _lock_draft_for_mutation(db,stale,alice)
    assert exc.value.status_code==409
    assert not smtp
    db.rollback()
    assert db.get(Draft,saved['id']).subject=='New'
    assert db.get(Draft,saved['id']).status=='draft'


@pytest.mark.parametrize('operation', ['reply', 'reply_all', 'forward'])
@pytest.mark.parametrize('outcome', ['submitted', 'partial', 'failed', 'unconfirmed'])
def test_origin_send_audit(lab,monkeypatch,operation,outcome):
    from smtplib import SMTPRecipientsRefused
    from app.models import AuditEvent
    db,admin,alice,bob,box,group,original,req,_=lab
    full_send(db,alice,box)
    replace_assignments(db,box,original,user_ids=[alice.id],group_ids=[]);db.commit()
    class Server:
        def send_message(self, message, **kwargs):
            if outcome == 'unconfirmed':
                raise OSError('synthetic')
            if outcome == 'failed':
                raise SMTPRecipientsRefused({recipient: (550, b'Rejected') for recipient in kwargs['to_addrs']})
            return {'refused@example.org':(550,b'Rejected')} if outcome=='partial' else {}
    @contextmanager
    def connect(_):yield Server()
    monkeypatch.setattr('app.services.connections.smtp_connect',connect)
    if operation in ('reply', 'reply_all'):
        lease=acquire(db,alice,req[0],original.id)
        origin = {'reply_message_id': original.id, 'reply_token': lease['token'], 'reply_mode': operation}
    else:origin={'forward_message_id':original.id}
    def execute():
        return send_outbound(db,box,alice,req[0],to=['sender@example.org','refused@example.org'],
                             cc=[],bcc=[],subject='Synthetic',body='Synthetic',**origin)
    if outcome in ('failed', 'unconfirmed'):
        with pytest.raises(HTTPException) as exc:
            execute()
        assert exc.value.status_code == 502
        sent_id = exc.value.detail['message_id']
    else:
        sent_id = execute()['id']
    events=list(db.scalars(select(AuditEvent).where(AuditEvent.message_id==original.id,
        AuditEvent.action.like(f'message.{operation}_%'))))
    relevant=[e for e in events if e.action in {f'message.{operation}_started',f'message.{operation}_{outcome}'}]
    assert len(relevant)==2
    assert {e.action for e in relevant}=={f'message.{operation}_started',f'message.{operation}_{outcome}'}
    assert all(e.actor_user_id==alice.id and e.mailbox_id==box.id for e in relevant)
    assert all('recipient' not in e.details and 'body' not in e.details for e in relevant)
    outbound_event = db.scalar(select(AuditEvent).where(AuditEvent.message_id == sent_id,
                                                     AuditEvent.action == 'message.send_started'))
    assert outbound_event is not None
    assert {event.details['operation_id'] for event in relevant} == {outbound_event.details['operation_id']}
    assert outbound_event.details['operation_id']


def test_reply_to_sent_message_uses_original_recipients(lab, smtp):
    db, admin, alice, bob, box, group, original, req, _ = lab
    full_send(db, alice, box)
    sent = send_outbound(db, box, alice, req[0], to=['recipient@example.org'],
                         cc=['copy@example.org'], bcc=[], subject='Sent original', body='Synthetic')
    with pytest.raises(HTTPException):
        acquire(db, bob, req[1], sent['id'])
    lease = acquire(db, alice, req[0], sent['id'])
    assert lease['sender'] == 'recipient@example.org'
    reply = send_outbound(db, box, alice, req[0], to=[lease['sender']],
                          cc=['copy@example.org'], bcc=[], subject='Reply to sent', body='Synthetic',
                          reply_message_id=sent['id'], reply_token=lease['token'], reply_mode='reply_all')
    assert reply['reply_message_id'] == sent['id']
    assert len(smtp) == 2
