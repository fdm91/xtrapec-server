# Preparing the first release

**1.0.0 — private candidate.** The current version requires the approved local runner, not the historical hosted workflow. Target schema 038, PostgreSQL 17 and AMD64. Exact build, tests, DR, license compliance, verified documentation and publisher remain mandatory. Never relabel earlier candidate artifacts or digests as 1.0.0. Subsequent paragraphs are historical technical context.

This is a 0.8.2 (REV2) candidate, not a published version. The maintainer may manually run `candidate.yaml` in the private repository after CI passes for the exact commit. The AMD64 runner builds API, web and PostgreSQL 17 using resolved base digests, performs an isolated synthetic fresh-install smoke test, verifies health, version and schema and retains the exact images in a private archive together with evidence. It never pushes to registries, creates tags or releases, or deploys any existing installation. Image IDs in the archive are not remote manifest digests. Do not rebuild for promotion; private staging, digest verification, full QA, security, disaster recovery, approvals and live documentation gate remain mandatory. Retain the archive securely before its expiry. Candidate build success is not release approval. Do not expose private artifacts or logs. Official Compose and env assets will be attached to the approved release.

The first import preserves the REV2 license and behavior; only whitespace normalization, project documentation and CI tooling are separate changes.

The repository contains only the current candidate manuals and active tooling. The full Alembic migration chain and regression tests remain intact. Earlier internal development versions are archived separately and are not supported public releases.

## Explicit CI dispatch

From the private repository run `gh workflow run ci.yaml --ref develop -R fdm91github/xtrapec`. Check `gh run list -R fdm91github/xtrapec --workflow ci.yaml --branch develop`. CI must succeed on the exact commit before starting `candidate.yaml`. No automatic publication.

The frontend job sets `NODE_PATH` to `frontend/node_modules` after `npm ci`. A preflight checks the root-resolved TypeScript path and version against the lockfile; no global installation is required. If it fails, fix CI and rerun it on the new commit without skipping checks.

The PostgreSQL smoke test generates a masked ephemeral encryption key for its isolated CI database and validates it before Alembic. Migration 032 must reject missing or invalid keys; never use live installation keys or databases.

Footer layout tests verify rendered item coordinates, including wrapped lines, rather than Chromium-specific CSS serialization (`flex-end` or `flow-end`). A negative control detects deliberately incorrect alignment. Application layout and CSS are unchanged.

PWA installability is checked using full Chromium with a disposable non-incognito profile, removed on completion even after failure. The CDP check must succeed; no installability error is ignored. Service-worker, API, offline and reconnection tests remain mandatory.

## Candidate 0.8.2 packaging

The new API image uses Python 3.13 on Alpine and retains UID/GID `10001:10001`; runtime dependency versions are constrained to those observed in the AMD64 lab. Runtime images do not provide `pip` or `ensurepip`; the `qa` build target is for testing only, not installation. Web runs non-root Nginx on internal port `8080`; the host mapping remains `127.0.0.1:${APP_HTTP_PORT:-8088}`. A Docker/NPM proxy must reach the Web alias on `8080`, not `80`. Integrated PostgreSQL 17 starts directly as user `postgres`, without `gosu` or automatic root volume ownership repair. Do not replace images independently of their corresponding port mappings.

Before upgrading, inspect the new image's actual UID/GID in a lab and compare existing PGDATA and mount ownership/modes; Docker handles fresh named volumes, while operators must provision bind mounts. Never use `chmod -R 777` or indiscriminate chown: stop on a mismatch, validate an isolated clone with a coherent DB/EML/key backup and approve targeted remediation. Preserve project, volumes and encryption key. This candidate is not approved for deployment; exact CI, image/digest, QA, restore and HTTPS documentation gates are required before release.


## Android 0.8.3

**0.8.3:** new development branch for Android push. The 0.8.2 evidence, digests and publication kit described here are historical and do not transfer to the new candidate. Gateway, contract-2 APK, migration and QA are blocking. No public release.

## Native dependencies 0.8.3 — private candidate

