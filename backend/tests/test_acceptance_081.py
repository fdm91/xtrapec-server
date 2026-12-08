"""Regression tests for the actual historical rule worker and XLSX report."""
import asyncio
from io import BytesIO
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from sqlalchemy import select,func
from openpyxl import load_workbook
from test_collaboration_040 import lab
from test_acceptance_080 import rule,run_until
from app.models import RuleRun,RuleRunItem,RuleRunResult,Message,MailboxGrant,AuditEvent
from app.services.rule_runs import start,step,confirm,cancel,worker_once,out
from app.services.assignments import replace_assignments,assigned_principals
from app.services.rules import validate_expression,expression_matches
from app.routes.messages import list_messages,reject_assignment,AssignmentRejectionIn
from app.routes.workflow import rule_run_report
from app.services.backup_format import legacy_defaults,SCHEMA,EXCLUDED


def test_zero_impact_completes_and_next_preview_available(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    r=rule(db,box,state='managed');msg.workflow_state='managed';db.commit()
    j=start(db,box,r,admin,False);assert j['total']==1
    job=run_until(db,j['id'],'completed');assert job.scanned==1 and job.matched==0 and job.changed==0 and job.confirmed_at is None
    assert not out(job)['report_available'] and not db.scalar(select(RuleRunItem.message_id))
    assert not db.scalar(select(AuditEvent.id).where(AuditEvent.action=='message.rule_applied'))
    j2=start(db,box,r,admin,False);assert j2['id']!=j['id']
    job2=db.get(RuleRun,j2['id']);job2.status='ready';job2.total=None;db.commit()
    worker_once(db);assert db.get(RuleRun,job2.id).status=='completed'


def test_admin_rule_and_reject_own_without_general_workflow(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    r=rule(db,box,assign_user_id=admin.id)
    job=run_until(db,start(db,box,r,admin,False)['id'],'ready')
    assert job.matched==1;confirm(db,box.id,job.id,admin,1)
    job=run_until(db,job.id,'completed');assert job.changed==1
    assert assigned_principals(db,msg)['user_ids']==[admin.id]
    replace_assignments(db,box,msg,user_ids=[alice.id],group_ids=[])
    grant=db.scalar(select(MailboxGrant).where(MailboxGrant.user_id==alice.id,MailboxGrant.mailbox_id==box.id));grant.can_workflow=False;db.commit()
    assert list_messages(direction='inbound',user=alice,db=db)['items'][0]['can_reject_assignment']
    assert not list_messages(direction='inbound',user=bob,db=db)['items']
    alice.role='readonly';db.commit()
    assert not list_messages(direction='inbound',user=alice,db=db)['items'][0]['can_reject_assignment']
    with pytest.raises(HTTPException):reject_assignment(msg.id,AssignmentRejectionIn(reason='readonly'),req[0],alice,db)
    db.rollback();alice.role='operator';db.commit()
    assert reject_assignment(msg.id,AssignmentRejectionIn(reason='wrong assignment'),req[0],alice,db)['ok']
    assert assigned_principals(db,msg)=={'user_ids':[],'group_ids':[]} and msg.workflow_state=='unmanaged'


def test_xlsx_results_per_message_and_safe_partial_failure(lab,monkeypatch):
    db,admin,alice,bob,box,group,msg,req,_=lab
    r=rule(db,box,assign_user_id=alice.id,state='managed');r.name='=1+2'
    bad=Message(mailbox_id=box.id,subject='Historical bad',direction='inbound')
    stale=Message(mailbox_id=box.id,subject='Historical stale',direction='inbound')
    db.add_all([bad,stale]);db.commit()
    job=run_until(db,start(db,box,r,admin,False)['id'],'ready');assert job.total==3 and job.matched==3
    assert db.scalar(select(func.count()).select_from(RuleRunResult))==0
    with pytest.raises(HTTPException):rule_run_report(box.id,job.id,req[2],'it',admin,db)
    db.rollback();stale.workflow_state='spam';db.commit()
    import app.services.rule_runs as service
    original=service.replace_assignments
    def fail_one(db,box,message,**kwargs):
        result=original(db,box,message,**kwargs)
        if message.id==bad.id:raise HTTPException(422,'Utente senza lettura autorizzata sulla casella')
        return result
    monkeypatch.setattr(service,'replace_assignments',fail_one)
    confirm(db,box.id,job.id,admin,3);job=run_until(db,job.id,'completed')
    assert (job.changed,job.skipped,job.failed_count)==(1,1,1)
    assert assigned_principals(db,bad)=={'user_ids':[],'group_ids':[]} and bad.workflow_state=='unmanaged'
    assert assigned_principals(db,msg)['user_ids']==[alice.id] and stale.workflow_state=='spam'
    rows={r.message_id:(r.outcome,r.reason) for r in db.scalars(select(RuleRunResult))}
    assert rows=={msg.id:('changed','applied_assignment_state'),bad.id:('failed','target_user_denied'),stale.id:('skipped','state_changed')}
    with pytest.raises(HTTPException):rule_run_report(box.id,job.id,req[0],'it',alice,db)
    db.rollback()
    resp=rule_run_report(box.id,job.id,req[2],'it',admin,db)
    async def read():return b''.join([chunk async for chunk in resp.body_iterator])
    wb=load_workbook(BytesIO(asyncio.run(read())),read_only=True,data_only=False)
    assert wb.sheetnames==['Riepilogo','Esiti 1']
    rr=list(wb['Riepilogo'].iter_rows());formula=next(c[1] for c in rr if c[0].value=='Regola');assert formula.value=='=1+2' and formula.data_type=='s'
    records=list(wb['Esiti 1'].values);assert len(records)==4 and {x[1] for x in records[1:]}=={'Modificata','Fallita','Saltata'}
    assert db.scalar(select(AuditEvent.id).where(AuditEvent.action=='rule.run_report_downloaded'))
    wb.close()


def test_cancel_retains_unprocessed_rows_and_legacy_schema(lab):
    db,admin,alice,bob,box,group,msg,req,_=lab
    r=rule(db,box,state='managed')
    for i in range(30):db.add(Message(mailbox_id=box.id,subject=f'Historical {i}',direction='inbound'))
    db.commit();job=run_until(db,start(db,box,r,admin,False)['id'],'ready');assert job.matched==31
    confirm(db,box.id,job.id,admin,31);step(db,job.id);cancel(db,box.id,job.id,admin)
    results=list(db.scalars(select(RuleRunResult)));assert len(results)==31
    assert sum(r.outcome=='changed' for r in results)==25 and sum(r.outcome=='not_processed' and r.reason=='cancelled' for r in results)==6
    assert out(db.get(RuleRun,job.id))['report_available']
    assert SCHEMA=='038_provider_retention' and 'rule_run_results' in EXCLUDED
    assert legacy_defaults('assignment_rules','035_rule_runs')=={} and legacy_defaults('users','035_rule_runs')=={}


@pytest.mark.parametrize('op,n,result',[('gt',102400,False),('gte',102400,True),('lt',102400,False),('lte',102400,True),('equals',102400,True),('lt',102401,True)])
def test_size_byte_boundaries(op,n,result):
    node={'type':'condition','field':'size_bytes','operator':op,'value':str(n)}
    assert expression_matches(validate_expression(node),SimpleNamespace(subject='',sender='',body_text='',size_bytes=102400)) is result
