> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

> **Current status — beta.29 candidate (2026-11-25):** beta.28 backend regression and isolated PostgreSQL smoke passed; residual HIGH/CRITICAL findings block publication. Beta.29 hardening is a source candidate pending build and acceptance. See [security](security.md) and [roadmap](roadmap.md). Earlier entries are historical.

> **Beta.27 evidence update (2026-11-25):** actual npm lockfile and image SBOMs received; npm audit clean, image vulnerability gate BLOCKED, PostgreSQL smoke evidence missing. See [roadmap](roadmap.md). planned repository: https://github.com/fdm91github/xtrapec.

[System requirements and capacity planning](system-requirements.md).

---

> **0.3.0-beta.27 — Development preview.** Readable backup UX, security policy, Vite 6.4.6, PostgreSQL and supply-chain acceptance harness. No public release; real lockfile, scans and PG acceptance remain open.

---

> **0.3.0-beta.25 — Development preview.** Shared search, footer-only donation, notification dismiss, opt-in audit retention and syslog TCP/TLS. Schema 022; integrated backup backlog, real validation pending.

> **0.3.0-beta.24 — Development preview.** Explicit mailbox actions, compact member tables, author-owned static Donate me, EML hash and validated TSR import, campaign claims, verified audit checkpoint succession, reputation preview and optional IMAP-only workers. Schema 021, real validation pending.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 development preview: group actions, trusted client IP, push reminder, local reputation, Exchange OAuth, historical evidence and audit archive. Real acceptance and RC1 remain pending.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Security is available to every account; Preferences contains personal appearance and notifications only.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


### Beta.12: users, quotas and personal preferences (24 Nov 2026)

- Under **Users and groups > Users**, open the shared **Actions** popup for **Edit**, **Permissions**, **Disable** or **Enable**. Permissions opens a per-mailbox modal; LDAP identities remain directory-managed and the bootstrap owner is protected.
- The modal shows the actual effective MFA/passkey policy; ordinary users have no mandatory factor unless a global/user/group rule requires one. Administrators always require at least one strong factor.
- **Administration > Mailbox quotas > Check IMAP quotas** enqueues a real worker-managed `GETQUOTAROOT` request. Pending/checking/supported/unsupported/error are distinct; mailbox cards show the last known quota only.
- **Preferences** separately controls in-app notifications and email: new mail, assignments, sync errors, quota warnings, plus per-authorized-mailbox new-mail/assignment email opt-outs. Globally disabled SMTP channels cannot be re-enabled by user preferences. In controlled mailboxes, message emails go only to authorized assignees. "Mark all as read" only covers visible permitted notifications.
- Development source only: SQLite tests passed, real provider, PostgreSQL recovery and browser testing still pending. Original EML is never rewritten.


---

> **Beta.10 source preview (24 November 2026), not publicly deployed:** [Personalised PEC campaigns](bulk-campaigns-030b10.md) and [MFA/passkey policies](strong-auth-policies-030b10.md). Real provider and recovery tests remain outstanding.

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# XtraPEC 0.3.0-beta.1 — English documentation

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

XtraPEC is an open-source, self-hosted web app for multiple Italian certified email (PEC) mailboxes. This is a **beta preview**, not a stable release and not a legally compliant digital-preservation system.

## Documentation in English

- [Original PEC display, receipt filters, search and language rules](pec-originale-localizzazione-030.md)
- [Installation and safe upgrades](installation.md)
- [User guide](user-guide.md)
- [Administrative guide](administration.md)
- [API notes](api.md)
- [Security, backup and rollback](security.md)
- [Remaining roadmap](roadmap.md)

The source is MIT licensed. SMTP submission is not proof of PEC acceptance/delivery. Receipt signatures are not yet verified. Italian is available via the navigation menu.


## XtraPEC 0.3.0-beta.4

User/group scoped mailbox permissions, protected bootstrap owner, LDAP/LDAPS manual sync and auth, passkey HTTPS-origin diagnostics. See docs/RELEASE_NOTES_0.3.0-beta.4.md and localized identity guides.

## XtraPEC 0.3.0-beta.5

[Message operations, labels and rules](mailbox-operations-030b5.md). Source beta only; Docker build and deployment unverified.

## XtraPEC 0.3.0-beta.6

[Actions, labels, safe HTML and audit](interface-actions-030b6.md). Development beta: source tests passed; full Docker/browser validation pending.

## XtraPEC 0.3.0-beta.7

[Direct per-message actions, bulk actions and selected EML ZIP export](bulk-actions-030b7.md). Source beta only, not deployed or published.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.

**0.4.0-rc.3 (development):** [administrative impersonation with TOTP/passkey](impersonation-040rc3.md). Cumulative checkpoint, not approved for deployment or publication.


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update

[Rules, assignments and reports 0.8.1](changes-081.md), development candidate.


## 0.8.2 update

[0.8.2](changes-082.md) — development candidate, unchanged schema 036.
