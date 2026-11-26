# Historical runs and Excel reports

Enterprise mode, controlled mailbox, authorized administrator or curator. The changes introduced in 0.8.1 are included in 0.8.2 REV2. Normal synchronization applies rules to new mail; Run now evaluates one rule against the existing inbound archive. This is not a bulk send and sends no PEC or mass notifications. The combined worker must be running.

## Prepare and edit a rule

1. Open **Rules and labels**, select mailbox and rule. Use **Actions → Edit**: the existing creation panel becomes Edit rule and receives focus. This does not create a new rule ID.
2. Set name, ascending priority, enabled state, conditions and actions. Add AND/OR groups and negation while editing as well. Read the human-readable description and grouping before Save changes. Cancel leaves edit mode without applying unsaved changes.
3. For message size choose value and B, KB, MB or GB: conversion is binary, 1 KB = 1024 B. The API stores an integer byte count. Operators `equals`, `gt`, `lt`, `gte`, `lte` mean equal, greater, less, greater or equal, less or equal. 2 MB is 2,097,152 bytes, not 2,000,000. Previously saved thresholds keep their meaning.
4. Example: (subject contains “contract” OR sender contains `contracts@example.invalid`) AND NOT subject contains “cancellation”. Verify a positive case and multiple negative cases, including a cancelled contract. NOT(AND) means not all conditions are true, not that all are false. NOT(OR) means none is true.
5. Select assignees, label or state consistent with responsibility. An active authorized administrator is a valid historical rule target; manual assignment policy is unchanged. Do not apply Handled merely because a keyword appears. Save and verify with synthetic data.

Skip subsequent rules stops normal inbound rule evaluation after a match, in ascending priority then ID order. It does not undo earlier actions. Run now does not run the other rules in the chain.

## Calculate a preview without modifying PEC

1. In an active rule's Actions select **Run now**. Check rule and mailbox. One active run per mailbox; if busy, wait or contact the authorized owner to finish the job.
2. Leave **Also include already assigned or handled PEC** unchecked for the first test. The default protects assigned, handled, spam and replied-to messages. Explicit inclusion may replace assignments/state of processed work: use only for a justified verified case. Technical receipts and replies in progress remain excluded. Being allowed to reject your own previously replied assignment does not alter these historical-rule protections.
3. Select **Calculate preview**. The worker scans existing inbound mail at the initial cutoff in batches; it does not resynchronize the provider. The preview panel shows scanned messages, initial total and affected messages. Affected means planned actual changes, not just matching conditions. Concurrent deletions can reduce the number scanned relative to the initial total.
4. Wait for terminal status or Awaiting confirmation. You can navigate away: the job persists server-side. Zero impact completes automatically without confirmation or execution report. If impact is unexpected, cancel preview, correct the rule and recalculate. Preview does not change PEC contents, assignments or state.

## Confirm and monitor outcomes

For a nonempty preview, use **Confirm application** within 30 minutes; confirmation includes the exact count. Check mailbox, rule, inclusion of previously processed mail and expected outcome first. The worker rechecks job ownership, rights, rule and each message's state. Changed or unavailable mail is skipped; expected per-message errors are isolated, while global errors stop the job. No new PEC is sent.

| Indicator | Meaning |
|---|---|
| Scanned messages | Preview scan completed so far |
| Affected messages | Planned actual changes at preview completion |
| Changed messages | Applied and committed changes |
| Skipped messages | No longer eligible, changed, unavailable or another recorded cause |
| Failed messages | Individual processing error, without undoing prior successes |
| Unprocessed messages | Remaining after cancellation or stop; affected minus changed/skipped/failed |

Illustrative example: 240 scanned, 18 affected, 14 changed, 2 skipped, 1 failed and 1 unprocessed if stopped. Check 14+2+1+1=18. Do not add affected to scanned. Queued and Running are not terminal outcomes; Completed with warnings indicates skips, Completed with errors indicates failures, Failed indicates the job stopped. Cancelled and Expired do not imply rollback. Cancelling before confirmation changes no PEC; after confirmation it stops future batches, not committed work. Do not blindly rerun the whole rule after a stop. Review individual outcomes and recalculate only after resolving the cause.

## Download and read the Excel report

For new confirmed terminal runs, the panel provides **Download Excel report**. The run owner must retain current manage permissions on the mailbox; being another administrator is not enough. The XLSX is generated on demand, with Summary and numbered Results sheets. Summary includes identifiers, rule name, UTC times, state, counters and stop reason. Results includes message ID, outcome, reason and code, including unprocessed messages. String cells are text, never formulas; PEC subjects, sender/recipient addresses, bodies and attachments are not included. IDs remain confidential. The download is audited.

1. Download before expiry: terminal job data is kept for seven days. Do not wait until expiry to obtain an export required by your process.
2. Open the file with an XLSX-compatible tool. Verify run and mailbox IDs, times and counters. Filter Results for Failed/Skipped/Not processed; use reason codes for support. A Changed row is not evidence of PEC transmission or delivery.
3. Store the copy under organizational policy. The report is not an archive backup and is not reconstructed for previously confirmed legacy jobs lacking outcomes. If unavailable (HTTP 409), check status, confirmation, retention and version. Do not query internal database tables to reconstruct a missing report.

## Acceptance and maintenance

Finish or cancel active jobs before a migration. Application backup omits transient jobs/reports; coherent physical backup includes them, while application restore clears them. Schema 036 adds `total`, `confirmed_at`, `failed_count`, `error_code` and `rule_run_results`; no PEC rewrite. Test in the lab: zero impact, partial changes, concurrent state change, cancellation, rights revocation, XLSX text beginning with `=`, and no additional send. Measure runtime with your own archive; do not assume constant throughput. See [rules](workflow.md), [API](api.md), [backup](backup.md) and [acceptance](acceptance.md).
