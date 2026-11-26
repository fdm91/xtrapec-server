"""Recover uncertain campaign row bookkeeping from durable, exact evidence. Dry run by default; never sends mail."""
import argparse
from datetime import datetime, timezone
from sqlalchemy import select, func, update
from app.database import SessionLocal
from app.models import AuditEvent, BulkCampaign, BulkRecipient, Message, PecReceipt
from app.services.audit_integrity import status as audit_status
from app.services.auditing import audit
from app.services.receipts import normalize_id
from app.services.receipt_signature import verify_receipt_trust, verify_historical, MAX_BYTES
from app.services.storage import resolve_eml
from app.services.worker_guard import worker_guard


def evidence_for(db,campaign,row,receipt_limit=50):
    if row.status!='unknown' or not row.attempted_at or not row.message_id:return None
    msg=db.get(Message,row.message_id)
    if not msg or msg.direction!='outbound' or msg.mailbox_id!=campaign.mailbox_id or msg.created_by_id!=campaign.created_by_id:
        return None
    if [a.casefold() for a in (msg.recipients or [])]!=[row.email.casefold()] or msg.cc or msg.bcc or not msg.internet_message_id:
        return None
    # An authenticated send-start record must bind this exact message to the row.
    starts=db.scalars(select(AuditEvent).where(AuditEvent.message_id==msg.id,AuditEvent.action=='message.send_started').limit(10)).all()
    if not any(e.mailbox_id==campaign.mailbox_id and audit_status(e)=='valid' and
        (e.details or {}).get('bulk_recipient_id')==row.id and (e.details or {}).get('bulk_campaign_id')==campaign.id for e in starts):
        return None
    submissions=db.scalars(select(AuditEvent).where(AuditEvent.message_id==msg.id,AuditEvent.action=='message.smtp_submitted').limit(10)).all()
    if any(audit_status(e)=='valid' and e.mailbox_id==campaign.mailbox_id and (e.details or {}).get('refused_count')==0 for e in submissions):
        return 'smtp_submitted'
    # Exact evidence, not subject/address heuristics. Require configured current
    # chain/CRL and a signed reference + recipient, not outer header correlation.
    receipts=db.scalars(select(PecReceipt).where(PecReceipt.outbound_message_id==msg.id).order_by(PecReceipt.id).limit(receipt_limit)).all()
    for receipt in receipts:
        if receipt.receipt_type not in ('accettazione','avvenuta-consegna') or not receipt.recipient or receipt.recipient.casefold()!=row.email.casefold() or normalize_id(receipt.original_message_id)!=normalize_id(msg.internet_message_id):continue
        incoming=db.get(Message,receipt.receipt_message_id)
        if not incoming or incoming.direction!='inbound' or incoming.mailbox_id!=campaign.mailbox_id or not incoming.eml_sha256:continue
        try:
            path=resolve_eml(incoming.raw_path)
            if path.stat().st_size>MAX_BYTES:continue
            expected={'receipt_type':receipt.receipt_type,'original_message_id':msg.internet_message_id,'recipient':row.email}
            if verify_receipt_trust(path,expected,expected_sha256=incoming.eml_sha256)=='chain_crl_current_valid':return 'signed_receipt_current_trust'
            if verify_historical(path,receipt.id,expected,expected_sha256=incoming.eml_sha256)['historical']=='timestamp_chain_crl_valid':return 'signed_receipt_historical_trust'
        except (OSError,ValueError):continue
    return None


def reconcile_one(db,campaign,row,apply=False,receipt_limit=50):
    evidence=evidence_for(db,campaign,row,receipt_limit)
    if not evidence:return 'no_exact_evidence'
    if not apply:return 'candidate_'+evidence
    # Compare-and-set after evidence verification: never override a concurrent decision.
    result=db.execute(update(BulkRecipient).where(BulkRecipient.id==row.id,BulkRecipient.status=='unknown',BulkRecipient.message_id==row.message_id).values(status='submitted',error_type=None,finished_at=row.finished_at or datetime.now(timezone.utc)).execution_options(synchronize_session=False))
    if result.rowcount!=1:return 'state_changed'
    db.refresh(row)
    # Recover the outbound bookkeeping as well, without demoting any receipt-derived status.
    db.execute(update(Message).where(Message.id==row.message_id,Message.delivery_status.in_(['sending','unknown'])).values(delivery_status='submitted').execution_options(synchronize_session='fetch'))
    audit(db,'bulk.reconciled',mailbox_id=campaign.mailbox_id,message_id=row.message_id,
          details={'campaign_id':campaign.id,'recipient_id':row.id,'previous_status':'unknown','evidence':evidence,'smtp_replayed':False})
    db.flush()
    if campaign.status=='completed_with_errors':
        bad=db.scalar(select(func.count()).select_from(BulkRecipient).where(BulkRecipient.campaign_id==campaign.id,BulkRecipient.status.in_(['unknown','error','partial','pending','sending'])))
        if not bad:campaign.status='completed'
    return 'recovered_'+evidence



def automatic_reconciliation(db, *, after='', limit=5):
    """Bounded under the existing coordinator lock. No new send or network I/O.
    Rows without evidence are revisited on a later pass; cursor wraps.
    """
    rows=db.execute(select(BulkRecipient,BulkCampaign).join(BulkCampaign,BulkCampaign.id==BulkRecipient.campaign_id).where(
        BulkRecipient.status=='unknown',BulkRecipient.id>after,
        BulkCampaign.status.in_(['paused','cancelled','completed','completed_with_errors']))
        .order_by(BulkRecipient.id).limit(max(1,min(10,limit)))).all()
    recovered=0
    for row,campaign in rows:
        if reconcile_one(db,campaign,row,True,receipt_limit=3).startswith('recovered_'):recovered+=1
    db.commit()
    return (rows[-1][0].id if rows else ''),recovered

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--campaign-id',required=True);p.add_argument('--apply',action='store_true');p.add_argument('--limit',type=int,default=100);p.add_argument('--after',default='');a=p.parse_args()
    if not 1<=a.limit<=1000 or len(a.after)>36:p.error('Invalid bounds')
    counts={};last=a.after
    with worker_guard() as acquired:
        if not acquired:raise SystemExit('Worker busy; stop it for maintenance before reconciliation')
        with SessionLocal() as db:
            campaign=db.get(BulkCampaign,a.campaign_id)
            if not campaign:raise SystemExit('Campaign not found')
            if campaign.status not in ('paused','cancelled','completed','completed_with_errors'):raise SystemExit('Pause active campaign before reconciliation')
            rows=db.scalars(select(BulkRecipient).where(BulkRecipient.campaign_id==campaign.id,BulkRecipient.status=='unknown',BulkRecipient.id>last).order_by(BulkRecipient.id).limit(a.limit)).all()
            for row in rows:
                last=row.id;result=reconcile_one(db,campaign,row,a.apply);counts[result]=counts.get(result,0)+1
            if a.apply:db.commit()
            else:db.rollback()
    print({'mode':'apply' if a.apply else 'dry-run','counts':counts,'resume_after':last,'smtp_replayed':False})

if __name__=='__main__':main()
