"""Offline, restartable encryption of the existing EML/draft archive.
Requires a verified coherent backup and ALL application writers stopped.
Dry run validates references and lists counts only; never sends mail.
"""
import argparse,hashlib
from pathlib import Path
from sqlalchemy import select,text
from app.config import get_settings
from app.database import SessionLocal
from app.models import Message,DraftAttachment
from app.services.pec_crypto import BINARY_PREFIX
from app.services.storage import safe_path,decode_file,write_encrypted,mark_archive_ready,MARKER


def migrate(db,root,apply=False):
    root=Path(root).resolve()
    if db.scalar(text('SELECT version_num FROM alembic_version'))not in ('032_pec_encryption','033_signature_audience','034_password_change_required','035_rule_runs','036_rule_run_reports'):raise RuntimeError('Migrate DB first')
    refs={}
    for model,path,sha in ((Message,Message.raw_path,Message.eml_sha256),(DraftAttachment,DraftAttachment.stored_path,None)):
        cols=[path,model.size_bytes]+([sha] if sha is not None else [])
        for row in db.execute(select(*cols).execution_options(yield_per=100)):
            if not row[0]:raise ValueError('Missing archive reference')
            value=(row[1],row[2] if sha is not None else None)
            if row[0] in refs and refs[row[0]]!=value:raise ValueError('Conflicting archive reference')
            refs[row[0]]=value
    actual=set()
    for p in root.rglob('*'):
        if p.is_symlink():raise ValueError('Archive symlink rejected')
        if p.is_file() and p.name!=MARKER:actual.add(str(p.relative_to(root)))
    # Never delete or encrypt unexpected files without explicit review.
    if actual-set(refs) or set(refs)-actual:raise ValueError(f'Archive inventory mismatch: orphan={len(actual-set(refs))} missing={len(set(refs)-actual)}')
    counts={'verified':0,'plaintext':0,'encrypted':0}
    def load(relative):
        path=safe_path(root,relative);size,digest=refs[relative]
        if size<0 or size>get_settings().max_message_bytes:raise ValueError('Archive size limit')
        if path.stat().st_size>size+32:raise ValueError('Archive size mismatch')
        stored=path.read_bytes();encrypted=stored.startswith(BINARY_PREFIX)
        plain=decode_file(stored,relative) if encrypted else stored
        if len(plain)!=size or (digest and hashlib.sha256(plain).hexdigest()!=digest):raise ValueError('Archive integrity mismatch')
        return plain,encrypted
    # First pass checks all files, including already converted after interrupted run.
    for rel in sorted(refs):
        _,enc=load(rel);counts['verified']+=1;counts['encrypted' if enc else 'plaintext']+=1
    if apply:
        for rel in sorted(refs):
            plain,enc=load(rel)
            if not enc:
                write_encrypted(root,rel,plain)
                check,enc=load(rel)
                if not enc or check!=plain:raise RuntimeError('Archive roundtrip failed')
        mark_archive_ready(root)
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');parser.add_argument('--confirm-offline-backup',action='store_true');args=parser.parse_args()
    if args.apply and not args.confirm_offline_backup:parser.error('Verified backup and frozen writers confirmation required')
    with SessionLocal() as db:
        if db.bind.dialect.name=='postgresql':
            if db.scalar(text('SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND backend_type=\'client backend\'')):raise RuntimeError('Other DB clients are present; stop all application writers')
        counts=migrate(db,get_settings().storage_root,args.apply)
    print(('APPLY' if args.apply else 'DRY RUN'),counts)
if __name__=='__main__':main()
