> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

## Beta.27 — Readable backup details

Plan name and category count are separate; expand Backup contents for the complete list. Destination/profile and schedule/timezone use separate lines. History separates name/date, operation, state and size. Details show structured labels and values, categories, wrapped hashes/errors and unavailable duration/size as a dash. No job, schema or retention changes.

---

## Beta.25 — Audit log and syslog

Administration > Audit log and syslog: 0 or 184–36500 days, default 0, explicit confirmation, audit-only expiry. Host, port, TLS or TCP, connection test before save. Monitoring includes collector, queue, last check/send and expiry; no DB tile. Donations only static footer, no admin setting. New redundant admin group/mailbox/message assignments rejected with notice. Disabled mailboxes orange. See Security and Roadmap for constraints and backup plans.

> **0.3.0-beta.24 — Development preview.** Mailbox danger Disable next to Test connections with confirmation; primary Enable, immediate active-only patch separate from form. Users, Groups, PEC roles in order; compact member dialog table. Static author-owned Donate me, no admin setting. Sender reputation preview uses unsaved lists. Exchange OAuth2 requires Bearer token and TLS.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: admin-only mailbox Disable checkbox hides workspace and stops new sync. Groups list with separate Edit (local), Assigned users and Permissions dialogs; LDAP directory-managed; User/Admin editable global roles, legacy conversion explicit. Client IP: direct or trusted actual XFF proxies (NPM and web), test before saving; never trust client networks. X-Real-IP only if overwritten with true client. Local sender allow/block lists, optional donation HTTPS URL. Exchange Online OAuth2 SMTP: Tenant/Client/secret, SMTP.SendAsApp, authorized Exchange service principal and sender.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Administration > Session settings: absolute ordinary TTL 1–43200 minutes, applies to new logins. Show Remember me and preselect Remember me are separate and initially off. A permitted, checked Remember me overrides the ordinary TTL for 30 days. Disabling it revokes persistent sessions. Use cautiously on shared devices; MFA remains enforced. Sign-in email uses enabled system-mail outbox, not PEC SMTP.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


> **Beta.16 — current update:** Users and groups: reusable scoped role templates, six-right matrix, local/LDAP profiles and LDAP cache revocation. [Full guide](identity-roles-030b16.md).

### Beta.13 — folder discovery and external archive

## Beta.14 — Folder mappings and label repair

Folder mapping and external archive settings use shared padded cards. Managers can reconcile auto-generated beta.13 labels in bounded batches without changing IMAP UIDs or original EML. Label colors may be edited in Labels and rules; see [Labels and filters](labels-filters-030b14.md).

Map main IMAP folders as Inbox, Sent or incoming with automatic labels. An optional separate external archive requires dedicated IMAP credentials (no SMTP), at most one per PEC account. See [IMAP/archive guide](imap-folders-external-archive-030b13.md).

### Beta.12: users, quotas and personal preferences (24 Nov 2026)

- Under **Users and groups > Users**, open the shared **Actions** popup for **Edit**, **Permissions**, **Disable** or **Enable**. Permissions opens a per-mailbox modal; LDAP identities remain directory-managed and the bootstrap owner is protected.
- The modal shows the actual effective MFA/passkey policy; ordinary users have no mandatory factor unless a global/user/group rule requires one. Administrators always require at least one strong factor.
- **Administration > Mailbox quotas > Check IMAP quotas** enqueues a real worker-managed `GETQUOTAROOT` request. Pending/checking/supported/unsupported/error are distinct; mailbox cards show the last known quota only.
- **Preferences** separately controls in-app notifications and email: new mail, assignments, sync errors, quota warnings, plus per-authorized-mailbox new-mail/assignment email opt-outs. Globally disabled SMTP channels cannot be re-enabled by user preferences. In controlled mailboxes, message emails go only to authorized assignees. "Mark all as read" only covers visible permitted notifications.
- Development source only: SQLite tests passed, real provider, PostgreSQL recovery and browser testing still pending. Original EML is never rewritten.


---

> **Beta.11 update:** System SMTP, campaign enablement and strong-auth policies are grouped under Administration. Local users have Actions (edit, disable, enable), and bulk campaigns require a dedicated mailbox user/group permission. [Full UI guide](interface-audit-030b11.md).

## Beta.10 — Campaigns and authentication policies

Bulk PEC campaigns require explicit administrator opt-in; see [Campaigns](bulk-campaigns-030b10.md). Global, user and group MFA/passkey enforcement is described in [Authentication policies](strong-auth-policies-030b10.md). Source-level preview only.

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# Administration

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

Configure one or more PEC mailboxes in the web UI with TLS-enabled IMAP/SMTP server details, usernames and credentials. Provider credentials are encrypted using `APP_ENCRYPTION_KEY`; preserve this key in a password manager. Initial-history policy must be chosen when creating a mailbox: manage all pre-existing mail, only mail through a selected inclusive date, or none.

Access can be shared or controlled; managers may assign controlled-access messages to eligible users. Local roles are admin, manager, operator, readonly. LDAP, security groups, custom roles and group assignments are **not yet supported**.

For operational safety use only one IMAP worker. Check per-mailbox sync errors, disk usage, PostgreSQL/EML backups, and audit CSV permissions. To inspect already-imported PEC bodies in search, first verify backups and then follow the [optional historical reindex procedure](pec-originale-localizzazione-030.md).

