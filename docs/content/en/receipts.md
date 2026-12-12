# Receipts, delivery and uncertain sends

## Three states that must not be confused

A PEC sent by XtraPEC passes through SMTP and subsequently through provider PEC events. The software retains the EML and correlates recognized receipts when available. The SMTP call result, certified-provider acceptance receipt and recipient delivery receipt are different evidence. Certified delivery does not establish that a person read the message or completed a case.

| Technical state | Interpretation | Action |
|---|---|---|
| Sending (`sending`) | Attempt in progress, outcome not determined | Wait and check Sent; do not resend |
| Submitted SMTP (`submitted`) | SMTP acceptance of attempt recorded | Look for PEC acceptance and then delivery receipt |
| Accepted (`accepted`) | Acceptance receipt associated | Check recipient-specific delivery |
| Delivered (`delivered`) | Delivery receipts correlated | Check recipient details and originals |
| Delivery error (`delivery_error`) | Associated evidence of negative outcome | Read negative receipt and verify address/procedure |
| SMTP error (`error`) | Error recorded during attempt | Check details and provider status before deciding on another send |
| Partial (`partial`) | Different outcomes across recipients | Do not resend to everyone; verify each recipient |
| Uncertain (`unknown`) | Cannot reliably determine whether SMTP accepted | Reconcile with provider; no automatic retry |
| Imported (`imported`) | Message acquired from provider, no attested XtraPEC author | Inspect genuinely available historical receipts |

## Check a transmission step by step

1. Open **Sent**, select the sending mailbox and use subject, time interval and recipient to identify the exact transmission. If subjects match, verify date, references and actual recipients; do not rely on subject alone.
2. Open details and read delivery status and associated receipts. A multi-recipient PEC can have different receipts for each recipient. Consult recipient-specific summary; do not attribute one delivery receipt to everyone.
3. Read receipt type and certification information. Download original EML and relevant receipts if you have download rights. When authorized, use available receipt signature verification and read its result separately from correlation. Association is a technical relationship, not an attestation that signature, certificate chain and historical validity have all been verified.
4. If status remains submitted/accepted there is not necessarily an error: the worker may not yet have synchronized or correlated receipts. Check current mailbox status and consult again after normal synchronization. If receipts are missing, search Inbox including technical receipts and all statuses, within your authorization.
5. If you find a negative outcome, retain the EML and inform the responsible person. A new transmission must be a deliberate decision after checking address and prior outcome, not automatic replay.

## Examples: two recipients, three different cases

| Case | Evidence | Operational decision |
|---|---|---|
| A and B delivered | Separate associated receipts for A and B | Record outcomes and retain required receipts |
| A delivered, B error | Positive A and negative B evidence | Do not resend to A; investigate B with responsible person before a new send |
| A accepted, B uncertain | No conclusive evidence for B | Do not infer non-delivery to B; check provider |

Synthetic example: «Case P-104» sent to `department-a@example.invalid` and `department-b@example.invalid`. The first receipt relates only to A. Even if the summary shows a partial positive result, verification of B remains open. Do not close the case claiming all recipients received without checking individual evidence.

## Unassociated and historical receipts

Correlation uses metadata and identifiers, not simple subject-text matching. A receipt can synchronize before the original, belong to a transmission before installation, or have insufficient data. Not every message containing the words acceptance or delivery is a recognized technical receipt. Recognized receipts are normally hidden from operational Inbox and cannot be assigned or marked like ordinary cases.

To search, open Inbox, select mailbox, all statuses, include technical receipts and narrow dates/terms. Verify EML and actual message reference; if not automatically associated, request manager/admin analysis. Do not create a new PEC to generate a substitute receipt. For imported sends an absent internal author is normal; the imported original does not establish who used the provider.

## Reconcile an uncertain send

**Do not press send again or recreate the campaign.** Retain the draft and available originals. Collect authorized mailbox, timestamp, message ID, recipients, error class and status. Check Sent, available receipts and history. Manager/administrator should establish actual provider evidence of acceptance or non-transmission. Only after a documented conclusion consider sending again to an individual recipient who needs it. Disconnection, timeout or missing receipt is not justification for replay. Do not manually change technical state in the database.

## Technical verification and evidence

Available receipt and hash controls help identify anomalies and retain technical evidence. Signature and trust checks, where provided and configured, have limitations: they do not automatically guarantee historical-time validity, complete revocation checking or legally compliant preservation. For historical receipts inspect available evidence; absence of a historical hash does not attest integrity. Retain originals according to applicable procedures and involve document management when evidentiary assessment is required. See [security](security.md).
