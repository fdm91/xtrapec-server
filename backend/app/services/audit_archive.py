"""Authenticated exact-membership audit snapshots, independent storage required.
A baseline is not evidence that legacy events were authentic before capture.
"""
import argparse
import hashlib
import hmac
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from sqlalchemy import select
from app.config import get_settings
from app.database import SessionLocal
from app.models import AuditEvent, AuditExpiry
from app.services.audit_integrity import seal, status
from app.cli.audit_checkpoint import canonical, sign

MAX_EVENTS=1_000_000
MAX_LINE=4096


def create(db, directory: Path):
    directory=Path(directory)
    if not directory.is_dir() or directory.is_symlink():raise ValueError('Independent archive directory required')
    storage=Path(get_settings().storage_root).resolve()
    if directory.resolve()==storage or storage in directory.resolve().parents:raise ValueError('Archive must be separate from EML storage')
    stamp=datetime.now(timezone.utc)
    dest=directory/f'audit-{stamp:%Y%m%dT%H%M%S}-{uuid4().hex}.jsonl'
    fd,tmp=tempfile.mkstemp(prefix='.audit-',dir=directory)
    try:
        with os.fdopen(fd,'wb') as out:
            count=legacy=0;digest=hashlib.sha256()
            for event in db.scalars(select(AuditEvent).order_by(AuditEvent.id).execution_options(yield_per=500)):
                state=status(event)
                if state not in ('valid','legacy_unsealed'):raise ValueError('Audit verification failed')
                count+=1;legacy+=state=='legacy_unsealed'
                if count>MAX_EVENTS:raise ValueError('Archive limit exceeded; use separately managed checkpoint')
                line=canonical([event.id,event.integrity_digest,seal(event)])+b'\n'
                digest.update(line);out.write(line)
            payload={'format':2,'created_at':stamp.isoformat(),'count':count,'legacy':legacy,'sha256':digest.hexdigest()}
            out.write(canonical({'payload':payload,'hmac':sign(payload)})+b'\n');out.flush();os.fsync(out.fileno())
        os.link(tmp,dest)  # never replace an existing archive
        dfd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
        return dest
    finally:os.unlink(tmp)


def verify(db,path):
    digest=hashlib.sha256();count=0;matches=True;batch=[];previous=None
    def check_batch():
        rows={row.id:row for row in db.scalars(select(AuditEvent).where(AuditEvent.id.in_([a[0] for a in batch])))}
        from app.services.log_delivery import valid_expiry
        expired={r.event_id:r for r in db.scalars(select(AuditExpiry).where(AuditExpiry.event_id.in_([a[0] for a in batch if a[0] not in rows])))}
        return all((rows[i].integrity_digest==original and hmac.compare_digest(seal(rows[i]),actual)) if i in rows else (i in expired and valid_expiry(expired[i]) and expired[i].original_digest==original and hmac.compare_digest(expired[i].actual_digest,actual)) for i,original,actual in batch)
    with Path(path).open('rb') as file:
        while True:
            line=file.readline(MAX_LINE+1)
            if not line or len(line)>MAX_LINE:raise ValueError('Incomplete or invalid archive')
            record=json.loads(line)
            if isinstance(record,dict):
                payload=record['payload']
                if payload['format']!=2 or not hmac.compare_digest(sign(payload),record['hmac']) or payload['count']!=count or not hmac.compare_digest(payload['sha256'],digest.hexdigest()) or file.read(1):raise ValueError('Invalid archive authentication')
                if batch:matches=check_batch() and matches
                return {'matches':matches,'count':count,'created_at':payload['created_at']}
            if not isinstance(record,list) or len(record)!=3 or not isinstance(record[0],str) or not isinstance(record[2],str) or (previous is not None and record[0]<=previous):raise ValueError('Invalid event record')
            previous=record[0];count+=1
            if count>MAX_EVENTS:raise ValueError('Archive limit exceeded')
            digest.update(line);batch.append(record)
            if len(batch)>=500:matches=check_batch() and matches;batch.clear()


def archive_if_due(db, directory: Path, interval_hours: int, now: datetime):
    """Authenticate the last checkpoint before extending the independent archive.

    Never trust filesystem mtime as evidence. Do not silently rebaseline after
    deletion/tampering. The independent storage must enforce retention itself.
    """
    if not 1<=interval_hours<=168:raise ValueError('Invalid archive interval')
    directory=Path(directory)
    if not directory.is_dir() or directory.is_symlink():raise ValueError('Independent archive directory required')
    candidates=sorted(directory.glob('audit-*.jsonl'),key=lambda p:p.name)
    if candidates:
        latest=candidates[-1]
        if latest.is_symlink() or not latest.is_file():raise ValueError('Invalid previous audit archive')
        previous=verify(db,latest)
        if not previous['matches']:raise ValueError('Previous audit checkpoint mismatch')
        created=datetime.fromisoformat(previous['created_at'])
        if created.tzinfo is None or created>now:raise ValueError('Invalid previous checkpoint time')
        if (now-created).total_seconds()<interval_hours*3600:return None
    return create(db,directory)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('create','verify'));p.add_argument('path');a=p.parse_args()
    with SessionLocal() as db:
        result=str(create(db,Path(a.path))) if a.mode=='create' else verify(db,a.path)
    print(json.dumps(result))
    if isinstance(result,dict) and not result['matches']:raise SystemExit(2)

if __name__=='__main__':main()
