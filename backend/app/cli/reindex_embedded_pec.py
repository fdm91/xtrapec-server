"""Optional re-index of already-imported PEC transport body previews.

Default is dry-run. It never changes original EML, message UID, workflow state,
receipts, audit history, assignments or provider flags. Before --apply, keep a
consistent DB+EML backup and pause the worker. Can resume after interruption.
"""
import argparse
from sqlalchemy import select
from app.database import SessionLocal
from app.models import Message
from app.services.mime import get_display_message
from app.services.storage import resolve_eml


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', help='Update body_text and preview; requires verified backup')
    parser.add_argument('--mailbox-id', default=None)
    parser.add_argument('--batch-size', type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 1000:
        parser.error('--batch-size must be between 1 and 1000')
    total = 0
    modified = 0
    missing = 0
    # Avoid holding the entire archive in RAM; database cursor by ID.
    last_id = ''
    with SessionLocal() as db:
        while True:
            query = select(Message).where(Message.direction == 'inbound', Message.id > last_id)
            if args.mailbox_id:
                query = query.where(Message.mailbox_id == args.mailbox_id)
            batch = list(db.scalars(query.order_by(Message.id).limit(args.batch_size)))
            if not batch:
                break
            for item in batch:
                last_id = item.id
                total += 1
                if not item.raw_path:
                    continue
                try:
                    display = get_display_message(resolve_eml(item.raw_path).read_bytes())
                except (OSError, ValueError):
                    missing += 1
                    continue
                if not display['is_pec_transport']:
                    continue
                if item.body_text == display['body_text'] and item.preview == display['preview']:
                    continue
                modified += 1
                if args.apply:
                    item.body_text = display['body_text']
                    item.preview = display['preview']
            if args.apply:
                db.commit()
            else:
                db.expunge_all()
    print(f'mode={"APPLY" if args.apply else "DRY-RUN"} processed={total} changed={modified} unavailable={missing}')


if __name__ == '__main__':
    main()
