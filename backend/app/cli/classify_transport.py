"""Bounded local classifier for historical native EML, no network or mail mutation."""
import argparse
import hashlib
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Message
from app.services.storage import resolve_eml
from app.services.mime import parse_daticert_xml
from app.services.mime_exact import parse_exact
from app.services.pec_transport import classify_transport


def run(db, after, limit):
    query=select(Message).where(Message.direction=='inbound',Message.source_kind=='native',Message.transport_state=='unknown').order_by(Message.id).limit(limit)
    if after:query=query.where(Message.id>after)
    rows=list(db.scalars(query))
    classified=0
    for msg in rows:
        try:
            if not msg.raw_path or not msg.eml_sha256:continue
            raw=resolve_eml(msg.raw_path).read_bytes()
            if len(raw)!=msg.size_bytes or hashlib.sha256(raw).hexdigest()!=msg.eml_sha256:continue
            state=classify_transport(parse_exact(raw),parse_daticert_xml)
            if state!='unknown':
                msg.transport_state=state;classified+=1
        except (OSError,ValueError,TypeError,RecursionError):continue
    next_after=rows[-1].id if len(rows)==limit else None
    db.commit()
    return len(rows), classified, next_after


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limit',type=int,default=100)
    parser.add_argument('--after',default='')
    args=parser.parse_args()
    if not 1<=args.limit<=1000:parser.error('limit must be between 1 and 1000')
    with SessionLocal() as db:
        examined,classified,cursor=run(db,args.after,args.limit)
    print(f'examined={examined} classified={classified} next_after={cursor or ""}')


if __name__=='__main__':main()
