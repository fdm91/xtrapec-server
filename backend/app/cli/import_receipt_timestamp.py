"""Import an independently obtained RFC3161 response, only after verification.
No timestamp is generated or fetched. Never replace original EML or evidence.
Run offline as the platform operator, with API/worker evidence mount read-only.
"""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from uuid import UUID
from app.config import get_settings
from app.database import SessionLocal
from app.models import Message, PecReceipt
from app.services.receipt_signature import verify_historical
from app.services.storage import resolve_eml

MAX_TSR=1024*1024


def import_evidence(db, receipt_id: str, source: Path):
    receipt_id=str(UUID(receipt_id));receipt=db.get(PecReceipt,receipt_id)
    if not receipt:raise ValueError('Receipt not found')
    incoming=db.get(Message,receipt.receipt_message_id)
    if not incoming or incoming.direction!='inbound' or not incoming.eml_sha256:
        raise ValueError('Indexed original EML hash required')
    cfg=get_settings()
    if not cfg.pec_timestamp_dir:raise ValueError('Evidence directory not configured')
    root=Path(cfg.pec_timestamp_dir)
    if not root.is_dir() or root.is_symlink():raise ValueError('Evidence directory unavailable')
    source=Path(source)
    if source.is_symlink() or not source.is_file():raise ValueError('Invalid timestamp source')
    with source.open('rb') as inp:data=inp.read(MAX_TSR+1)
    if not 0<len(data)<=MAX_TSR:raise ValueError('Invalid timestamp size')
    dest=root/(receipt_id+'.tsr')
    fd,tmp=tempfile.mkstemp(prefix='.tsr-',dir=root)
    try:
        with os.fdopen(fd,'wb') as out:out.write(data);out.flush();os.fsync(out.fileno())
        result=verify_historical(resolve_eml(incoming.raw_path),receipt_id,expected_sha256=incoming.eml_sha256,timestamp_path=Path(tmp))
        if result['historical']!='timestamp_chain_crl_valid':raise ValueError('Evidence rejected: '+result['historical'])
        # No replacement, even when an existing response is different but valid.
        try:os.link(tmp,dest)
        except FileExistsError:
            if dest.is_symlink() or not dest.is_file():raise ValueError('Existing evidence must be preserved')
            with dest.open('rb') as existing:
                if existing.read(MAX_TSR+1)!=data:raise ValueError('Existing evidence differs; no replacement')
            return {**result,'status':'already_present','receipt_id':receipt_id,'sha256':hashlib.sha256(data).hexdigest()}
        dfd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
        return {**result,'status':'imported','receipt_id':receipt_id,'sha256':hashlib.sha256(data).hexdigest()}
    finally:os.unlink(tmp)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--receipt-id',required=True);p.add_argument('--timestamp-file',required=True,type=Path);a=p.parse_args()
    with SessionLocal() as db:print(json.dumps(import_evidence(db,a.receipt_id,a.timestamp_file)))

if __name__=='__main__':main()
