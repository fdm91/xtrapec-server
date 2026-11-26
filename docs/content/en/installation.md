> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

> **Current status — beta.29 candidate (2026-11-25):** beta.28 backend regression and isolated PostgreSQL smoke passed; residual HIGH/CRITICAL findings block publication. Beta.29 hardening is a source candidate pending build and acceptance. See [security](security.md) and [roadmap](roadmap.md). Earlier entries are historical.

## Beta.28 — QA low-memory

The 6 GiB hard runner gate was removed at the maintainer’s request (2 GB VPS). Low-memory mode is automatic below that threshold (build 1024 MiB, regression/scanner 768 MiB, limited CPU); override with `QA_LOW_MEMORY=1` and the `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS` environment variables. Build limits depend on the Docker builder. Monitor RAM, swap and disk space, run in a quiet window, and stop if resource pressure threatens existing services. No concurrent heavy workload or full PostgreSQL run. No deploy or production volume mounts. OOM, build/test errors and incomplete scans remain blocking; HIGH/CRITICAL gate unchanged.

**PostgreSQL QA (2026-11-25):** maintainer's full run built the runner, but `createdb` failed on the Unix socket before application testing. Likely cause: the readiness probe detected the transient initialization postmaster. QA script now waits for an authenticated TCP `SELECT 1`, uses TCP for all PostgreSQL administration, sets a connection timeout, and preserves diagnostic logs and state before cleanup. Shell syntax and the simulated-Docker success path passed; real PostgreSQL acceptance remains unverified. Run on a separate adequately provisioned lab host, never the live 2 GB VPS. No image or schema changes.

> **Beta.27 evidence update (2026-11-25):** actual npm lockfile and image SBOMs received; npm audit clean, image vulnerability gate BLOCKED, PostgreSQL smoke evidence missing. See [roadmap](roadmap.md). planned repository: https://github.com/fdm91github/xtrapec.

[System requirements and capacity planning](system-requirements.md).

---

## Beta.27 — Build and acceptance

Run `bash scripts/build_local_0.3.0-beta.27.sh` (build only, real npm lockfile and `npm ci`), then `bash scripts/qa_pg_030b27.sh smoke` and `bash scripts/security_review_030b27.sh` in a lab. Full 500k/15k test requires dedicated resources. Preserve current stack/mounts and BACKUP_* settings; schema 023 unchanged. No deployment before acceptance.

---

## Beta.25 upgrade

Build `bash scripts/build_local_0.3.0-beta.25.sh`; migration 021→022 on clone, same stack and keys. Audit retention/syslog off by default. Optional custom CA with `SYSLOG_CA_FILE` and read-only API/worker mount. Test collector actual storage before enabling expiry. Matched pre-upgrade DB/EML backup and isolated restore required. Admin backup system remains roadmap.

> **0.3.0-beta.24 — Development preview.** Schema 021 unchanged; preserve stack, EML, UID and keys. Default WORKER_MODE=combined, WORKER_IMAP_CONCURRENCY=1. Separate roles only after isolated PG tests, shared storage and all beta.24+ workers. Controlled evidence import and independent mounts. Donation URL is release-source only. Follow beta24 upgrade, build and isolated restore.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 new installations only: `python3 scripts/setup_new_instance_030b23.py` creates a new private .env, never deploys or overwrites. Upgrade additive 020→021, backup and clone restore, preserve mount/key and resolved lockfile, one coordinator. Optional PEC_HISTORICAL_BUNDLE/PEC_TSA_BUNDLE/PEC_TIMESTAMP_DIR read-only evidence mounts, AUDIT_CHECKPOINT_DIR/INTERVAL_HOURS independent mount off by default, WORKER_IMAP_CONCURRENCY=1 until tested.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

Use beta.22 build and backup helpers and verify_restore_030b22.sh; additive 019→020 on PostgreSQL clone first. Keep key/mounts/EML. SESSION_HOURS is capped fallback until first saved session policy. Production HTTPS/Secure cookies required.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


> **Beta.16 — current update:** Beta.16: build_local_0.3.0-beta.16.sh, test 014→015 on a clone and preserve key/volumes. Full build and lockfile pending. [Full guide](identity-roles-030b16.md).

### Beta.13 update

## Beta.14 build-host npm lockfile

`bash scripts/build_local_0.3.0-beta.14.sh` reuses a validated resolved lockfile from beta.13/.12/.11 or automatically generates it with an ephemeral Node 22 container. Frontend Docker builds use `npm ci`. Commit the generated lockfile to official source before publishing; `node scripts/check_release_lockfile.cjs` blocks publication without it. The build script does not update Portainer.

