"""Populate RFC metadata from existing unchanged EML, dry-run by default."""
import argparse
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Message
from app.services.storage import resolve_eml
from app.services.threading import metadata_from_raw
from app.config import get_settings


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--mailbox-id')
    parser.add_argument('--batch-size',type=int,default=50)
    args=parser.parse_args()
    if not 1<=args.batch_size<=250: parser.error('batch size must be 1..250')
    last=''; changed=missing=0
    with SessionLocal() as db:
        while True:
            q=select(Message).where(Message.id>last,Message.rfc_message_id.is_(None))
            if args.mailbox_id: q=q.where(Message.mailbox_id==args.mailbox_id)
            batch=list(db.scalars(q.order_by(Message.id).limit(args.batch_size)))
            if not batch: break
            for msg in batch:
                last=msg.id
                try:
                    path=resolve_eml(msg.raw_path)
                    if path.stat().st_size>get_settings().max_message_bytes: raise ValueError('oversize')
                    meta=metadata_from_raw(path.read_bytes())
                except (OSError,ValueError):
                    missing+=1; continue
                if meta['rfc_message_id'] or meta['rfc_thread_id']:
                    changed+=1
                    if args.apply:
                        for key,value in meta.items(): setattr(msg,key,value)
            if args.apply: db.commit()
            db.expunge_all()
    print(f'mode={"APPLY" if args.apply else "DRY-RUN"} indexed={changed} unavailable={missing}')

if __name__=='__main__':main()