API bearer tokens have mailbox-specific read/download/send scopes and are shown only once. Use HTTPS and keep tokens out of logs.


## Beta.4 — groups and LDAP

See [Identity, groups, LDAP, and passkeys](identity-groups-ldap-030b4.md) for user/group mailbox permissions, directory sync and protected owner.

## Beta.5 — labels and permissions

See [Message operations](mailbox-operations-030b5.md). All mutations require mailbox-specific permissions.

## Beta.6 - searchable grants and audit

See [PEC message actions and audit](interface-actions-030b6.md). The mailbox permission editor shows existing user/group grants and supports server-side search; audit CSV can filter by one user or multiple authorized mailboxes. Follow the mandatory CSS contract.

## Beta.7 — batch EML and audit

Single-message and multi-message actions share the permission-checked batch API. The new selected-original-EML ZIP export validates all 50-or-fewer authorized messages and a 100 MiB limit, records audit events and deletes the transient archive after streaming. [User workflow](bulk-actions-030b7.md).


## Beta.15 — Personalization and Design Policy

Administration > Personalization (directly above Preferences): admins may upload/reset the sidebar logo, static PNG/JPEG/WebP up to 1 MiB and 1600×600. The footer remains official XtraPEC attribution.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.


- [Global theme, login and LDAP administration](advanced-pec-030b18.md)

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.

Use [Impersonate user](impersonation-040rc3.md) to inspect effective ACLs with a fresh administrator TOTP/passkey and read-only access.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


### 0.7.1: administrative actions

Verify TOTP/passkey immediately after choosing Impersonate, Reset password, Reset MFA, Disable or Delete; input forms appear only after MFA. Single-use proof lasts up to 90 seconds. Share temporary passwords securely; users must replace them at next login.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update


Open Rules and select an authorized controlled mailbox. Actions → Edit fills the existing creation card, renames it Edit rule and scrolls/focuses it. Add AND/OR, negate conditions, edit groups, priority and actions in the same form; Save changes preserves the rule identity; Cancel leaves edit mode. Existing server validation remains. Localized descriptions preserve Boolean meaning: NOT(AND) means not all conditions are true, not that all are false.

Message size accepts B, KB, MB or GB, converted to integer bytes: 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Operators: equal (`equals`), greater (`gt`), less (`lt`), greater or equal (`gte`), less or equal (`lte`). Existing byte thresholds and operators retain their meaning; units are UI-only. Active authorized Admin accounts are valid historical rule targets; manual assignment policy is unchanged.

## Run now
1. Select Run now from a rule's Actions. Previously assigned, handled, spam or replied-to messages are protected by default; explicitly opt in to include them. Technical receipts and replies in progress remain excluded. The combined worker must be running.
2. Calculate preview only scans existing inbound messages in the selected mailbox. Progress displays scanned/initial total and matching messages. The initial count is a snapshot; concurrent deletions can reduce the scan. No PEC, assignments or states are changed in preview. Zero matching changes automatically completes, shows a notice and releases the mailbox. Nonempty preview waits for confirmation for up to 30 minutes.
3. Confirm application requires the exact count and rechecks current ACL, rule and per-message state. Execution progress uses changed/skipped/failed outcomes over matching messages. Cancelling does not revert committed changes. Expected per-message errors use savepoints; global errors stop the job. Changed/missing messages are skipped. No PEC sending or mass notification fanout.
4. Bottom-right text badges: running (blue), completed (green), warnings/errors (amber), failed (red), awaiting confirmation, queued, cancelled and expired. Preview cancellation has no message effects. The worker repairs legacy zero-result ready previews; existing 035 executions do not receive fabricated historical reports.
5. Download Excel report is available for new confirmed terminal runs. Native XLSX Summary/Results, run/rule/mailbox references, UTC timestamps, counters, message IDs, outcome/reason/code and unprocessed messages after cancellation/fatal stop. No message body, attachments, subject or sender/recipient addresses. Strings are explicitly text cells, never formulas. Download generated on request, only by run owner with current mailbox permissions, audited and not publicly shared. Terminal jobs expire after seven days; no permanent report archive. Download before expiry and handle the file confidentially.

## Reject assignment
Inbox → Actions (or reader), Reject assignment for the sole direct assignee or member of the sole assigned group. Controlled mailbox, effective read access, active non-read-only account and unmanaged message without an active reply lease (from 0.8.2, a recorded reply is allowed). No general workflow-write permission needed; no other privileges are granted. Required reason (max 1000 characters); message returns to unassigned. Encrypted audit reason is visible to authorized managers. Multiple independent assignees require manager intervention. Read-only impersonation cannot write.




## 0.8.2 update

In enterprise mode a rejected assignment remains unmanaged and unassigned. In Inbox (including Unassigned) and message details, administrators and users with effective manage permission on the controlled mailbox see a red **Rejected** badge instead of Unassigned. Hover, use Tab or tap the badge to read the operator's name (current display name, falling back to historical username) and reason. Full action history remains available for long reasons. Name and reason are plain text, not HTML. Ordinary operators never receive the field, including via API; read-only impersonation uses the effective identity's permissions. Shared mailboxes, private mode, receipts, sent mail, managed/spam messages and assigned messages do not show the badge. Reassignment, claim or explicit assignee change clears it; state/label-only rules do not invalidate the rejection. A new rejection shows the latest reason. Returning to unmanaged without reassignment may show it again. No additional workflow state; unassigned filters and counts are unchanged. A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.
