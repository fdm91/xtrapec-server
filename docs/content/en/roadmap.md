> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

> **Current status — beta.29 candidate (2026-11-25):** beta.28 backend regression and isolated PostgreSQL smoke passed; residual HIGH/CRITICAL findings block publication. Beta.29 hardening is a source candidate pending build and acceptance. See [security](security.md) and [roadmap](roadmap.md). Earlier entries are historical.

**PostgreSQL QA (2026-11-25):** maintainer's full run built the runner, but `createdb` failed on the Unix socket before application testing. Likely cause: the readiness probe detected the transient initialization postmaster. QA script now waits for an authenticated TCP `SELECT 1`, uses TCP for all PostgreSQL administration, sets a connection timeout, and preserves diagnostic logs and state before cleanup. Shell syntax and the simulated-Docker success path passed; real PostgreSQL acceptance remains unverified. Run on a separate adequately provisioned lab host, never the live 2 GB VPS. No image or schema changes.

# Beta.27 — Consolidation and RC1 gates

The maintainer supplied the actual npm lockfile and QA archive. The lockfile matches the manifest (121 resolved entries, format 3, registry integrity fields). npm audit reports zero findings, not proof of absence of unknown vulnerabilities. The image scans generated actual CycloneDX SBOMs (frontend 121, API 166, web 72, PostgreSQL 51 components), but the HIGH/CRITICAL gate is **BLOCKED**: API 8 CRITICAL / 95 HIGH, web 0 / 1, PostgreSQL 1 / 26. Counts are package findings, not distinct CVEs. The PostgreSQL smoke directory is empty, so migration, clone, fault and load acceptance is unverified. No clean rebuild or production deployment was independently performed. Provider tests remain as reported by the maintainer. Public RC remains blocked pending remediation, repeat scans, PostgreSQL evidence, hardening and the compliance review.

Planned repository: https://github.com/fdm91github/xtrapec.

---

## Integrated backup and recovery — approved backlog (proposed beta.26)

**Not implemented in beta.25.** Required before RC1. Admin-only durable jobs, separate worker without Docker socket or host privileges; manual/daily schedule at configured local time and timezone, DST/overlap/backoff. Configuration-only logical versioned export of every administrative setting, local users/groups, roles/grants, mailbox credentials and mappings, preferences/rules/contacts, no PEC/EML, sessions/challenges/password cache, queued sends or audit history. Explicit MFA/passkey and API-token recovery/revocation policy. Authenticated encryption with separate recovery key, preserve application key for full restore, never log secrets. Existing-instance configuration restore must preserve messages/UIDs and report conflicts. SQL dump includes relational configuration; data-only recovery needs compatible identities/ACLs/mailboxes/schema and must refuse incompatible mappings. Complete recovery requires matched consistent PostgreSQL and EML/attachments snapshots and hashes, not SQL alone. Local configuration backups retention 1–7 days, list/download; temporary streamed full DB/EML download to admin workstation, delete after server transfer and TTL for failures (browser disk persistence cannot be proven). Remote dropdown config/data/both: host-mounted NFS/SMB volume, HTTPS S3-compatible multipart/object lock, SFTP with pinned host key, SharePoint Graph and Google Drive OAuth/service account scoped folders, credential encryption and test upload/readback; each adapter must be tested before claiming support. External retention >=1 days with no app cap or disabled, only own completed backups under managed prefix, protect last verified copy and immutable/legal-hold objects. Never mount arbitrary host paths from GUI. Restore with step-up, manifest/hash/version validation, stage and explicit authorization/freeze, rollback, no automatic sends or silent live overwrite. Monitor last/next status/size/destination, errors and restore-test date. Deduplicated global admin panel alerts and emails to active admins on scheduled failure, audit and recovery documentation. Define RPO/RTO, independent offline copies and periodic restore tests. No real backup transport or implementation claimed yet.

> **0.3.0-beta.24 — Development preview.** Current beta24 source: mailbox/dialog/order fixes, author-owned static Donate me (verified URL pending), historical evidence import/hash/signed correlation, optional separate IMAP workers and pinned PG locks, single EML binding/CAS, verified checkpoint succession, local reputation preview and OAuth hardening. Remaining: real PG lock/fault/500k/15k load, DB+EML restore, full build/lockfile/SPA, actual PEC/TSA/CRL and providers, security/CI/CD/public distribution/docs and pilot. No automated historical OCSP/timestamp acquisition, external reputation or proven HA. Do not promote RC1 until gates pass.

