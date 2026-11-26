# Administration, monitoring and reliability — beta.21

## Consistent UI
One page heading, no decorative eyebrow. Contextual (i) beside complex field labels opens a short help dialog, dismissible with Escape or Close. Related action buttons align with the controls, not the labels; mobile can wrap. Other settings stay collapsible.

## Primary and secondary LDAP
In Administration → LDAP configuration, enter the primary DNS hostname or IP, e.g. `dc01.example.org`, and optionally `dc02.example.org` as secondary. Do not include `ldap://`, `ldaps://`, port or path in the host field; separate transport/port fields select LDAPS 636 or StartTLS 389. Both endpoints must serve the same directory with shared credentials, search scope and transport, with valid certificates for their names. Keep DNS names where required by TLS validation. Fallback is restricted to initial TCP unreachability; rejected binds and TLS failures do not trigger fallback. Login and synchronization use the same selector. Offline cache is considered only if already enabled/permitted and every configured endpoint is unreachable. It is not enabled automatically. Test login, sync, certificates and failover on a test directory.

## Monitoring and integrity
Administration shows a persistent panel, fetching immediately and every 30 seconds while the tab is visible. Manual refresh reads the latest backend snapshots, not new PEC connections or sends. Panel update time and actual per-mailbox IMAP check time are distinct. Green = recent successful access; red = at least three consecutive access failures; warning = degraded/stale; grey = never checked or paused. Unknown is not online. Worker, queues, database and audit are separate. Audit automatically samples the latest 100 events; manual verification uses bounded batches of at most 500 events. A successful sample is not a complete historical audit.

## Uncertain campaign recovery
During maintenance with an inactive campaign, stopped worker and verified backup, run `python -m app.cli.reconcile_campaigns --campaign-id ID` in the configured backend environment. Default dry-run; `--limit` (1–1000), `--after` for continuation; use `--apply` only after reviewing candidates. Recovers submitted bookkeeping only when exact individual message/recipient linkage and sealed SMTP evidence or matching signed receipt with current CA/CRL trust support it. No delivery claim, EML modification or retransmission. Unsupported rows stay uncertain. Current chain/CRL validation is not historical/legal validation.

## External audit checkpoint
Freeze all writers and stop the worker; run `python -m app.cli.audit_checkpoint create /private/checkpoint.json --writes-frozen` in the configured backend. New file only, permissions 0600. Retain an independent tamper/deletion-protected copy (e.g. WORM), outside the monitored database/system. Verify using `python -m app.cli.audit_checkpoint verify /private/checkpoint.json`; exit 2 on mismatch. Detects changed/deleted records relative to checkpoint cutoff, not authenticity before baseline; no qualified timestamp or protection against a key holder who can also replace the checkpoint. Preserve original application key; never store it in the checkpoint. No automatic export.

## PEC rules
Exact sender address, byte size and literal whole-word conditions. Not a reputation/statistical spam engine. Validate rules against test messages.

## Gates
Additive `019_ldap_monitoring`, nullable columns, no fabricated backfill. Keep one worker. Reproducible build, PostgreSQL/restore/load tests, real providers, historical certificate validity, distributed worker coordination, security assessment and full SPA validation remain pending. No automatic deployment/publication.
