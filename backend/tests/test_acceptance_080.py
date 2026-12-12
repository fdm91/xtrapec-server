"""Synthetic acceptance for explicit historical rules and assignment rejection."""
from datetime import timedelta
import pytest
from fastapi import HTTPException
from sqlalchemy import select,func,text
from test_collaboration_040 import lab
from app.models import AssignmentRule,RuleRun,RuleRunItem,Message,MailboxGrant,AuditEvent,Label,MessageLabel,now
from app.services.rules import apply_inbound_rules
from app.services.assignments import assigned_principals,replace_assignments
from app.services.rule_runs import start,step,confirm,cancel,out
from app.routes.messages import reject_assignment,AssignmentRejectionIn,message_history,statistics,list_messages
from app.routes.workflow import latest_rule_run
from app.services.backup_format import legacy_defaults,SCHEMA,EXCLUDED


def rule(db,box,**kwargs):
    r=AssignmentRule(mailbox_id=box.id,name='Historical test',match_field='subject',match_text='historical',**kwargs)
    db.add(r);db.commit();return r


def run_until(db,job_id,target):
    for _ in range(200):
        step(db,job_id);job=db.get(RuleRun,job_id,populate_existing=True)
        if job.status==target:return job
        assert job.status not in ('failed','cancelled','expired'),job.status
    pytest.fail('job did not reach '+target)


def enable_workflow(db,user,box):
    db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==user.id,MailboxGrant.mailbox_id==box.id)).can_workflow=True
    db.commit()