---

> **0.3.0-beta.23 — Development preview.** Current beta.23 source preview: requested UI/account changes, trusted IP, push prompt, local reputation, Exchange OAuth, optional donation URL/setup CLI, RFC3161 proof with explicit material, exact audit snapshot, bounded automatic reconciliation and local IMAP concurrency in one coordinator. Pending real provider and historical trust/acquisition/OCSP, external reputation if needed, independent storage, distributed PG fault/scale tests, build/lockfile/SPA, backup restore, security/CI/CD/public distribution/docs and pilot. Do not promote to RC1 until gates pass.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Beta.22 source adds requested UI/session features. Full build with versioned lockfile, actual SPA across roles/themes/languages, real PostgreSQL/restore, LDAP/passkey/SMTP/Graph, historical PEC trust, worker concurrency, security assessment, CI/CD and pilot remain gates. No RC1 promotion yet.

---

# Current status — 0.3.0-beta.21

Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.

## Open gates
- Historical trust/revocation, distributed concurrency and duplicate-send prevention, PostgreSQL/load/restore, real providers, tracked lockfile/build, SPA, security assessment, distribution and pilot. No reputation engine; manual independent checkpoint.

## Historical releases

**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


[Integrations and campaigns](integrations-030b19.md): full palette/preview, footer, disclosure, no mobile zoom option, campaign attachments/scheduling, shared contacts, Graph, Exchange SMTP TLS and Web Push in source. No deployment. Real providers and full build unverified.

## Pending before RC1

- Beta.20: PostgreSQL FTS/indexes/pagination/query tuning, controlled concurrent workers with durable claims/locks/idempotency, monitoring, audit integrity, 500k PEC/15k user benchmark target, stress tests and tested backup/restore. Prove duplicate-send protection before concurrency.
- PEC trust/revocation/signing time and historical correlation, exact nested MIME/original forwarding attachments, ambiguous-outcome reconciliation and advanced spam. Native Exchange OAuth/EWS only if requested beyond SMTP TLS; real provider validation.
- RC1: real PostgreSQL, PEC/LDAP/MFA/passkey, Graph/Exchange/Web Push, desktop/mobile bilingual browser QA, security assessment, dependency/image scans, CI/CD and committed lockfile, GitHub/Docker Hub, docs portal, guided installation/upgrade/rollback, donations, SECURITY.md/vulnerability process and pilot install. Publish only after approval and gates.

## History

# Current status — 0.3.0-beta.18 (24 November 2026)

Development source preview, not deployed or published: [Advanced PEC and customization](advanced-pec-030b18.md). Six fixes plus advanced PEC source changes. Provider trust, revocation/signing-time validation, exact nested RFC822 byte extraction and attachment forwarding, cautious historical receipt reconciliation and provider acceptance remain open. Explicit personal acknowledgement is separate from shared workflow. Recipient and wildcard rule conditions added; further spam actions/criteria pending.

## Proposed renumbered roadmap

- **beta.19:** Web Push, Microsoft Graph, Exchange, campaign attachments and scheduling, shared company contacts.
- **beta.20:** PostgreSQL, full-text search, controlled workers, audit integrity, monitoring, benchmarks and backup/restore.
- **rc.1:** GitHub, Docker Hub, docs portal, complete CI/CD, Donate me, guided installation and security assessment.

Release gates: full build, committed lockfile, real PostgreSQL/restore, IMAP/SMTP/LDAP/provider receipts, real SPA/PWA device QA, authorization and security testing. Older sections below are historical.

---

# Current status — 0.3.0-beta.16 (24 Nov 2026)

**Implemented in source:** reusable mailbox roles (three presets and custom), granular download/workflow ACL, extended local/LDAP profiles, LDAP search scope, optional MFA-protected cache and revocation, scoped API manage, shared workflow without read/unread and offline status after three consecutive failed attempts. See [Identity, PEC roles and security](identity-roles-030b16.md). Individual read/workflow states are not backlog: the user chose one shared operational state, retaining access audit. Real deployment and E2E not verified.

