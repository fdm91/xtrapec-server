# Architecture — XtraPEC 0.7.1

The platform uses a React frontend, FastAPI API, PostgreSQL persistence and asynchronous workers; mailbox credentials and PEC archive encryption retain their existing architecture. Additive schema 034 introduces users.password_change_required, false by default; enforced in current_user, auth serializer and integration token checks, reset/change locks. Signature bindings and defaults serialized on the mailbox. Backup 034 with legacy 033/032 import. See [changes in 0.7.1](changes-071.md) and [security](security.md).

## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update


Existing `/api/v1/workflow/mailboxes/{box_id}/rules/{rule_id}/preview`, `/rule-runs/latest`, `/rule-runs/{run_id}/confirm` and `/cancel` (relative to mailbox) retain their contract. Additional fields: `total` (integer or null for legacy), `confirmed_at` (timestamp/null), `failed_count` (integer), `error_code` (code/null), `report_available` (boolean). New GET `/api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it|en` (default it), session and run authorization; 409 if unavailable. `completed` with failures means completed with errors; `failed` indicates job stopped. No automatic replay. Additive `036_rule_run_reports` from `035_rule_runs`: four columns and `rule_run_results` table; no PEC rewrite. App backups accept compatible schema 035 and exclude transient jobs/reports, which are cleared on restore. Coherent physical backups include jobs. Finish/cancel active runs before freezing. No automatic downgrade; restore coherent data/images/config/keys and reconcile subsequent writes/sends.



## 0.8.2 update

`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.



### 0.8.2 REV2 — rejection eligibility

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded. `can_reject_assignment` and the existing POST reject-assignment endpoint share the same eligibility; HTTP 409 for an active lease, 403 for forbidden rejection. No database or ACL expansion.