def test_stop_processing_and_priority(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    label=Label(mailbox_id=box.id,name='Test label',color='#112233');db.add(label);db.commit()
    first=rule(db,box,priority=1,stop_processing=True,state='managed')
    rule(db,box,priority=2,label_id=label.id)
    apply_inbound_rules(db,msg);db.flush()
    assert msg.workflow_state=='managed' and not db.scalar(select(MessageLabel.id))
    db.rollback();first=db.get(AssignmentRule,first.id);first.stop_processing=False;db.commit()
    apply_inbound_rules(db,msg);db.flush();assert db.scalar(select(MessageLabel.id))


def test_reject_single_direct_and_manager_history(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    enable_workflow(db,alice,box);enable_workflow(db,bob,box)
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    assert list_messages(direction='inbound',user=alice,db=db)['items'][0]['can_reject_assignment'] is True
    for actor,reason,status in [(alice,'   ',422),(bob,'not assigned',403)]:
        with pytest.raises(HTTPException) as e:reject_assignment(msg.id,AssignmentRejectionIn(reason=reason),req[0],actor,db)
        assert e.value.status_code==status;db.rollback()
    note='Sensitive synthetic reason 080'
    assert reject_assignment(msg.id,AssignmentRejectionIn(reason=' '+note+' '),req[0],alice,db)=={'ok':True}
    assert assigned_principals(db,msg)=={'user_ids':[],'group_ids':[]} and msg.workflow_state=='unmanaged'
    event=db.scalar(select(AuditEvent).where(AuditEvent.action=='message.assignment_rejected'))
    assert event.details['note']==note and event.details['previous']['user_ids']==[alice.id]
    raw=db.execute(text('SELECT details FROM audit_events WHERE id=:id'),{'id':event.id}).scalar_one();assert note not in str(raw)
    assert message_history(msg.id,user=admin,db=db)['items'][0]['details']['note']==note
    assert 'note' not in message_history(msg.id,user=alice,db=db)['items'][0]['details']
    from app.routes.audit import visible_details
    box.mode='shared';db.commit()
    assert 'note' not in visible_details(db,alice,event) and visible_details(db,admin,event)['note']==note


def test_reject_group_and_multi_assignment_protection(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    enable_workflow(db,alice,box)
    replace_assignments(db,box,msg,user_ids=[alice.id,bob.id],group_ids=[]);db.commit()
    with pytest.raises(HTTPException) as e:reject_assignment(msg.id,AssignmentRejectionIn(reason='multiple'),req[0],alice,db)
    assert e.value.status_code==403;db.rollback()
    assert len(assigned_principals(db,msg)['user_ids'])==2
    replace_assignments(db,box,msg,user_ids=[],group_ids=[group.id]);db.commit()
    assert reject_assignment(msg.id,AssignmentRejectionIn(reason='wrong group'),req[0],alice,db)['ok']
    assert not assigned_principals(db,msg)['group_ids']


def test_historical_preview_counts_confirm_batches_stale(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    r=rule(db,box,state='managed')
    for i in range(58):db.add(Message(mailbox_id=box.id,subject=f'Historical {i}',direction='inbound'))
    protected=Message(mailbox_id=box.id,subject='Historical assigned',direction='inbound',assigned_to_user_id=alice.id)
    db.add_all([protected,Message(mailbox_id=box.id,subject='Historical sent',direction='outbound'),Message(mailbox_id=box.id,subject='Historical handled',direction='inbound',workflow_state='managed'),Message(mailbox_id=box.id,subject='Other',direction='inbound')]);db.commit()
    j=start(db,box,r,admin,False,req[2]);jid=j['id'];assert j['rule_name']==r.name
    with pytest.raises(HTTPException) as e:start(db,box,r,admin,False);assert e.value.status_code==409
    db.rollback()
    job=run_until(db,jid,'ready');assert job.matched==59 and job.changed==0 and job.scanned==62
    assert db.scalar(select(func.count()).select_from(Message).where(Message.workflow_state=='managed'))==1
    with pytest.raises(HTTPException):confirm(db,box.id,jid,admin,58)
    db.rollback()
    with pytest.raises(HTTPException):confirm(db,box.id,jid,alice,59)
    db.rollback()
    msg.workflow_state='spam';db.commit()
    assert confirm(db,box.id,jid,admin,59)['status']=='queued'
    step(db,jid);assert db.get(RuleRun,jid).changed+db.get(RuleRun,jid).skipped==25
    job=run_until(db,jid,'completed');assert (job.changed,job.skipped)==(58,1)
    assert msg.workflow_state=='spam' and protected.workflow_state=='unmanaged'
    assert not db.scalar(select(RuleRunItem.message_id))
    assert latest_rule_run(box.id,admin,db)['changed']==58
    assert db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action=='message.rule_applied'))==58


def test_opt_in_and_cancel_or_changed_rule(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);msg.workflow_state='managed';db.commit()
    r=rule(db,box,assign_user_id=bob.id,state='unmanaged')
    job=run_until(db,start(db,box,r,admin,False)['id'],'completed');assert job.matched==0
    cancel(db,box.id,job.id,admin)
    job=run_until(db,start(db,box,r,admin,True)['id'],'ready');assert job.matched==1
    r.priority+=1;db.commit()
    with pytest.raises(HTTPException) as e:confirm(db,box.id,job.id,admin,1)
    assert e.value.status_code==409;db.rollback();cancel(db,box.id,job.id,admin)
    job=run_until(db,start(db,box,r,admin,True)['id'],'ready');confirm(db,box.id,job.id,admin,1)
    job=run_until(db,job.id,'completed');assert job.changed==1 and assigned_principals(db,msg)['user_ids']==[bob.id] and msg.workflow_state=='unmanaged'


def test_statistics_week_and_legacy_defaults(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    days=statistics(admin,db)['days'];assert len(days)==7 and days[-1]['day']==now().date().isoformat()
    assert SCHEMA=='038_provider_retention' and legacy_defaults('assignment_rules','034_password_change_required')=={'stop_processing':False}
    assert not legacy_defaults('users','034_password_change_required') and {'rule_runs','rule_run_items'}<=EXCLUDED


def test_ldap_saved_connection_mock(lab,monkeypatch):
    pytest.importorskip('ldap3')
    from unittest.mock import MagicMock
    from app.models import LdapConfiguration
    from app.routes.ldap_directory import test_connection
    from app.services import ldap_directory
    db,admin,alice,bob,box,group,msg,req,_=lab
    with pytest.raises(HTTPException):test_connection(req[2],admin,db)
    db.add(LdapConfiguration(id=1,host='ldap.example.org',bind_dn='cn=test',bind_password_encrypted='synthetic'));db.commit()
    conn=MagicMock();conn.bound=True;monkeypatch.setattr(ldap_directory,'connection',lambda c:conn)
    assert test_connection(req[2],admin,db)=={'ok':True};conn.unbind.assert_called_once()
    def bad(c):raise RuntimeError('secret fixture')
    monkeypatch.setattr(ldap_directory,'connection',bad)
    with pytest.raises(HTTPException) as e:test_connection(req[2],admin,db)
    assert e.value.status_code==502 and 'secret fixture' not in e.value.detail


def test_rule_job_rechecks_manager_and_cancellation(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==alice.id,MailboxGrant.mailbox_id==box.id))
    grant.can_manage=True;db.commit()
    r=rule(db,box,state='managed')
    for i in range(30):db.add(Message(mailbox_id=box.id,subject=f'Historical {i}',direction='inbound'))
    db.commit();job=run_until(db,start(db,box,r,alice,False)['id'],'ready')
    assert job.matched==31
    confirm(db,box.id,job.id,alice,31);step(db,job.id)
    assert db.get(RuleRun,job.id).changed==25
    grant.can_manage=False;db.commit();step(db,job.id)
    assert db.get(RuleRun,job.id).status=='failed' and db.get(RuleRun,job.id).changed==25
    assert not db.scalar(select(RuleRunItem.message_id))
    job=run_until(db,start(db,box,r,admin,False)['id'],'ready');assert job.matched==6
    confirm(db,box.id,job.id,admin,6);cancel(db,box.id,job.id,admin)
    assert not step(db,job.id) and db.get(RuleRun,job.id).changed==0


def test_active_reply_prevents_rejection_and_historical_plan(lab):
    from app.services.reply_leases import acquire
    db,admin,alice,bob,box,group,msg,req,_=lab
    enable_workflow(db,alice,box);replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[]);db.commit()
    acquire(db,alice,req[0],msg.id)
    with pytest.raises(HTTPException) as e:reject_assignment(msg.id,AssignmentRejectionIn(reason='in progress'),req[0],alice,db)
    assert e.value.status_code==409;db.rollback()
    r=rule(db,box,state='managed');job=run_until(db,start(db,box,r,admin,True)['id'],'completed')
    assert job.matched==0 and assigned_principals(db,msg)['user_ids']==[alice.id]
