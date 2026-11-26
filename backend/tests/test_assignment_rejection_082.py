"""Scoped rejected assignment projection on genuine encrypted audit records."""
from sqlalchemy import select
from app.models import MailboxGrant,GroupMailboxGrant,Message,AuditEvent
from app.routes.messages import list_messages,get_message,reject_assignment,AssignmentRejectionIn,set_assignments
from app.schemas import AssignmentsIn
from app.services.assignments import replace_assignments
from app.services.auditing import audit
from test_collaboration_040 import lab


def row(db,user,msg):
    return next(r for r in list_messages(direction='inbound',user=user,db=db)['items'] if r['id']==msg.id)


def reject(lab,reason='Destinatario errato <test>'):
    db,admin,alice,bob,box,group,msg,req,_=lab
    alice.first_name='Utente';alice.last_name='2'
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    reject_assignment(msg.id,AssignmentRejectionIn(reason=reason),req[0],alice,db)
    return reason


def test_rejection_projection_admin_manager_and_readonly(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    reason=reject(lab)
    expected={'actor':'Utente 2','reason':reason}
    assert row(db,admin,msg)['assignment_rejection']==expected
    assert get_message(msg.id,req[2],admin,db)['assignment_rejection']==expected
    assert 'assignment_rejection' not in row(db,alice,msg)
    assert 'assignment_rejection' not in row(db,bob,msg)
    assert 'assignment_rejection' not in get_message(msg.id,req[1],bob,db)
    g=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==bob.id,MailboxGrant.mailbox_id==box.id));g.can_manage=True;db.commit()
    assert row(db,bob,msg)['assignment_rejection']==expected
    assert get_message(msg.id,req[1],bob,db)['assignment_rejection']==expected
    g.can_manage=False;db.commit()
    assert 'assignment_rejection' not in row(db,bob,msg)
    group_grant=db.scalar(select(GroupMailboxGrant).where(GroupMailboxGrant.group_id==group.id));group_grant.can_manage=True;db.commit()
    assert row(db,bob,msg)['assignment_rejection']==expected
    bob.role='readonly';db.commit()
    # Global readonly cannot be a curator even with a manage grant.
    assert all('assignment_rejection' not in r for r in list_messages(direction='inbound',user=bob,db=db)['items'])
    assert msg.workflow_state=='unmanaged'


