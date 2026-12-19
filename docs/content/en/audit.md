# Audit, syslog and checkpoints

## Review and export

Administrators open Audit and restrict date range, actor, mailbox, action and message ID. Operators/managers see only authorized events. Audit distinguishes human, token and worker actors; correlate timestamp, message ID and actor during investigations rather than subject alone. Export only necessary scope to protected storage; never put secrets in tickets.

## Retention and forwarding

Administration → Log and syslog: define audit retention according to policy and obligations, separate from PEC deletion. 0 retains audit; UI range is 1–36500 days. Review before enabling expiry. Configure syslog host/port/TLS or TCP transport; prefer TLS with verified CA. Test connectivity and monitor backlog and last send. External checkpoints aid tamper detection but do not establish legal certification or protection against full host compromise. Store them separately with write protection.

## Further reference


## External audit checkpoint
Freeze all writers and stop the worker; run `python -m app.cli.audit_checkpoint create /private/checkpoint.json --writes-frozen` in the configured backend. New file only, permissions 0600. Retain an independent tamper/deletion-protected copy (e.g. WORM), outside the monitored database/system. Verify using `python -m app.cli.audit_checkpoint verify /private/checkpoint.json`; exit 2 on mismatch. Detects changed/deleted records relative to checkpoint cutoff, not authenticity before baseline; no qualified timestamp or protection against a key holder who can also replace the checkpoint. Preserve original application key; never store it in the checkpoint. No automatic export.

## Reconstruct event and verify export

In Audit log narrow time, mailbox, user and event type; use PEC ID when known to distinguish identical subjects. Open detail for event code, description and actor reference; do not automatically attribute historical data to current username. Export only necessary interval, store CSV securely and check filters/counts. Repeat with manager and reader to confirm authorized scope; filters do not increase visibility. Read/download events describe app activity, not PEC outcome. For seals check snapshots and samples, not infer entire archive integrity from a few valid events. On mismatch preserve evidence and involve security owner; never rewrite audit or reseal to eliminate warning. See [operator support](operator-support.md) and [logging](logging-settings.md).

## Rejection and run reports

`message.assignment_rejected` stores the reason in encrypted audit details. Badge projection considers up to 32 relevant recent events per PEC and respects retention; it is not a permanent new registry. `rule.run_report_downloaded` audits report downloads with run ID. Reports do not replace audit or receipts and must be stored under applicable permissions.

In the 1.1.0 candidate, contextual audit actions start the existing filtered audit workspace on the exact message or actor ID. Reply and forward events on the original message distinguish an SMTP attempt, acceptance, partial acceptance and an unconfirmed outcome. They do not prove certified delivery.
