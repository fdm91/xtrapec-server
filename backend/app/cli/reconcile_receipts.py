"""Reconcile unlinked receipt observations, dry run by default. No SMTP replay."""
import argparse
import hashlib
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Message,PecReceipt
from app.services.receipts import extract_receipt,find_outbound,recalc_delivery
from app.services.storage import resolve_eml
from app.services.auditing import audit
from app.services.worker_guard import worker_guard


def reconcile_one(db, row, apply=False):
    if row.outbound_message_id:return 'already_linked'
    incoming=db.get(Message,row.receipt_message_id)
    if not incoming or incoming.source_kind=='pst' or incoming.direction!='inbound':return 'unavailable'
    try:
        path=resolve_eml(incoming.raw_path)
        if path.stat().st_size>16*1024*1024:return 'unavailable'
        raw=path.read_bytes()
        if not incoming.eml_sha256 or hashlib.sha256(raw).hexdigest()!=incoming.eml_sha256:return 'unavailable'
        evidence=extract_receipt(raw)
    except (OSError,ValueError):return 'unavailable'
    if not evidence or any(evidence[k]!=getattr(row,k) for k in ('receipt_type','recipient','original_message_id')):return 'unavailable'
    target=find_outbound(db,incoming,evidence)
    if target is None:return 'ambiguous_or_missing'
    if apply:
        row.outbound_message_id=target.id;db.flush();recalc_delivery(db,target)
        audit(db,'pec.receipt_reconciled',mailbox_id=incoming.mailbox_id,message_id=incoming.id,
              details={'receipt_id':row.id,'outbound_message_id':target.id,'signature_verified':False})
    return 'linked' if apply else 'candidate'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--apply',action='store_true');p.add_argument('--mailbox-id',required=True);p.add_argument('--batch-size',type=int,default=50);p.add_argument('--max-items',type=int,default=1000);p.add_argument('--after',default='');a=p.parse_args()
    if not 1<=a.batch_size<=250 or not 1<=a.max_items<=100000 or len(a.after)>36:p.error('Invalid bounds')
    stats={};last=a.after;processed=0
    with worker_guard() as acquired:
        if not acquired:raise SystemExit('Worker busy: pause it before reconciliation')
        with SessionLocal() as db:
            while processed<a.max_items:
                query=select(PecReceipt).join(Message,Message.id==PecReceipt.receipt_message_id).where(Message.mailbox_id==a.mailbox_id,PecReceipt.outbound_message_id.is_(None),PecReceipt.id>last).order_by(PecReceipt.id).limit(min(a.batch_size,a.max_items-processed))
                batch=list(db.scalars(query))
                if not batch:break
                for row in batch:
                    last=row.id;processed+=1;result=reconcile_one(db,row,a.apply);stats[result]=stats.get(result,0)+1
                if a.apply:db.commit()
                else:db.rollback()
                db.expunge_all()
    print({'mode':'apply' if a.apply else 'dry-run','processed':processed,'counts':stats,'resume_after':last})

if __name__=='__main__':main()
