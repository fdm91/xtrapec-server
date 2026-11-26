> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

## Beta.25 — Notifications and search

Use X to dismiss one notification, Dismiss all to hide all your currently authorized notifications, not just the current page. Mark all read remains available. Pages of 25, server totals; no deletion of PEC, audit or email/push jobs. Shared icon search fields; donations only in footer.

> **0.3.0-beta.24 — Development preview.** Disabled mailboxes are hidden and synchronization suspended; data and grants retained. Re-enable is administrative. Donate me does not change features/access. Historical receipt verification requires external evidence; uncertain sends are never automatically replayed.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: removed personal acknowledgement/offline-only filter; shared workflow unchanged. Disabled mailboxes hidden and access denied. Left-aligned contact suggestions and mobile record gap. Opt-in push reminder, permanent account dismissal, enable later in Preferences > Notifications > Web Push notifications. Bulk hidden globally when off.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Security contains Account protection (local password), Multi-factor authentication and Active sessions. View current session, declared browser, connection-peer IP (possibly proxy), sign-in and expiration. Refresh, revoke one other session or all others; Sign out terminates current session. Server rejects revoked sessions on subsequent requests. LDAP passwords are managed in the directory. Only select Remember me on a personal device: 30-day cookie, no saved password, MFA unchanged. System mail sends a notice after completed sign-in when enabled.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


> **Beta.16 — current update:** Inbox opens To manage. Managed/All states remain explicit filters. Opening PEC does not alter workflow; offline KPI appears after three primary failures and clears on recovery. [Full guide](identity-roles-030b16.md).

### Sent operator attribution — beta.13

## Beta.14 — Labels, colors and message filters

Inbox and Sent have server-side label, label presence, sender, recipient and subject filters; Sent also filters by provider/XtraPEC origin. See [Labels and filters](labels-filters-030b14.md).

Provider Sent messages are outgoing only, never managed/unmanaged. Historic imported provider messages have no known sending operator, while XtraPEC-authored outbound messages keep the actual operator ID.

### Beta.12: users, quotas and personal preferences (24 Nov 2026)

- Under **Users and groups > Users**, open the shared **Actions** popup for **Edit**, **Permissions**, **Disable** or **Enable**. Permissions opens a per-mailbox modal; LDAP identities remain directory-managed and the bootstrap owner is protected.
- The modal shows the actual effective MFA/passkey policy; ordinary users have no mandatory factor unless a global/user/group rule requires one. Administrators always require at least one strong factor.
- **Administration > Mailbox quotas > Check IMAP quotas** enqueues a real worker-managed `GETQUOTAROOT` request. Pending/checking/supported/unsupported/error are distinct; mailbox cards show the last known quota only.
- **Preferences** separately controls in-app notifications and email: new mail, assignments, sync errors, quota warnings, plus per-authorized-mailbox new-mail/assignment email opt-outs. Globally disabled SMTP channels cannot be re-enabled by user preferences. In controlled mailboxes, message emails go only to authorized assignees. "Mark all as read" only covers visible permitted notifications.
- Development source only: SQLite tests passed, real provider, PostgreSQL recovery and browser testing still pending. Original EML is never rewritten.


---

> **Beta.11 update:** Bulk sends appears in Workspace for users with the dedicated mailbox right. Audit now has collapsible advanced filters; sender names saved in personal contacts take priority. [UI guide](interface-audit-030b11.md).

## Beta.10 — Personalised bulk PEC

A mailbox manager can prepare and validate campaigns, then explicitly start individual PEC sends, pause or cancel pending items and export results. See [Campaign guide](bulk-campaigns-030b10.md). Bulk sending is disabled by default.

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# User guide

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

Sign in with a local account, choose **English** in Preferences or on the sign-in screen, and select a PEC mailbox. In **Inbox**, technical acceptance/delivery receipts are hidden by default; turn on *Show technical receipts in Inbox* if you need them. Search subject, sender, recipients and indexed text, filter by dates and read/unread status.

Open a certified message to read the **original** body inside `postacert.eml` directly; the transport envelope is retained as downloadable original EML. Message attachments can be downloaded individually or as ZIP. Download, reading, assignment and updates are subject to mailbox permissions and auditing.

