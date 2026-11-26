# XtraPEC 0.8.1 — Rules and assignments

Development candidate. Publication and production deployment remain blocked until verification and approved HTTPS documentation for the exact commit and image digests.

## Rule editor
Open Rules and select an authorized controlled mailbox. Actions → Edit fills the existing creation card, renames it Edit rule and scrolls/focuses it. Add AND/OR, negate conditions, edit groups, priority and actions in the same form; Save changes preserves the rule identity; Cancel leaves edit mode. Existing server validation remains. Localized descriptions preserve Boolean meaning: NOT(AND) means not all conditions are true, not that all are false.

Message size accepts B, KB, MB or GB, converted to integer bytes: 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Operators: equal (`equals`), greater (`gt`), less (`lt`), greater or equal (`gte`), less or equal (`lte`). Existing byte thresholds and operators retain their meaning; units are UI-only. Active authorized Admin accounts are valid historical rule targets; manual assignment policy is unchanged.

## Run now
1. Select Run now from a rule's Actions. Previously assigned, handled, spam or replied-to messages are protected by default; explicitly opt in to include them. Technical receipts and replies in progress remain excluded. The combined worker must be running.
2. Calculate preview only scans existing inbound messages in the selected mailbox. Progress displays scanned/initial total and matching messages. The initial count is a snapshot; concurrent deletions can reduce the scan. No PEC, assignments or states are changed in preview. Zero matching changes automatically completes, shows a notice and releases the mailbox. Nonempty preview waits for confirmation for up to 30 minutes.
3. Confirm application requires the exact count and rechecks current ACL, rule and per-message state. Execution progress uses changed/skipped/failed outcomes over matching messages. Cancelling does not revert committed changes. Expected per-message errors use savepoints; global errors stop the job. Changed/missing messages are skipped. No PEC sending or mass notification fanout.
4. Bottom-right text badges: running (blue), completed (green), warnings/errors (amber), failed (red), awaiting confirmation, queued, cancelled and expired. Preview cancellation has no message effects. The worker repairs legacy zero-result ready previews; existing 035 executions do not receive fabricated historical reports.
5. Download Excel report is available for new confirmed terminal runs. Native XLSX Summary/Results, run/rule/mailbox references, UTC timestamps, counters, message IDs, outcome/reason/code and unprocessed messages after cancellation/fatal stop. No message body, attachments, subject or sender/recipient addresses. Strings are explicitly text cells, never formulas. Download generated on request, only by run owner with current mailbox permissions, audited and not publicly shared. Terminal jobs expire after seven days; no permanent report archive. Download before expiry and handle the file confidentially.

## Reject assignment
Inbox → Actions (or reader), Reject assignment for the sole direct assignee or member of the sole assigned group. Controlled mailbox, effective read access, active non-read-only account and unmanaged message without recorded reply/active reply lease. No general workflow-write permission needed; no other privileges are granted. Required reason (max 1000 characters); message returns to unassigned. Encrypted audit reason is visible to authorized managers. Multiple independent assignees require manager intervention. Read-only impersonation cannot write.

## API and migration
Existing `/api/v1/workflow/mailboxes/{box_id}/rules/{rule_id}/preview`, `/rule-runs/latest`, `/rule-runs/{run_id}/confirm` and `/cancel` (relative to mailbox) retain their contract. Additional fields: `total` (integer or null for legacy), `confirmed_at` (timestamp/null), `failed_count` (integer), `error_code` (code/null), `report_available` (boolean). New GET `/api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it|en` (default it), session and run authorization; 409 if unavailable. `completed` with failures means completed with errors; `failed` indicates job stopped. No automatic replay. Additive `036_rule_run_reports` from `035_rule_runs`: four columns and `rule_run_results` table; no PEC rewrite. App backups accept compatible schema 035 and exclude transient jobs/reports, which are cleared on restore. Coherent physical backups include jobs. Finish/cancel active runs before freezing. No automatic downgrade; restore coherent data/images/config/keys and reconcile subsequent writes/sends.


> 0.8.2 note: recorded replies no longer block rejection; see changes-082.md.
