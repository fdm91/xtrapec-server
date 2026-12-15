"""Journal + actual protocol/recovery primitives with synthetic provider and DB."""
from datetime import timedelta
from dataclasses import replace
from uuid import uuid4
import pytest
from sqlalchemy.orm import Session
from app.services.provider_journal import Journal
from app.services.provider_operations import execute_delete, execute_restore, reconcile
from app.services.provider_recovery import ensure_recovery, read_recovery
from app.services.provider_imap import ProviderBlocked
from test_provider_journal import env, configure, queue, BOX, ADMIN, SESSION, RAW, DIGEST, STAMP, PROOF
from test_provider_imap import Provider, writes


@pytest.fixture
def harness(env,tmp_path):
    e,db,j,t,_=env
    backup=tmp_path/'backup';backup.mkdir();storage=tmp_path/'mail';storage.mkdir()
    key=b'K'*32;maximum=1024*1024;events=[];links=[];p=Provider();p.messages[7]=RAW
    def authorize(row,kind):return STAMP+timedelta(days=1)
    def load(row):return RAW
    def save(row,meta,raw):ensure_recovery(backup,storage,key,row['id'],meta,raw,maximum,0)
    def read(row):return read_recovery(backup,storage,key,row['id'],maximum)
    def event(row):events.append(row['state'])
    def link(row,uid):links.append((row['message_id'],uid))
    configure(j);row=queue(j);db.commit()
    return j,row,p,dict(authorize=authorize,load=load,save=save,read=read,event=event,maximum=maximum),link,events,links


def test_full_delete_restore_durable_before_network(harness):
    j,row,p,kw,link,events,links=harness
    original=p.uid
    def uid(cmd,*args):
        if cmd in ('STORE','EXPUNGE'):
            with Session(j.db.get_bind()) as fresh:
                current=Journal(fresh,type('T',(),dict(policy=j.policy_table,location=j.location_table))).entry(BOX,row['id'])
                assert current['state']=='delete_attempted' and kw['read'](current)[1]==RAW
        return original(cmd,*args)
    p.uid=uid
    deleted=execute_delete(j,row,p,**kw)
    assert deleted['state']=='deleted' and 7 not in p.messages and 8 in p.messages
    queued=j.transition(deleted,'restore_queued',actor_id=ADMIN,session_id=SESSION);j.db.commit()
    args={k:v for k,v in kw.items() if k!='save'}
    restored=execute_restore(j,queued,p,link=link,**args)
    assert restored['state']=='restored' and p.messages[12]==RAW
    assert links==[(row['message_id'],12)] and events==['delete_attempted','deleted','append_attempted','restored']


@pytest.mark.parametrize('bad',['auth','local','recovery','after_intent'])
def test_no_write_when_safety_callbacks_fail(harness,bad):
    j,row,p,kw,_,events,_=harness
    def fail(*a):raise ProviderBlocked('SyntheticFailure')
    if bad=='auth':kw['authorize']=fail
    elif bad=='local':kw['load']=lambda row:RAW+b'corrupt'
    elif bad=='recovery':kw['save']=fail
    else:
        original=kw['authorize']
        def auth(row,kind):
            if row['state']=='delete_attempted':fail()
            return original(row,kind)
        kw['authorize']=auth
    result=execute_delete(j,row,p,**kw)
    assert result['state']==('delete_uncertain' if bad=='after_intent' else 'delete_blocked')
    assert writes(p)==[] and p.messages[7]==RAW


def test_store_timeout_is_not_replayed(harness):
    j,row,p,kw,link,events,links=harness;p.store_fail=True
    result=execute_delete(j,row,p,**kw)
    assert result['state']=='delete_uncertain' and 7 in p.marked
    with pytest.raises(ProviderBlocked):execute_delete(j,result,p,**kw)
    before=writes(p)[:];args={k:v for k,v in kw.items() if k!='save'}
    assert reconcile(j,result,p,link=link,**args)['state']=='delete_uncertain'
    assert writes(p)==before
    p.messages.pop(7);p.marked.remove(7)
    assert reconcile(j,result,p,link=link,**args)['state']=='deleted'
    assert writes(p)==before


def test_append_timeout_holds_until_read_only_reconciliation(harness):
    j,row,p,kw,link,events,links=harness
    deleted=execute_delete(j,row,p,**kw)
    queued=j.transition(deleted,'restore_queued',actor_id=ADMIN,session_id=SESSION);j.db.commit()
    p.append_fail=True;args={k:v for k,v in kw.items() if k!='save'}
    uncertain=execute_restore(j,queued,p,link=link,**args)
    assert uncertain['state']=='append_uncertain' and j.uncertain(BOX,append_only=True)
    before=writes(p)[:];original=p.uid
    def uid(cmd,*args):
        if cmd=='SEARCH' and len(args)==7:
            return 'OK',[b'12']
        return original(cmd,*args)
    p.uid=uid
    assert reconcile(j,uncertain,p,link=link,**args)['state']=='restored'
    assert links==[(row['message_id'],12)] and writes(p)==before


def test_quota_blocked_restore_remains_deleted_and_no_append(harness):
    j,row,p,kw,link,events,links=harness
    deleted=execute_delete(j,row,p,**kw)
    queued=j.transition(deleted,'restore_queued',actor_id=ADMIN,session_id=SESSION);j.db.commit()
    p.quota[1][1]=b'"account" (MESSAGE 100 100)';args={k:v for k,v in kw.items() if k!='save'}
    before=writes(p)[:]
    result=execute_restore(j,queued,p,link=link,**args)
    assert result['state']=='deleted' and result['error_code']=='QuotaInsufficient' and writes(p)==before and links==[]