The Linux AMD64 API moves to psycopg C 3.3.2, built only from the official SHA256-verified sdist with setuptools 80.3.1 and wheel 0.46.3 in a separate stage. Alpine libpq/libpq-dev 18.7-r0 are pinned; QA and runtime share dependencies, PSYCOPG_IMPL=c and matching build/runtime versions, no psycopg-binary wheel or compiler in the runtime. Client libpq 18.7 does not change PostgreSQL server major 17 or schema 037. The lab passed verify-full TLS, wrong CA/hostname rejection, migration and regression tests; integrated CI repeats them on actual images and records hashes, linkage and raw scans. Local source development requires a compiler and libpq headers; users of approved images do not install them. The gateway pins the verified gRPC 1.85.4 musllinux wheel and cygrpc native hash; lab BoringSSL markers and TLS do not attest the wheel's source commit. No UI, IT/EN strings, API, permissions, data, configuration or backup format change. Do not change live stacks; retain coherent backup and verified restore, use only approved digests. On failure do not promote the candidate. System/cryptography OpenSSL remediation, advisory review, QA/DR, provider/FCM tests, HTTPS docs and approvals remain blocking. No newly qualified image or release is claimed before exact CI.

## Candidate 0.8.3 gate: identity and scan coverage

The private gate requires raw reports and CycloneDX SBOMs for API, Web, PostgreSQL and the central gateway from the same candidate. It checks the SHA256 of configuration bytes in Docker archives, local tag, linux/amd64 platform, OCI revision/version and DiffIDs against scans and SBOMs, then rechecks identities after archiving. These are not registry digests or independent verification of layer bytes. HIGH, CRITICAL, UNKNOWN, invalid severity, secrets, missing/malformed reports, mismatched SBOMs and mandatory CMS/CRL and Go advisories even at lower severity block the gate. The gateway uses common QA/runtime layers, 18 synthetic tests, import/CRC32C/App Check and credential absence checks; its separate archive is private only, never a customer asset. This does not attest FCM delivery, restore, full QA, registry provenance/signatures or independent review. No installation setting, schema, UI or IT/EN string changes. The explicit OpenSSL hold remains before any candidate build; validator tests do not authorize release. Correct failures and repeat on the exact commit without excluding findings. No deployment or rollback is required for these CI-only tools.

## Android passkeys — private 0.8.3 integration

Selectively integrate DAL and native WebAuthn from the previous lab without legacy FCM transport. Two optional environment settings, empty defaults; no migration, dependency or GUI change. Android origin derived only from configured signing certificate, exact HTTPS/RP and Secure cookies; signature, UV, challenge, CSRF, MFA and counter checks unchanged. Public no-store discovery and 404 without association; Nginx forwards exact path. Push contract 2 unchanged. Added HTTP tests with synthetic ES256 and attestations, negative cases and both-factor policy; exact CI result pending. Physical device, HTTPS proxy, review and all release gates remain mandatory. To disable, clear both settings after verifying alternative factors; no automatic passkey deletion.

### Private 0.8.3 candidate — native integration

The private rootless path integrates signed OpenSSL 3.5.9-r9000, Cryptography 50.0.2 with OpenSSL 4.0.3 and gRPC 1.85.4 with the BoringSSL backport, preserving locked libpq 18.7-r0 and the qualified rclone binary. Effective recipes are generated from the exact source, not experimental images; all input hashes, native/TLS/CMS/CRL tests, QA, Compose, raw scans and SBOMs are mandatory. The actual build has not yet been attested. Publisher remains blocked; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` and `fdm91/xtrapec:X.X.X` are the requested API alias contract to qualify, not monolithic images or already published tags. Approved Compose retains separate API/Web/PostgreSQL images and exact digests. Complete documentation: [docs.xtrapec.it](https://docs.xtrapec.it/).


## Private qualification before 1.0.0

Private pre-1.0.0 qualification: development sources retain internal version 0.8.3. The current backend suite requires 449 passes and exactly five PostgreSQL-only skips; native qualification must run all five (three locking/MFA/passkey concurrency tests and two application concurrency tests), alongside migrations, gateway, TLS/CMS/CRL, Compose smoke and raw scans/SBOM for all four images. No application, dependency or schema changes. This is internal qualification, not a 1.0.0 release; the versioned candidate and all publication, backup/restore, performance, browser and live provider gates remain mandatory.


Private build tooling now supports a second explicitly approved WSL2 laboratory profile alongside the existing dedicated Linux profile. Both require the exact clean private development commit, original hashed inputs, private rootless Docker, exclusive lock, resource and storage checks, unchanged native/runtime tests, raw scans and SBOMs. No change to deployment settings, API, UI, data, dependencies or schema. Performance acceptance and full qualification on the new host remain pending; public release is blocked.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.