In **Sent**, filter by status: Submitted, Accepted, Delivered, delivery failed or uncertain. In the sent message detail, the receipts section starts collapsed and can be expanded. Acceptance or delivery observed by XtraPEC is not independent signature validation. Use the certified provider for legal evidence.

Drafts and contacts are personal; rules and labels require mailbox management access. Original PEC attachments remain in their EML archives. New incoming messages are synchronized by one read-only IMAP worker. Alerts in this preview are in-app only.

### FIX2 — Address book pagination and WebAuthn compatibility

The private address book now shows **25 contacts per page**, using the server-provided total and the existing translated pagination controls. The browser WebAuthn adapter now models incoming JSON descriptor IDs as Base64URL strings and converts them into the binary `BufferSource` values required by `navigator.credentials`. Browser response encoding also preserves the offsets of typed-array views. No new visible labels were introduced: both the Italian and English localization catalogs were reviewed.

**Verification:** strict TypeScript compilation of the WebAuthn module and the mocked registration/authentication test (`node scripts/test_webauthn_encoding.mjs`) passed. The full Vite production bundle and real HTTPS passkeys remain unverified until the maintainer builds and tests the host images. No schema, API, Docker volumes or secrets change.


## Beta.4 — groups, permissions and passkeys

See [Identity, groups, LDAP and passkeys](identity-groups-ldap-030b4.md). Mailbox access is scoped to explicit user and group grants. WebAuthn passkeys require a matching secure HTTPS origin and RP ID.

## Beta.5 — message actions

See [Message operations](mailbox-operations-030b5.md) for operator notes, labels, history and batch operations.

## Beta.6 - actions and rich message preview

See [PEC message actions and audit](interface-actions-030b6.md) for per-row actions, batch from one item, safe HTML preview, label colors, and state history.

## Beta.7 — direct and bulk actions

[User guide for direct actions, bulk operations and EML ZIP export](bulk-actions-030b7.md). The old selected-message form has been removed; read-only access remains read-only.


## Beta.15 — Personalization and Design Policy

Cards and advanced filters use shared spacing; label color controls are compact. The sidebar logo may be customized by an administrator; copyright, version, Developed by FDM91 and original logo remain grouped on the right.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.


- [Advanced PEC and personal acknowledgement](advanced-pec-030b18.md)

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.

[Administrative impersonation](impersonation-040rc3.md) is separate from the real user session, does not modify messages or notifications, and attributes audit to the real administrator.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


### 0.7.1: passwords, statistics and signatures

After an admin-issued or reset password, complete required MFA and choose a different personal password before accessing PEC. Overview charts expose counts on hover/focus. Enforced signatures cannot be changed in Personalization.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update


Inbox → Actions (or reader), Reject assignment for the sole direct assignee or member of the sole assigned group. Controlled mailbox, effective read access, active non-read-only account and unmanaged message without an active reply lease (from 0.8.2, a recorded reply is allowed). No general workflow-write permission needed; no other privileges are granted. Required reason (max 1000 characters); message returns to unassigned. Encrypted audit reason is visible to authorized managers. Multiple independent assignees require manager intervention. Read-only impersonation cannot write.




## 0.8.2 update

In enterprise mode a rejected assignment remains unmanaged and unassigned. In Inbox (including Unassigned) and message details, administrators and users with effective manage permission on the controlled mailbox see a red **Rejected** badge instead of Unassigned. Hover, use Tab or tap the badge to read the operator's name (current display name, falling back to historical username) and reason. Full action history remains available for long reasons. Name and reason are plain text, not HTML. Ordinary operators never receive the field, including via API; read-only impersonation uses the effective identity's permissions. Shared mailboxes, private mode, receipts, sent mail, managed/spam messages and assigned messages do not show the badge. Reassignment, claim or explicit assignee change clears it; state/label-only rules do not invalidate the rejection. A new rejection shows the latest reason. Returning to unmanaged without reassignment may show it again. No additional workflow state; unassigned filters and counts are unchanged. A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.
