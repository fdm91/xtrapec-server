# 0.8.2 — Rejected assignment visibility

Development candidate; unchanged schema `036_rule_run_reports`. No new settings, dependencies, volumes or message mutations.

## Operator and administrator
In enterprise mode a rejected assignment remains unmanaged and unassigned. In Inbox (including Unassigned) and message details, administrators and users with effective manage permission on the controlled mailbox see a red **Rejected** badge instead of Unassigned. Hover, use Tab or tap the badge to read the operator's name (current display name, falling back to historical username) and reason. Full action history remains available for long reasons. Name and reason are plain text, not HTML. Ordinary operators never receive the field, including via API; read-only impersonation uses the effective identity's permissions. Shared mailboxes, private mode, receipts, sent mail, managed/spam messages and assigned messages do not show the badge. Reassignment, claim or explicit assignee change clears it; state/label-only rules do not invalidate the rejection. A new rejection shows the latest reason. Returning to unmanaged without reassignment may show it again. No additional workflow state; unassigned filters and counts are unchanged. A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.

## API, confidentiality and performance
`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.

## Verification and upgrade
Use synthetic data to check rejection, administrator/direct and group manager access, operator/Read Only denial, reassignment/clear, retention, IT/EN list and detail, hover/focus/tap and inert text. Retain 0.8.1 images and coherent backup; no DB, network, environment or key changes. Build and test from the separate new SOURCE; do not update Portainer or publish until required gates pass. Application rollback to 0.8.1 does not require schema downgrade if configuration/data remain compatible; evaluate backup and subsequent writes on incident. No Personal, website, demo or NPM changes. Publication and production remain blocked until all gates, including reviewed HTTPS documentation bound to exact commit/digests.

## Changes introduced in 0.8.1 and retained in REV2

Rule and reporting improvements are cumulative. For rejection use only the REV2 procedure above and in the [dedicated guide](assignment-rejection.md).

## Rule editor
Open Rules and select an authorized controlled mailbox. Actions → Edit fills the existing creation card, renames it Edit rule and scrolls/focuses it. Add AND/OR, negate conditions, edit groups, priority and actions in the same form; Save changes preserves the rule identity; Cancel leaves edit mode. Existing server validation remains. Localized descriptions preserve Boolean meaning: NOT(AND) means not all conditions are true, not that all are false.

Message size accepts B, KB, MB or GB, converted to integer bytes: 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Operators: equal (`equals`), greater (`gt`), less (`lt`), greater or equal (`gte`), less or equal (`lte`). Existing byte thresholds and operators retain their meaning; units are UI-only. Active authorized Admin accounts are valid historical rule targets; manual assignment policy is unchanged.

## Run now
1. Select Run now from a rule's Actions. Previously assigned, handled, spam or replied-to messages are protected by default; explicitly opt in to include them. Technical receipts and replies in progress remain excluded. The combined worker must be running.
2. Calculate preview only scans existing inbound messages in the selected mailbox. Progress displays scanned/initial total and matching messages. The initial count is a snapshot; concurrent deletions can reduce the scan. No PEC, assignments or states are changed in preview. Zero matching changes automatically completes, shows a notice and releases the mailbox. Nonempty preview waits for confirmation for up to 30 minutes.
3. Confirm application requires the exact count and rechecks current ACL, rule and per-message state. Execution progress uses changed/skipped/failed outcomes over matching messages. Cancelling does not revert committed changes. Expected per-message errors use savepoints; global errors stop the job. Changed/missing messages are skipped. No PEC sending or mass notification fanout.
4. Bottom-right text badges: running (blue), completed (green), warnings/errors (amber), failed (red), awaiting confirmation, queued, cancelled and expired. Preview cancellation has no message effects. The worker repairs legacy zero-result ready previews; existing 035 executions do not receive fabricated historical reports.
5. Download Excel report is available for new confirmed terminal runs. Native XLSX Summary/Results, run/rule/mailbox references, UTC timestamps, counters, message IDs, outcome/reason/code and unprocessed messages after cancellation/fatal stop. No message body, attachments, subject or sender/recipient addresses. Strings are explicitly text cells, never formulas. Download generated on request, only by run owner with current mailbox permissions, audited and not publicly shared. Terminal jobs expire after seven days; no permanent report archive. Download before expiry and handle the file confidentially.


## Acceptance status

The maintainer reports acceptance of 0.8.2 REV2. This is not a stable publication: see [acceptance and limitations](acceptance.md) and [upgrades](upgrade.md). The portal identifies app version 0.8.2 and source revision REV2 separately.

## Release preparation

Updated IT/EN PWA checks and manual CI dispatch; application behavior is unchanged.

CI now resolves TypeScript from the frontend lockfile for checks launched from the repository root; no application changes.

The PostgreSQL CI smoke test also generates a valid ephemeral key for migration 032 without altering the migration chain.

Made the footer regression check independent of browser CSS serialization: desktop/mobile geometry and a negative control. No application layout changes.

PWA testing now uses a disposable non-incognito Chromium profile; installability remains a mandatory check and application protections are unchanged.

Candidate packaging: Python 3.13 Alpine with constrained dependencies; non-root Web on 8080; non-root PostgreSQL 17 without gosu. No functional changes, schema 036 unchanged. Tests separated from final runtime; new exact CI and security scans are mandatory.

## Legal clarification (documentation, 2026-12-03)

Clarified project independence, no affiliation with third-party marks, provision without warranties within applicable legal limits, and the distinction between the MIT license of original code and third-party component licenses. No functional, schema, dependency or license change; redistribution compliance must still be verified before publication.

## License collection (documentation, 2026-12-03)

Prepared upstream texts and preliminary notices in `LICENSES/` and `THIRD_PARTY_NOTICES.md` for the planned 0.8.3 release; original MIT license unchanged. Transitive dependency license texts, redistribution and corresponding-source duties remain to be verified. No runtime change or release approval.

### Collection for 0.8.3 (2026-12-03)

Collected root license texts of 238 Go modules, all six npm runtime package notices, and installed Python/Nginx notices. The versioned collection retains 328 distinct texts and component/version inventories. LGPL-3.0 `cloudsoda/sddl` statically linked into rclone requires corresponding source and rebuild/relink instructions. Other corresponding-source and native/system license obligations remain to be completed; collection is not redistribution approval. No runtime change.

### Source and notice collection update (2026-12-04)

The 0.8.3 private server candidate now has four locally staged source archives covering 82 exact Alpine runtime/inherited recipe revisions, 238 linked Go modules, retained additional Go build inputs and selected Python/native sources. The isolated rclone rebuild with a modified LGPL-3.0 library passed. A versioned supplemental collection preserves 504 original notice files (728 references) byte-for-byte; the exact upstream http_ece 1.2.1 MIT text is included separately, and et_xmlfile/openpyxl notices are in the supplement. No runtime change or public release. The source archives and notices must be reconciled against the exact first stable 1.0.0 artifacts and actually made available to recipients where required; native/embedded notice review and release delivery remain open.