The additive `013_imap_sources_archive` migration needs PostgreSQL clone testing, coherent backup/restore and a reproducible npm lockfile. `scripts/prepare_lockfile_0.3.0-beta.13.sh` safely reuses a prior verified lockfile only if dependencies match. No live Portainer deployment is performed by this development package.

### Beta.12 reproducible build and upgrade

The beta.11 Docker build passed on the operator's Ubuntu host using an npm lockfile generated there. Beta.12 has identical npm dependencies, so reuse that lockfile and update its package version metadata before `npm ci`; preserve it as part of the canonical source archive. Follow the beta.12 upgrade guide: coherent tested PostgreSQL+EML recovery, PostgreSQL-clone Alembic `011→012`, same Portainer stack without worker for preflight, only then one worker after verification.


---

> **Beta.11 deployment prerequisite:** pin `0.3.0-beta.11` Docker images; migrate a PostgreSQL clone to `011_bulk_access_ui`; commit `frontend/package-lock.json` and use `npm ci`, restore-test the matching database and EML backup, then update only the existing `xtrapec` Portainer stack.

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# Installation and safe upgrade

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

XtraPEC uses PostgreSQL 17, FastAPI/Python 3.13, a single IMAP worker, and a React/Nginx frontend. Only the frontend should be exposed via a trusted HTTPS reverse proxy. For local testing, the published port is `127.0.0.1:8088`.

To upgrade from **0.2.0** to **0.3.0-beta.1**, on the maintainer's Ubuntu host keep all sources under `/opt/xtrapec/XtraPEC_vX.Y.Z/` and backups outside the source under `/opt/xtrapec-backups/`.

1. Record the current image digests and configuration, **stop only the XtraPEC worker**, ensure no new SMTP sends or draft writes, and take a consistent PostgreSQL + EML archive backup. Store the unchanged Fernet key independently; perform a restore drill on an isolated environment.
2. Extract the new source into a new versioned directory; do not overwrite 0.2.0. Run `bash scripts/build_local_0.3.0-beta.1.sh`. The script builds two new pinned local images and does not deploy.
3. In Portainer, **update the existing** `xtrapec` stack using `config/compose.portainer-0.3.0-beta.1-preflight.yaml`, keeping all environment values and named volumes. Do not recreate volumes or use `docker compose down -v`.
4. Verify migration exit code 0, health endpoint reports version, logins, saved mailboxes, incoming body rendering, search, receipts, filters, language switching, and attachments. This beta adds **no schema migrations** beyond `003_inapp_notifications`.
5. After testing with a dedicated mailbox and confirming a backup, switch the **same** stack to `config/compose.portainer-0.3.0-beta.1-sync.yaml` to run **one** worker.

Do not blindly downgrade PostgreSQL; restoring a matching DB/EML snapshot is the required recovery option after incompatible changes. GitHub/Docker Hub publication is prepared but **not active** until repository ownership, credentials and CI tests are configured.

## Beta.3 build dependency correction (FIX1)

The original beta.3 source pinned `cryptography==46.0.4`, conflicting with `webauthn==3.0.1`. FIX1 pins `cryptography==49.0.0`. Build from `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`. On existing installations the Compose project remains named `megapec` for volume compatibility; do not create an `xtrapec` project or rotate the Fernet key.


## Beta.4 — groups, permissions and passkeys

See [Identity, groups, LDAP and passkeys](identity-groups-ldap-030b4.md). Mailbox access is scoped to explicit user and group grants. WebAuthn passkeys require a matching secure HTTPS origin and RP ID.


## Beta.15 — Personalization and Design Policy

Beta.15 local build script reuses/generates a compatible lockfile; commit it for release. Test additive migration 014 on a PostgreSQL clone and restore DB+EML before upgrading existing stack; keep encryption key.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.

RC3 adds runtime schema 027 only; see [upgrade and acceptance](impersonation-040rc3.md). Development checkpoint, not approved for deployment.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


### 0.7.1: upgrade

Additive migration 034. Preserve encrypted volumes and keys, complete isolated QA and backup before deployment approval. Do not replace actual Compose with development Compose; see upgrade guide.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.


## 0.8.1 update

Additive schema 036; no new env/volumes. Coherent backup, clone and acceptance required before upgrade. See [0.8.1 guide](changes-081.md).


## 0.8.2 update

Use synthetic data to check rejection, administrator/direct and group manager access, operator/Read Only denial, reassignment/clear, retention, IT/EN list and detail, hover/focus/tap and inert text. Retain 0.8.1 images and coherent backup; no DB, network, environment or key changes. Build and test from the separate new SOURCE; do not update Portainer or publish until required gates pass. Application rollback to 0.8.1 does not require schema downgrade if configuration/data remain compatible; evaluate backup and subsequent writes on incident. No Personal, website, demo or NPM changes. Publication and production remain blocked until all gates, including reviewed HTTPS documentation bound to exact commit/digests.
