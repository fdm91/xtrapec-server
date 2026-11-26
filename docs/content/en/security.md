> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

> **Current status — beta.29 candidate (2026-11-25):** beta.28 backend regression and isolated PostgreSQL smoke passed; residual HIGH/CRITICAL findings block publication. Beta.29 hardening is a source candidate pending build and acceptance. See [security](security.md) and [roadmap](roadmap.md). Earlier entries are historical.

> **Beta.27 evidence update (2026-11-25):** actual npm lockfile and image SBOMs received; npm audit clean, image vulnerability gate BLOCKED, PostgreSQL smoke evidence missing. See [roadmap](roadmap.md). planned repository: https://github.com/fdm91github/xtrapec.
---

## Beta.27 — Policy and preliminary review

Bilingual SECURITY.md, enable private GitHub reporting; Vite 6.4.6 for [GHSA-p4f5-76q4-ffq7](https://github.com/vitejs/vite/security/advisories/GHSA-p4f5-76q4-ffq7), loopback-only dev/preview. Incomplete declared inventory, real lockfile and actual image scanning gate pending. No compliance attestation; hardening and final assessment next.

---

## Enterprise logging and Italian security requirements (beta.25)

Italian Legislative Decree 138/2024 art.24 transposes NIS2. ACN determination 379907/2025 annexes 1/2 PR.PS-04 requires recording remote/privileged access, securely available and preferably centralized security logs and documented risk-based retention; PR.DS-11 covers protected backups, offline copies for relevant systems and recovery verification. Italian DPA decision 27 Nov 2008 docweb 1577499 §4.5 requires at least six months for system-administrator access logs where applicable, not all application logs. ISO/IEC 27001:2022 is an organizational risk-based ISMS standard, not a universal retention period. See Italian guide for source links. Review sector-specific obligations, privacy minimization and legal holds. 184 days is the app's conservative floor, default 0 (no automatic deletion), 365 a recommendation subject to approved policy.

Admin > Audit log and syslog: bounded expiry and signed proofs; preserve pending export/uncertain-send evidence, no retroactive export. TLS certificate/hostname checked, TCP plaintext only on protected network, optional CA file read-only in API/worker. Configure rsyslog RFC5424 with octet-counted TCP/TLS, secure independent disk queues, access, capacity, retention, dedup stable event IDs and actual storage verification. GUI test only connects. A successful send is not proof of durable collector storage; retries may duplicate. Metadata only, no PEC content/secrets. Monitor queue and last check/send, no database tile. Independent authenticated archive and proof of authorized expiry are not immutable storage. Legal hold currently requires disabling expiry, granular holds remain backlog. Complete coverage of infrastructure/application security events, synchronized clocks, SIEM alerts, incident process, secure independent backup/restore tests, patch/supply-chain management, RBAC and security review before asserting compliance. No certification of application or organization.

> **0.3.0-beta.24 — Development preview.** Author-owned donation link cannot be changed via UI/API. Hash and trust snapshots, verified non-overwriting external TSR import, no backdating. Verify previous checkpoint before succession. Single EML binding, CAS and no SMTP replay; experimental PG IMAP-only workers pin the lock to a non-reconnectable physical connection. Bearer/TLS required. Real validation remains pending.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: accept forwarded headers only from explicit trusted peers, XFF right-to-left, no Uvicorn automatic header trust, no historical rewrite. Preserve legacy restrictions until explicit conversion. Exact ID set HMAC checkpoint, independent protected storage; no retrospective authentication of legacy rows. Historical verification requires external RFC3161 and trusted PEC/TSA CA/CRL. Real security/PG/provider gates open.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Server-side absolute session expiry, production HTTPS Secure HttpOnly session cookie, SameSite Strict and CSRF. Explicit Remember me only when permitted, 30-day ceiling, no rolling extension or MFA bypass. Initial required enrollment remains ordinary limited session. Disabling Remember me revokes persistent sessions; password change revokes other sessions/challenges, ordinary TTL updates are prospective. Localized security_login outbox email only after completed authentication/enrollment; no tokens/links. Reauthorize account and email at dispatch; no automatic replay on uncertain send. Peer IP and declared user-agent are not proof of device identity; legacy unknown; no arbitrary trusted forwarding headers or geolocation. Protect DB metadata.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


> **Beta.16 — current update:** LDAP cache off, up to 24 hours, strong factor required, no fallback on bind/TLS denial. Custom roles cannot elevate to admin; download/workflow ACL enforced server-side. [Full guide](identity-roles-030b16.md).

### External archive security — beta.13

## Beta.14 — label integrity and filtering

Automatic labels are repaired without altering UID cursors, EML or manual labels; manager color updates are audited. Message and campaign filters enforce the effective server-side ACLs before pagination. Real PostgreSQL/provider and browser integration tests remain pending.

A dedicated IMAP-only password is encrypted at rest, never returned in API responses; identity changes with historic UID mappings are blocked. Preserve Fernet key and back up DB+EML together; verify a PostgreSQL clone migration before deployment.

### Beta.12: users, quotas and personal preferences (24 Nov 2026)

- Under **Users and groups > Users**, open the shared **Actions** popup for **Edit**, **Permissions**, **Disable** or **Enable**. Permissions opens a per-mailbox modal; LDAP identities remain directory-managed and the bootstrap owner is protected.
- The modal shows the actual effective MFA/passkey policy; ordinary users have no mandatory factor unless a global/user/group rule requires one. Administrators always require at least one strong factor.
- **Administration > Mailbox quotas > Check IMAP quotas** enqueues a real worker-managed `GETQUOTAROOT` request. Pending/checking/supported/unsupported/error are distinct; mailbox cards show the last known quota only.
- **Preferences** separately controls in-app notifications and email: new mail, assignments, sync errors, quota warnings, plus per-authorized-mailbox new-mail/assignment email opt-outs. Globally disabled SMTP channels cannot be re-enabled by user preferences. In controlled mailboxes, message emails go only to authorized assignees. "Mark all as read" only covers visible permitted notifications.
- Development source only: SQLite tests passed, real provider, PostgreSQL recovery and browser testing still pending. Original EML is never rewritten.


---

> **Beta.11:** all existing grants migrate to `can_bulk_send=false`; worker rechecks permission before sending. The owner cannot be disabled, private contacts are not exposed to other users, and EML original headers remain untouched.

## Beta.10 — bulk PEC and MFA security

Bulk sending is disabled by default. SMTP attempts are persisted before network I/O, and uncertain outcomes are not retried automatically. Global/user/group factor requirements are cumulative, and factor enrolment is limited to a restricted session. Production deployment requires HTTPS/WebAuthn, PostgreSQL restore and real-provider integration tests. [Campaigns](bulk-campaigns-030b10.md) · [Policies](strong-auth-policies-030b10.md).

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# Security, backup, limitations and rollback

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

Require HTTPS, private database networking, TLS provider connections, restricted secrets and scoped access. The IMAP worker is read-only and must have one replica. Only the original MIME is stored as legal evidence; XtraPEC does not replace a compliant digital preservation provider.

The beta displays embedded `postacert.eml` as **sanitized plain text** and never executes remote HTML or scripts. Inbound technical receipts are hidden from the UI by default, **not deleted**. Observed delivery statuses are not cryptographically signed or independently verified.

For upgrades, stop only the XtraPEC worker, prevent concurrent sends, preserve PostgreSQL, the EML volume and unchanged Fernet secret, and verify backups through a restore drill. Source builds happen under `/opt/xtrapec/` but backups are stored independently under `/opt/xtrapec-backups/`.

The optional historical reindex defaults to dry-run, modifies only parsed message body/preview upon explicit `--apply`, and requires backup. Never run `docker compose down -v`, indiscriminately prune shared Docker resources, or downgrade the live schema to recover from an incident.


## Beta.4 — authorization

See [Group ACLs and LDAP](identity-groups-ldap-030b4.md): deny by default, backend-enforced group grants, verified-TLS LDAP, protected owner.

## Beta.5 security

Mandatory managed-note validation and read-only authorization are enforced server-side. Additive migration `007_shared_labels` requires backup and PostgreSQL testing.

## Beta.6 - isolated MIME HTML

Render only server-sanitized HTML inside a sandboxed iframe with restrictive CSP, no scripts, forms or remote loads. Keep original MIME unmodified. Never render untrusted HTML directly in React DOM. All audit and conversation operations must pass server-side ACL checks.


## Beta.15 — Personalization and Design Policy

Admin-only authenticated CSRF-protected branding writes; Pillow re-encodes allowed static raster content to PNG, strips metadata, rejects SVG/HTML/remote URLs and enforces 1 MiB/1600×600. PNG response is authenticated and nosniff. DB backup includes logo.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.


- [CMS integrity versus trust](advanced-pec-030b18.md)

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.

## RC2 residual risk review

Original scan reports remain intact; occurrence-specific evidence and explicit review are bound to image digest. Applicable or unknown findings, stale or incomplete evidence and missing mandatory fixes block release. Review OpenSSL CMS/CRL advisories even at lower severity. Synthetic tests do not establish regulatory compliance or absolute security.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.

[Administrative impersonation](impersonation-040rc3.md): single-use TOTP/passkey, ≤15-minute lifetime, real ACLs, no target token, writes blocked, actual actor audited and fail-closed expiry/revocation.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


### 0.7.1: temporary credentials

Persistent flag enforced by APIs, complexity policy and no remember me. MFA precedes password replacement. Administrative proof starts before forms, is consumed atomically and expires within 90 seconds. Never store proof/password in browser storage.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update

Run reports require owner and current ACL, audited downloads, minimized content and seven-day expiry. No Excel formulas or public URL. Reject own assignment only. See [0.8.1 guide](changes-081.md).


## 0.8.2 update

`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.



### 0.8.2 REV2 — rejection eligibility

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded. `can_reject_assignment` and the existing POST reject-assignment endpoint share the same eligibility; HTTP 409 for an active lease, 403 for forbidden rejection. No database or ACL expansion.
