#!/usr/bin/env python3
"""Real PostgreSQL acceptance, synthetic only; run through qa_pg_030rc2.sh.
No provider or production data. Route-handler timings include ACL and serialization,
not HTTP, TLS, network or end-user latency. No automatic cutover.
"""
import argparse, base64, concurrent.futures, hashlib, json, math, os, statistics, subprocess, tempfile, time, uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlalchemy import create_engine, select, text, insert, func, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


def require_isolation():
    url=make_url(os.environ['DATABASE_URL'])
    if (os.environ.get('XTRAPEC_ISOLATED_QA')!='yes' or url.get_backend_name()!='postgresql'
            or url.host!='qa-pg' or url.database!='xtrapec_qa_source' or url.username!='qa'):
        raise SystemExit('Refusing: use the isolated Docker QA runner, never production')
    return url


def migrate(url, revision):
    subprocess.run(['alembic','upgrade',revision],cwd='/app',env={**os.environ,'DATABASE_URL':url.render_as_string(hide_password=False)},check=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--messages',type=int,default=500000);ap.add_argument('--users',type=int,default=15000)
    ap.add_argument('--readers',type=int,default=4);ap.add_argument('--repeats',type=int,default=12)
    a=ap.parse_args()
    if not 1000<=a.messages<=500000 or not 10<=a.users<=15000 or not 1<=a.readers<=8 or not 5<=a.repeats<=30:ap.error('Bounds exceeded')
    url=require_isolation()
    from app.models import User,Mailbox,MailboxGrant,Message,Session as LoginSession
    from app.config import get_settings
    from app.services.backup_format import GROUPS,create_archive,digest
    from app.services.backup_restore import validate_target,restore_into
    from app.routes.messages import list_messages
    from app.services import worker_guard as guard
    from app.services.auditing import audit
    engine=create_engine(url,pool_pre_ping=True)
    target_url=url.set(database='xtrapec_qa_recovery')
    cfg=get_settings();report={'scope':'isolated PostgreSQL synthetic, no real PEC or production data','results':{},'messages_requested':a.messages,'users_requested':a.users}
    def mark(name,**values):
        report['results'][name]={'status':'PASS',**values};print(name+' PASS',flush=True)
    def mailbox(i):
        return Mailbox(name=f'QA {i}',email_address=f'qa-box-{i}@example.invalid',imap_host='imap.example.invalid',imap_username='qa',imap_password_encrypted='synthetic',smtp_host='smtp.example.invalid',smtp_username='qa',smtp_password_encrypted='synthetic',initial_sync_policy='none',mode='shared',uidvalidity='qa',next_uid=2)
    with tempfile.TemporaryDirectory(prefix='xtrapec-pg-qa-') as t:
        root=Path(t);mail=root/'mail';spool=root/'spool';rec=root/'recovery';mail.mkdir();spool.mkdir();rec.mkdir()
        key=root/'recovery.key';key.write_bytes(base64.urlsafe_b64encode(b'z'*32));key.chmod(0o400)
        cfg.storage_root=str(mail);cfg.backup_root=str(spool);cfg.backup_key_file=str(key);cfg.backup_min_free_bytes=64*1024*1024;cfg.backup_max_bytes=256*1024*1024
        with engine.connect() as c:
            assert c.scalar(text('select current_database()'))=='xtrapec_qa_source'
            assert not c.scalar(text("select to_regclass('public.alembic_version') is not null")), 'QA source not empty'
            report['postgres_version']=c.scalar(text('select version()'))
        migrate(url,'022_log_policy')
        raw=b'From: sender@example.invalid\r\nSubject: synthetic QA\r\n\r\nNo real PEC\r\n'
        with Session(engine) as db:
            admin=User(username='qa-admin',email='qa-admin@example.invalid',role='admin',password_hash='synthetic',is_owner=True)
            user=User(username='qa-operator',email='qa-operator@example.invalid',role='operator',password_hash='synthetic')
            box=mailbox('clone');db.add_all([admin,user,box]);db.flush();box.next_uid=123
            rel=f'{box.id}/qa/122.eml';file=mail/rel;file.parent.mkdir(parents=True);file.write_bytes(raw)
            msg=Message(mailbox_id=box.id,direction='outbound',uidvalidity='qa',imap_uid=122,subject='synthetic QA',raw_path=rel,eml_sha256=hashlib.sha256(raw).hexdigest(),size_bytes=len(raw),delivery_status='sending')
            db.add_all([msg,MailboxGrant(user_id=user.id,mailbox_id=box.id,can_read=True)]);db.flush();ids=(admin.id,user.id,box.id,msg.id);db.commit()
        migrate(url,'head')
        with Session(engine) as db:
            assert db.scalar(text('select version_num from alembic_version'))=='024_storage_monitor'
            assert db.get(Mailbox,ids[2]).next_uid==123 and db.get(Message,ids[3]).raw_path==rel
            audit(db,'message.read',db.get(User,ids[0]),mailbox_id=ids[2],message_id=ids[3]);db.commit()
        assert (mail/rel).read_bytes()==raw
        migrate(url,'head')
        mark('migration_022_024',cursor=123,eml_sha256=hashlib.sha256(raw).hexdigest())
        # Real encrypted archive plus separately migrated recovery DB, matching marker and file hash.
        migrate(target_url,'head');target=create_engine(target_url)
        marker=str(uuid.uuid4());(rec/'.xtrapec-isolated-restore').write_text(marker)
        with target.begin() as c:
            c.execute(text('CREATE TABLE xtrapec_restore_target (marker text NOT NULL)'));c.execute(text('INSERT INTO xtrapec_restore_target VALUES (:marker)'),{'marker':marker})
        target.dispose();verified_target,verified_root=validate_target(target_url,rec)
        archive=root/'test.xpb';started=time.perf_counter();manifest=create_archive(engine,mail,archive,list(GROUPS),spool)
        result=restore_into(verified_target,archive,verified_root,spool)
        assert result['status']=='restored_isolated' and (rec/rel).read_bytes()==raw
        with Session(verified_target) as db:
            assert db.get(Mailbox,ids[2]).next_uid==123 and not db.get(Mailbox,ids[2]).active
            assert db.get(Message,ids[3]).delivery_status=='unknown'
            assert db.scalar(select(func.count()).select_from(MailboxGrant))==1
            assert db.scalar(select(func.count()).select_from(LoginSession))==0
        verified_target.dispose();mark('logical_clone',archive_bytes=archive.stat().st_size,eml_sha256=digest(rec/rel),seconds=round(time.perf_counter()-started,3))
        guard.engine=engine
        lock_id=str(uuid.uuid4())
        with guard.mailbox_session(lock_id) as db:
            assert db is not None;pid=db.scalar(text('select pg_backend_pid()'));db.commit()
            with guard.mailbox_session(lock_id) as busy:assert busy is None
            with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as killer:
                assert killer.scalar(text('select pg_terminate_backend(:pid,5000)'),{'pid':pid})
            try:db.scalar(text('select 1'))
            except Exception:db.rollback()
            else:raise AssertionError('Dead lock connection still allowed SQL')
            try:db.scalar(text('select 1'))
            except Exception:db.rollback()
            else:raise AssertionError('Reconnected without mailbox lock')
        with guard.mailbox_session(lock_id) as db:assert db is not None
        with guard.worker_guard() as first:
            assert first
            with guard.worker_guard() as second:assert not second
        mark('real_connection_loss_and_lock_exclusion')
        # Generate full-volume metadata on the actual migrated schema, no fabricated EML.
        start=time.perf_counter()
        with Session(engine) as db:
            boxes=[mailbox(i) for i in range(10)];db.add_all(boxes);db.flush();box_ids=[b.id for b in boxes];db.commit()
        user_ids=[]
        with engine.begin() as c:
            for offset in range(0,a.users,1000):
                rows=[{'id':str(uuid.uuid4()),'username':f'load-{i}','email':f'load-{i}@example.invalid','password_hash':'synthetic','role':'operator'} for i in range(offset,min(offset+1000,a.users))]
                c.execute(insert(User.__table__),rows);user_ids.extend(r['id'] for r in rows)
                c.execute(insert(MailboxGrant.__table__),[{'user_id':r['id'],'mailbox_id':box_ids[(offset+j)%10],'can_read':True} for j,r in enumerate(rows)])
        base=datetime(2026,1,1,tzinfo=timezone.utc)
        for offset in range(0,a.messages,5000):
            rows=[{'mailbox_id':box_ids[i%10],'direction':'inbound','received_at':base+timedelta(seconds=i),'subject':f'Synthetic contract {i}','body_text':f'Synthetic document {i}','sender':'sender@example.invalid','recipients':['qa@example.invalid']} for i in range(offset,min(offset+5000,a.messages))]
            with engine.begin() as c:c.execute(insert(Message.__table__),rows)
        with engine.connect().execution_options(isolation_level='AUTOCOMMIT') as c:c.execute(text('ANALYZE'))
        mark('load_seed',messages=a.messages,users=a.users,seconds=round(time.perf_counter()-start,2))
        def run_reader(index):
            samples=[];search_samples=[];offset_samples=[]
            with Session(engine) as db:
                user=db.get(User,user_ids[index]);mailbox_id=box_ids[index%10];expected=(a.messages-1-index%10)//10+1
                first=list_messages(direction='inbound',limit=50,user=user,db=db)
                assert first['total']==expected and all(x['mailbox_id']==mailbox_id for x in first['items'])
                assert first['next_cursor']
                second=list_messages(direction='inbound',limit=50,cursor=first['next_cursor'],user=user,db=db)
                assert not ({x['id'] for x in first['items']}&{x['id'] for x in second['items']})
                assert [x['id'] for x in second['items']]==[x['id'] for x in list_messages(direction='inbound',limit=50,offset=50,user=user,db=db)['items']]
                for _ in range(a.repeats):
                    for dest,kw in ((samples,{'cursor':first['next_cursor']}),(search_samples,{'q':'contract','search_mode':'fulltext'}),(offset_samples,{'offset':min(25000,expected//2)})):
                        stamp=time.perf_counter();page=list_messages(direction='inbound',limit=50,user=user,db=db,**kw);dest.append((time.perf_counter()-stamp)*1000)
                        assert page['total']==expected and all(x['mailbox_id']==mailbox_id for x in page['items'])
            return samples,search_samples,offset_samples
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.readers) as pool: timings=list(pool.map(run_reader,range(a.readers)))
        metrics={}
        for k,i in [('cursor',0),('fulltext',1),('offset',2)]:
            s=sorted(v for reader in timings for v in reader[i]);metrics[k]={'n':len(s),'median_ms':round(statistics.median(s),3),'p95_ms':round(s[math.ceil(.95*len(s))-1],3),'max_ms':round(max(s),3)}
        with Session(engine) as db:
            db.execute(delete(MailboxGrant).where(MailboxGrant.user_id==user_ids[0]));db.commit()
            assert list_messages(direction='inbound',user=db.get(User,user_ids[0]),db=db)['total']==0
        mark('route_handler_load_acl',readers=a.readers,metrics=metrics,latency_scope='route handler + real PG + serialization; no HTTP or production SLA')
    engine.dispose();print('QA_REPORT='+json.dumps(report,sort_keys=True),flush=True)
if __name__=='__main__':main()
