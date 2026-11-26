#!/usr/bin/env python3
"""Disposable synthetic SQLite microbenchmark. Never connects to a live database."""
import argparse, concurrent.futures, json, sqlite3, statistics, tempfile, time
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--messages',type=int,default=500000);p.add_argument('--users',type=int,default=15000);p.add_argument('--repeats',type=int,default=20);a=p.parse_args()
    if not 1000<=a.messages<=1000000 or not 1<=a.users<=100000 or not 5<=a.repeats<=100:p.error('Invalid bounds')
    with tempfile.TemporaryDirectory(prefix='xtrapec-bench-') as d:
        path=Path(d)/'synthetic.db';db=sqlite3.connect(path);start=time.perf_counter()
        db.executescript('CREATE TABLE messages(id INTEGER PRIMARY KEY, mailbox_id INTEGER, direction TEXT, received_at INTEGER, subject TEXT, body_text TEXT); CREATE TABLE users(id INTEGER PRIMARY KEY); CREATE TABLE grants(user_id INTEGER, mailbox_id INTEGER, PRIMARY KEY(user_id,mailbox_id));')
        db.executemany('INSERT INTO messages VALUES(?,?,?,?,?,?)',((i,i%10,'inbound',i,'Contratto '+str(i),'Testo sintetico '+str(i)) for i in range(1,a.messages+1)))
        db.executemany('INSERT INTO users VALUES(?)',((i,) for i in range(1,a.users+1)));db.executemany('INSERT INTO grants VALUES(?,?)',((i,i%10) for i in range(1,a.users+1)))
        db.executescript('CREATE INDEX ix_page ON messages(mailbox_id,direction,received_at DESC,id DESC); ANALYZE;');db.commit();load=time.perf_counter()-start
        offset=min(40000,a.messages//20);base=" FROM messages WHERE mailbox_id=1 AND direction='inbound'";order=' ORDER BY received_at DESC,id DESC LIMIT 50';anchor=db.execute('SELECT received_at,id'+base+' ORDER BY received_at DESC,id DESC LIMIT 1 OFFSET ?', (offset-1,)).fetchone();assert anchor
        queries={'offset':('SELECT id,subject'+base+order+' OFFSET ?', (offset,)), 'keyset':('SELECT id,subject'+base+' AND (received_at,id)<(?,?)'+order,anchor),'acl_count':('SELECT count(*) FROM messages m JOIN grants g ON m.mailbox_id=g.mailbox_id WHERE g.user_id=1 AND m.direction=\'inbound\'',()),'substring':('SELECT count(*)'+base+' AND body_text LIKE ?',('%123%',))}
        assert db.execute(*queries['offset']).fetchall()==db.execute(*queries['keyset']).fetchall();db.close()
        def measure(name):
            with sqlite3.connect(f'file:{path}?mode=ro',uri=True) as conn:
                conn.execute(*queries[name]).fetchall();samples=[]
                for _ in range(a.repeats):
                    t=time.perf_counter();conn.execute(*queries[name]).fetchall();samples.append((time.perf_counter()-t)*1000)
                return {'median_ms':round(statistics.median(samples),3),'p95_ms':round(sorted(samples)[int(.95*(len(samples)-1))],3)}
        results={k:measure(k) for k in queries};t=time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: parallel=list(pool.map(measure,['keyset']*4))
        print(json.dumps({'engine':sqlite3.sqlite_version,'scope':'synthetic SQLite, not production PostgreSQL or API load','messages':a.messages,'users':a.users,'mailboxes':10,'offset':offset,'setup_seconds':round(load,2),'queries':results,'four_readers':parallel,'parallel_seconds':round(time.perf_counter()-t,3)},indent=2))

if __name__=='__main__':main()
