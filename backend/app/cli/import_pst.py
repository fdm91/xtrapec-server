"""Opt-in historical PST ingestion from separately converted EML; dry run by default.
No IMAP cursor changes, SMTP, notification, rule, or trust verification.
"""
import argparse, hashlib, json, re, shutil, stat
from pathlib import Path,PurePosixPath
from sqlalchemy import select,text
from app.models import Mailbox,Message,PstImportArchive,PstImportItem,PecReceipt,uuidstr
from app.config import get_settings
from app.services.mime import parse_email
from app.services.receipts import extract_receipt,reconcile_for_outbound
from app.services.storage import store_eml
from app.services.auditing import audit
from app.services.worker_guard import mailbox_session
from app.database import engine

SHA=re.compile(r'^[0-9a-f]{64}$')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def checked(root,rel):
    if not isinstance(rel,str) or '\\' in rel or '\x00' in rel:raise ValueError('Invalid path')
    p=PurePosixPath(rel)
    if not p.parts or p.is_absolute() or '..' in p.parts or str(p)!=rel:raise ValueError('Invalid path')
    current=root
    for part in p.parts:
        current=current/part
        if current.is_symlink():raise ValueError('Symlink rejected')
    if not current.resolve().is_relative_to(root.resolve()) or not stat.S_ISREG(current.stat().st_mode):raise ValueError('Regular file required')
    return current

def load(root,sha,mapping):
    if not SHA.fullmatch(sha):raise ValueError('Invalid PST SHA256')
    stage=root/('pst-'+sha)
    mf=checked(root,('pst-'+sha)+'/manifest.json')
    if mf.stat().st_size>200*1024*1024:raise ValueError('Manifest too large')
    raw=mf.read_bytes();manifest=json.loads(raw)
    if manifest.get('schema')!=1 or manifest.get('pst_sha256')!=sha or digest(checked(root,manifest['pst']))!=sha:raise ValueError('PST identity mismatch')
    entries=manifest['entries'];seen=set();folders=set()
    if not isinstance(entries,list) or not 1<=len(entries)<=1000000:raise ValueError('Entry count invalid')
    for e in entries:
        rel=e['path'];p=checked(root,('pst-'+sha)+'/eml/'+rel)
        if rel in seen or p.suffix.lower()!='.eml' or not SHA.fullmatch(e['sha256']) or type(e['size'])!=int or not 0<e['size']<=get_settings().max_message_bytes or p.stat().st_size!=e['size']:raise ValueError('Invalid EML entry')
        seen.add(rel);folders.add(str(PurePosixPath(rel).parent))
    if set(mapping)!=folders or any(v not in ('inbound','outbound','skip') for v in mapping.values()):raise ValueError('Explicit direction or skip required for EVERY folder')
    return stage,entries,hashlib.sha256(raw).hexdigest(),hashlib.sha256(json.dumps(mapping,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def ingest(db,root,sha,mailbox_id,mapping,apply=False):
    stage,entries,manifest_hash,map_hash=load(root,sha,mapping)
    box=db.get(Mailbox,mailbox_id)
    if not box or not box.active:raise ValueError('Active mailbox required')
    # Archive identity is global, even when a different mailbox is selected.
    # Transaction advisory lock prevents a simultaneous first use in another box.
    if db.bind.dialect.name=='postgresql':db.execute(text('SELECT pg_advisory_xact_lock(:key)'),{'key':int.from_bytes(bytes.fromhex(sha)[:8],'big',signed=True)})
    archive=db.get(PstImportArchive,sha)
    if archive and (archive.mailbox_id,archive.manifest_sha256,archive.mapping_sha256)!=(mailbox_id,manifest_hash,map_hash):raise ValueError('PST already bound to different immutable manifest/mapping/mailbox')
    if archive and archive.completed:return {'already_completed':True,'imported':0}
    if apply and not archive:
        db.add(PstImportArchive(sha256=sha,mailbox_id=mailbox_id,manifest_sha256=manifest_hash,mapping_sha256=map_hash,completed=False));db.commit()
    stats={'imported':0,'duplicates':0,'skipped':0,'verified':0}
    for entry in entries:
        rel=entry['path'];direction=mapping[str(PurePosixPath(rel).parent)]
        if direction=='skip':stats['skipped']+=1;continue
        key=hashlib.sha256(rel.encode()).hexdigest();previous=db.get(PstImportItem,(sha,key))
        if previous:
            if previous.eml_sha256!=entry['sha256']:raise ValueError('Previously imported entry changed')
            stats['duplicates']+=1;continue
        p=checked(root,('pst-'+sha)+'/eml/'+rel)
        with p.open('rb') as f:raw=f.read(get_settings().max_message_bytes+1)
        if len(raw)!=entry['size'] or hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise ValueError('EML changed')
        parsed=parse_email(raw);parsed['transport_state']='unknown';stats['verified']+=1
        if not apply:continue
        existing=db.scalar(select(Message.id).where(Message.mailbox_id==mailbox_id,Message.direction==direction,Message.eml_sha256==entry['sha256']).limit(1))
        if not existing:
            # Distinct ID; never overwrite native EML or reuse IMAP UIDs.
            mid=uuidstr();storage=Path(get_settings().storage_root);storage.mkdir(parents=True,exist_ok=True)
            if shutil.disk_usage(storage).free < len(raw)+get_settings().backup_min_free_bytes:raise ValueError('Insufficient free storage')
            path=store_eml(mailbox_id,'pst',mid,raw)
            msg=Message(id=mid,mailbox_id=mailbox_id,direction=direction,source_kind='pst',workflow_state='managed',raw_path=path,size_bytes=len(raw),eml_sha256=entry['sha256'],**parsed)
            db.add(msg);db.flush();existing=mid
            # Reconstructed observations are never used as receipt proof.
            if direction=='inbound':
                receipt=extract_receipt(raw)
                if receipt:db.add(PecReceipt(receipt_message_id=mid,**receipt))
            audit(db,'message.pst_imported',mailbox_id=mailbox_id,message_id=mid,details={'archive_sha256':sha,'entry_key':key,'reconstructed':True})
            stats['imported']+=1
        else:stats['duplicates']+=1
        db.add(PstImportItem(archive_sha256=sha,entry_key=key,eml_sha256=entry['sha256'],message_id=existing));db.commit()
    if apply:
        db.get(PstImportArchive,sha).completed=True;db.commit()
    return stats

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sha256',required=True);p.add_argument('--mailbox-id',required=True);p.add_argument('--mapping',required=True,type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
    if not get_settings().pst_import_root:raise SystemExit('PST_IMPORT_ROOT not configured')
    root=Path(get_settings().pst_import_root)
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():raise SystemExit('Private absolute import root required')
    if a.apply and engine.dialect.name!='postgresql':raise SystemExit('PostgreSQL required for live import')
    mapping=json.loads(a.mapping.read_text(encoding='utf-8'))
    if not isinstance(mapping,dict):raise SystemExit('Folder mapping must be a JSON object')
    with mailbox_session(a.mailbox_id) as db:
        if db is None:raise SystemExit('Mailbox busy; pause synchronization before importing')
        print(json.dumps(ingest(db,root,a.sha256,a.mailbox_id,mapping,a.apply),sort_keys=True))
if __name__=='__main__':main()