**Remaining:** RFC threads, MIME/CID, original reply/forward attachments, cryptographic receipt verification, multi-recipient correlation, advanced rule/spam patterns and mailbox lifecycle/provider verification; campaign attachments/scheduling/uncertain-outcome reconciliation and per-recipient receipts; Web Push, M365 Graph, Exchange, channel preferences, optional shared contacts and further module APIs as required; audit coverage/integrity, PostgreSQL full-text/index/keyset, worker concurrency/metrics, 500k messages/15k directory benchmark, real LDAP/MFA/cache/ACL and security checks, DB+EML restore and browser E2E; reproducible lockfile/build, public GitHub/Docker Hub/docs.xtrapec.it, CI/CD, donations and vulnerability policy. Additional finer-grained privileges beyond the six scoped rights can be added if needed.

Older sections below are historical.

---

### Beta.13 source state

## Beta.14 state

Main server-side list filters and label color/repair management are in source with no new schema migration. Full frontend build, browser visual review, real IMAP/LDAP provider testing, PostgreSQL clone and DB+EML restore remain pending.

Added IMAP LIST discovery, Sent/InBox mapping, automatic labels, separate IMAP archive, correct legacy Sent attribution and expanded QUOTA parsing. Provider validation, PostgreSQL restore, npm/Vite build and public release remain pending.

### Integration status after beta.12 (24 November 2026)

- **Source-implemented, provider E2E pending:** INBOX/Sent/archive IMAP cursors, scheduled/manual LDAP with nested groups, independent system SMTP outbox with personal/mailbox opt-outs, personalized bulk PEC, TOTP/passkeys, scoped read/download/send API tokens.
- **Partial:** comprehensive audit/tamper evidence, MIME and receipt correlation, large-archive performance, distributed queues, advanced API privileges and RBAC.
- **Missing:** Web Push, Microsoft Graph, dedicated Exchange adapter, custom roles, cryptographic PEC receipt verification, RFC-compliant message threading, published GitHub/Docker Hub/docs site and Donate.
- **Next release gates:** track the npm lockfile, TypeScript/Vite, PostgreSQL clone migration and coherent DB+EML restore, real provider/LDAP/browser E2E and security review.


---

> **0.3.0-beta.11:** UI/audit/identity redesign and explicit bulk-send access developed in source. Still open: full legacy-CSS cleanup, browser visual QA, custom RBAC, graph notifications, complete MIME/CID threads, cryptographic PEC verification, PostgreSQL scale testing, public releases.

> **Beta.10 status (24 November 2026):** personalised CSV/XLSX/text campaigns and global/user/group MFA/passkey policies are implemented in source only. Unfinished work includes custom RBAC, WebPush/Exchange/Graph, custom profile fields, cryptographic receipt verification, full MIME/CID threading, HA and PostgreSQL load testing, public release and provider/E2E recovery gates. The historical roadmap follows.

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# Remaining roadmap after 0.3.0-beta.1

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

Pending, **not implemented**: advanced LDAP/LDAPS (BaseDN, filters, user/group synchronization, custom attribute maps and optional credential cache), custom/group RBAC and multi-assignee routing; personalized bulk PEC via CSV/XLSX/multi-line recipient lists with durable per-recipient job queues and receipt reconciliation; browser Web Push and SMTP/Exchange/Microsoft Graph email notifications; enhanced spam rules and complete MIME forwarding; third-party cryptographic signature verification of PEC receipts; public documentation deployment; donation controls; and GitHub/Docker Hub release publication after repository and secrets are configured.

This beta includes code for a guarded CI/CD workflow but neither GitHub repository nor public container registry images are claimed to have been created. Future feature work must update **both Italian and English** plus documentation and tests in the same PR.

**Beta.7:** Selected original EML ZIP download and consistent direct/bulk action menus exist in development sources. Live browser and backend integration testing remain required. Other roadmap areas are still open.


## Beta.15 — Personalization and Design Policy

Beta.15 source adds global layout changes, sidebar logo and Design Policy v2.0; full rendered app QA, real zoom, accessibility, PostgreSQL, provider tests and tracked lockfile remain open.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).

**Current beta.26 status:** selectable backup/restore source implemented, real-system acceptance pending. Previous beta25 requirements are historical. Approved next work in order: security event coverage, alerts and SIEM, recovery/DR drills (RPO/RTO, cutover/rollback), SBOM and vulnerability scanning, security assessment, hardening and NIS2 checklist. Full build/PG/provider, recovery and security assessment block RC1.


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Approved roadmap — 2026-11-25

Beta.29: security/hardening, residual gates open. Beta.30: external PostgreSQL, authenticated version/release notes/Docker Hub check, host storage (>80% amber, >90% red). RC1 only after manual acceptance and approval: GitHub prerelease and Docker Hub version/latest, separate stable; publication script pending.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.