def test_assignment_lifecycle_and_legacy_history(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    assert 'assignment_rejection' not in row(db,admin,msg)
    reject(lab,'Prima motivazione')
    audit(db,'message.rule_applied',admin,mailbox_id=box.id,message_id=msg.id,details={'actions':['label']});db.commit()
    assert row(db,admin,msg)['assignment_rejection']['reason']=='Prima motivazione'
    set_assignments(msg.id,AssignmentsIn(user_ids=[alice.id]),req[2],admin,db)
    assert 'assignment_rejection' not in row(db,admin,msg)
    set_assignments(msg.id,AssignmentsIn(user_ids=[]),req[2],admin,db)
    assert 'assignment_rejection' not in row(db,admin,msg)
    reject(lab,'Seconda motivazione')
    assert row(db,admin,msg)['assignment_rejection']['reason']=='Seconda motivazione'
    audit(db,'message.rule_applied',admin,mailbox_id=box.id,message_id=msg.id,details={'actions':['assignment']});db.commit()
    assert 'assignment_rejection' not in row(db,admin,msg)


def test_projection_retention_and_scope(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    reject(lab)
    box.mode='shared';db.commit();assert 'assignment_rejection' not in row(db,admin,msg)
    box.mode='controlled';msg.workflow_state='managed';db.commit();assert 'assignment_rejection' not in row(db,admin,msg)
    msg.workflow_state='unmanaged';db.commit();assert row(db,admin,msg)['assignment_rejection']
    event=db.scalar(select(AuditEvent).where(AuditEvent.action=='message.assignment_rejected'));db.delete(event);db.commit()
    assert 'assignment_rejection' not in row(db,admin,msg)


from datetime import datetime,timedelta,timezone
import pytest
from fastapi import HTTPException
from app.models import MessageReplyLease,PecReceipt,InstallationMode
from app.services.assignments import assigned_principals,rejection_metadata,assignment_metadata
from app.services.reply_leases import metadata as reply_metadata


@pytest.mark.parametrize('principal',['direct','group','legacy'])
def test_replied_unmanaged_can_be_rejected_without_changing_reply(lab,principal):
    db,admin,alice,bob,box,group,msg,req,_=lab
    stamp=datetime.now(timezone.utc)-timedelta(minutes=5)
    if principal=='legacy':msg.assigned_to_user_id=alice.id
    else:replace_assignments(db,box,msg,user_ids=[alice.id] if principal=='direct' else [],group_ids=[group.id] if principal=='group' else [])
    msg.replied_at=stamp
    # Synthetic previously submitted outbound PEC, with an immutable stored digest.
    sent=Message(mailbox_id=box.id,direction='outbound',created_by_id=alice.id,delivery_status='submitted',subject='Synthetic reply',rfc_message_id='<reply-082@example.invalid>',eml_sha256='a'*64)
    db.add(sent);db.commit();before=(msg.replied_at,msg.raw_path,msg.eml_sha256,msg.rfc_message_id,sent.delivery_status,sent.rfc_message_id,sent.eml_sha256)
    assert row(db,alice,msg)['can_reject_assignment'] is True
    assert get_message(msg.id,req[0],alice,db)['can_reject_assignment'] is True
    assert reject_assignment(msg.id,AssignmentRejectionIn(reason='Reopened for another office'),req[0],alice,db)=={'ok':True}
    db.refresh(msg);db.refresh(sent)
    def norm(dt):return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
    after=(norm(msg.replied_at),msg.raw_path,msg.eml_sha256,msg.rfc_message_id,sent.delivery_status,sent.rfc_message_id,sent.eml_sha256)
    assert after==(norm(before[0]),*before[1:])
    assert assigned_principals(db,msg)=={'user_ids':[],'group_ids':[]} and msg.workflow_state=='unmanaged'
    assert row(db,admin,msg)['assignment_rejection']['reason']=='Reopened for another office'
    assert get_message(msg.id,req[2],admin,db)['assignment_rejection']['reason']=='Reopened for another office'
    assert msg.id in [r['id'] for r in list_messages(direction='inbound',state='unassigned',user=admin,db=db)['items']]
    from app.routes.mailboxes import mailbox_summary
    assert mailbox_summary(admin,db)['total_unassigned']==1
    assert 'assignment_rejection' not in row(db,alice,msg)
    # Repeat or unrelated user cannot reject an unassigned PEC.
    with pytest.raises(HTTPException) as e:reject_assignment(msg.id,AssignmentRejectionIn(reason='duplicate'),req[0],alice,db)
    assert e.value.status_code==403;db.rollback()
    assert len(list(db.scalars(select(AuditEvent).where(AuditEvent.action=='message.assignment_rejected'))))==1


@pytest.mark.parametrize('case',['managed','spam','multiple','other_user','readonly','inactive_user','inactive_mailbox','shared','outbound','receipt','active_reply','expired_sending'])
def test_replied_rejection_protection_matrix(lab,case):
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[])
    msg.replied_at=datetime.now(timezone.utc)-timedelta(minutes=10)
    if case in ('managed','spam'):msg.workflow_state=case
    elif case=='multiple':replace_assignments(db,box,msg,user_ids=[alice.id,bob.id],group_ids=[])
    elif case=='other_user':replace_assignments(db,box,msg,user_ids=[bob.id],group_ids=[])
    elif case=='readonly':alice.role='readonly'
    elif case=='inactive_user':alice.active=False
    elif case=='inactive_mailbox':box.active=False
    elif case=='shared':box.mode='shared'
    elif case=='outbound':msg.direction='outbound'
    elif case=='receipt':db.add(PecReceipt(receipt_message_id=msg.id,receipt_type='delivery'))
    elif case in ('active_reply','expired_sending'):
        db.add(MessageReplyLease(message_id=msg.id,session_id=req[0].state.session.id,user_id=alice.id,token_hash='b'*64,expires_at=datetime.now(timezone.utc)+timedelta(seconds=60 if case=='active_reply' else -60),sending=case=='expired_sending'))
    db.commit()
    receipts={msg.id} if case=='receipt' else set();locks=reply_metadata(db,[msg]);before=assigned_principals(db,msg)
    assert msg.id not in rejection_metadata(db,alice,[msg],assignment_metadata(db,[msg]),receipts,locks)
    # Visible rows and detail must agree; invisible cases may correctly yield 403.
    rows=list_messages(direction=msg.direction,user=alice,db=db)['items']
    assert all(not r['can_reject_assignment'] for r in rows if r['id']==msg.id)
    try:detail=get_message(msg.id,req[0],alice,db)
    except HTTPException as e:assert e.status_code==403;db.rollback()
    else:assert not detail['can_reject_assignment']
    with pytest.raises(HTTPException) as e:reject_assignment(msg.id,AssignmentRejectionIn(reason='not permitted'),req[0],alice,db)
    assert e.value.status_code in (403,409);db.rollback()
    assert assigned_principals(db,msg)==before
    assert not db.scalar(select(AuditEvent.id).where(AuditEvent.action=='message.assignment_rejected'))


def test_replied_expired_idle_lease_does_not_prevent_rejection(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[])
    msg.replied_at=datetime.now(timezone.utc)-timedelta(minutes=10)
    db.add(MessageReplyLease(message_id=msg.id,session_id=req[0].state.session.id,user_id=alice.id,token_hash='c'*64,expires_at=datetime.now(timezone.utc)-timedelta(seconds=60),sending=False));db.commit()
    assert row(db,alice,msg)['can_reject_assignment']
    assert get_message(msg.id,req[0],alice,db)['can_reject_assignment']
    assert reject_assignment(msg.id,AssignmentRejectionIn(reason='Expired editor'),req[0],alice,db)['ok']
    assert row(db,admin,msg)['assignment_rejection']['reason']=='Expired editor'
