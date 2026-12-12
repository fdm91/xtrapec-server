# Acceptance and version limitations

## Acceptance checklist

| Area | Expected test | Required outcome |
|---|---|---|
| Installation | Fresh integrated/external DB, migration and health | PASS for distributed topology |
| Compatibility | Previous schema on clone → `036_rule_run_reports` | PASS, data/EML/key preserved |
| Identity | Local, LDAP TLS, MFA, passkey, reset | PASS with actual applicable browsers/providers |
| ACL | Full/controlled, negative grants, API/download | No cross-user/mailbox leaks |
| PEC | IMAP, folders, SMTP, receipts, uncertain sends | PASS with authorized mailbox/recipients |
| Workflow | Assignment, rules, signatures, campaigns, locks | PASS and audit verified |
| Backup | Complete copy + isolated restore | PASS with hashes and measured RPO/RTO |
| Operations | Resources, queues, logs, notification, mobile | PASS within profile |
| Security | Exact-image scan, hardening and review | No unresolved blocking findings |
| Docs | IT/EN, commit, online version, verified examples | PASS before GitHub/Docker Hub |

Record version, commit, digest, environment, timestamp, evidence and limits for each test. SQLite/fixture browser PASS does not prove real PostgreSQL, providers or browser. Historical checks do not prove current release. Candidate QA is distinct from site-specific acceptance.

## Status

This manual covers 0.8.2 source; it does not certify stable/public release. Adapted Compose acceptance, screen-by-screen review, security and explicit approval are required before public distribution. Never send real data in demo or unapproved instances. Historical manuals remain available once published as reviewed snapshots.

## Operator manual editorial acceptance

On test installation of exact version run tutorial with distinct accounts and synthetic data: login/password change, search/filters, detail/EML, reply/draft, routing, claim, receipts, campaign if enabled, alerts and audit. Check actual allowed/denied outcomes and error recovery, not merely button existence. In 0.8.2 add reject assignment and history preview/apply; do not test these in 0.7.1. Capture authentic IT/EN screenshots only with synthetic data. Record version, role, test and discrepancies per chapter; do not approve unproven behavior. HTML generation and source verification do not replace real UI, provider, security or restore acceptance. Keep preview private; public gate fails closed.

## REV2-specific acceptance

The maintainer reports acceptance of the 0.8.2 REV2 candidate. Retain the actual report and image IDs before attesting gates; earlier local evidence was 37 targeted passes and one skip for missing LDAP dependency. Expected runner counts are not actual results. In the lab test rejection of a replied but unhandled PEC, a two-member group, read-only denial, active lease denial, new assignment, direct/group manager badge and retention removal; check zero preview, XLSX, cancellation and partial results. Verify no additional sends were created. Maintainer acceptance alone does not certify every public gate, commit or registry digest.
