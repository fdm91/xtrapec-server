"""Export/verify an audit baseline outside the DB. Freeze writes at export; keep the file independently immutable."""
import argparse
import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import select
from app.config import get_settings
from app.database import SessionLocal
from app.models import AuditEvent, AuditExpiry
from app.services.audit_integrity import seal,status


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('utf-8')


def sign(payload):
    key=base64.urlsafe_b64decode(get_settings().app_encryption_key.strip())
    if len(key)!=32:raise ValueError('Invalid encryption key')
    derived=hmac.digest(key,b'XtraPEC audit external checkpoint v1','sha256')
    return hmac.new(derived,canonical(payload),hashlib.sha256).hexdigest()


def snapshot(db,cutoff,include_expired=False):
    digest=hashlib.sha256();counts={'valid':0,'legacy_unsealed':0,'mismatch':0,'unavailable':0}
    q=select(AuditEvent).where(AuditEvent.at<=cutoff).order_by(AuditEvent.id).execution_options(yield_per=500)
    def live():
        for item in db.scalars(q):yield item.id,item.integrity_digest,seal(item),status(item)
    def expired():
        if not include_expired:return
        from app.services.log_delivery import valid_expiry
        rows=db.scalars(select(AuditExpiry).where(AuditExpiry.event_at<=cutoff,AuditExpiry.expired_at>cutoff).order_by(AuditExpiry.event_id).execution_options(yield_per=500))
        for item in rows:
            if not valid_expiry(item):raise ValueError('Invalid retention proof')
            yield item.event_id,item.original_digest,item.actual_digest,'valid' if item.original_digest else 'legacy_unsealed'
    import heapq
    for id,original,actual,state in heapq.merge(live(),expired(),key=lambda r:r[0]):
        counts[state]+=1;digest.update(canonical([id,original,actual])+b'\n')
    return {'format':1,'cutoff':cutoff.isoformat(),'count':sum(counts.values()),'counts':counts,'sha256':digest.hexdigest()}


def create(db,path,cutoff):
    payload=snapshot(db,cutoff)
    # Do not certify known corruption. Legacy unsealed events may be baselined.
    if payload['counts']['mismatch'] or payload['counts']['unavailable']:raise ValueError('Audit mismatch or unavailable event; inspect before creating baseline')
    record={'payload':payload,'hmac':sign(payload)}
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as file:
        file.write(canonical(record)+b'\n');file.flush();os.fsync(file.fileno())
    return payload


def verify(db,path):
    with Path(path).open('rb') as file:
        raw=file.read(16385)
    if len(raw)>16384:raise ValueError('Invalid checkpoint size')
    record=json.loads(raw);payload=record['payload']
    if payload['format']!=1 or not hmac.compare_digest(sign(payload),record['hmac']):raise ValueError('Invalid checkpoint authentication')
    cutoff=datetime.fromisoformat(payload['cutoff'])
    if cutoff.tzinfo is None:raise ValueError('Checkpoint time must be timezone aware')
    current=snapshot(db,cutoff,include_expired=True)
    return {'matches':hmac.compare_digest(payload['sha256'],current['sha256']) and payload['count']==current['count'],
            'expected_count':payload['count'],'current_count':current['count'],'cutoff':payload['cutoff']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('create','verify'));p.add_argument('file');p.add_argument('--writes-frozen',action='store_true',help='Confirm all writers, including worker, are quiesced for consistent export');a=p.parse_args()
    if a.mode=='create' and not a.writes_frozen:p.error('Freeze all writes and stop worker, then explicitly confirm --writes-frozen')
    with SessionLocal() as db:
        result=create(db,a.file,datetime.now(timezone.utc)) if a.mode=='create' else verify(db,a.file)
    print(json.dumps(result))
    if a.mode=='verify' and not result['matches']:raise SystemExit(2)

if __name__=='__main__':main()
