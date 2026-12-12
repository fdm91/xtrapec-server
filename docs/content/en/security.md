# Security and encryption

## Defense in depth

Use approved pinned images, HTTPS, private DB/API, individual credentials, least privilege, independent backups and exact-image scans. Restrict ingress ports and egress destinations by provider. Avoid host privileges, Docker socket, secrets in repositories, insecure cookies on the Internet or unverified CAs. Synchronize time and configure exact trusted proxies. Protect admins with strong factors and test account/session revocation.

Application key enables decryption of protected content/secrets: protect a separate copy and never regenerate during upgrades. At-rest encryption and search indexes are not end-to-end encryption. Host, process and authorized accounts can access content. Verify download, audit and controlled access through APIs as well. For suspected incidents restrict affected access, preserve evidence without passwords/OTP/tokens, evaluate revocations and recovery; never erase logs/data to hide errors. No compliance or vulnerability-free attestation is implied.

See [authentication](auth.md), [backups](backup.md), [audit](audit.md) and [acceptance](acceptance.md).


## Security model
Use HTTPS, Secure cookies, MFA/passkeys, least privilege for users/groups/tokens, strong passwords, patching and segmentation. Do not expose internal DB/API. Configure sessions, revocation, IP and logging for the environment. Admin strong factor mandatory; sensitive actions need fresh proof. Impersonation is read-only and audited, not a way to send on behalf of others. Protect host/root and backups; software cannot isolate data from those controlling keys and server.

## At-rest encryption
Since 0.6.0, application AES-256-GCM, HKDF from the existing key and separate HMAC blind indexes. Sensitive PEC fields, original EML, attachments, drafts, signatures, campaigns, audit details and email queues encrypted; previously encrypted credentials keep their format. Technical metadata (IDs, dates, mailbox, size, state, ACL, hashes) visible; indexes leak equality/frequency. Not E2EE, no protection against host/root, compromised key or DBA able to alter ACL. PEC key rotation not implemented. Never regenerate during upgrade. Old WAL, volumes, snapshots and plaintext backups are not automatically sanitized: migrate on a clone and clean volumes as documented, retain protected backups. Large files may consume RAM; verification/export/restore temporary files may contain plaintext. No physical erasure promise.

## Audit and PEC evidence
Audit visibility by ACL and role: reads, assignment, changes, downloads, sends, security and significant actions; admin filters/export subject to rights. HMAC/checkpoints detect modeled changes, not absolute proof or qualified preservation. Assess unsealed legacy events separately; do not present tampered payload as verified facts. Retain original EML, receipts and validated provider trust/CRL/TSA. A current valid signature does not automatically prove historical validity; interpret uncertain results carefully. Report security issues through the official project contact channel; avoid disclosing sensitive information in public channels.


## Encryption and search details

Sensitive PEC content uses application AES-256-GCM with random nonce and authenticated table/column context (path for files). HKDF derives from existing installation key with separate HMAC index derivation. Subjects, senders, recipients, content, previews, RFC IDs, receipt references, drafts, attachments/EML, audit details, email queues, signatures and campaign data are protected. Previously encrypted credentials retain their format. Technical IDs, dates, mailboxes, sizes, state, ACL relationships and hashes remain visible. Exact-word HMAC indexes do not implement stemming/ranking FTS and reveal equality/frequency patterns. Substring search over authorized rows is limited to 25,000 candidates; narrow date/mailbox. Not E2EE. PEC key rotation is not implemented; losing key loses readability. Encryption migration does not sanitize old disks, WAL, snapshots, replicas or backups. Some operations hold whole files in memory and temporary files may contain plaintext: protect filesystem, size RAM and verify retention. Do not claim physical erasure, legal proof or automatic compliance.

## Protection boundaries and operational responsibilities

Archive encryption protects persistent data according to app model; it is not E2EE against third-party host administrators. App process and key permit authorized reads; host/runtime administrators and write-capable DB actors are in trusted perimeter. Metadata/blind indexes can reveal limited information; backups, WAL and historical volumes may retain pre-migration data. Protect Docker/Portainer, DB, filesystem, backups and keys; never store keys with unprotected copies. Do not rotate APP_ENCRYPTION_KEY without explicit migration/restore procedure: replacement can make existing data unreadable. For incidents retain originals/logs, revoke sessions/tokens, limit access and assess impact; do not delete data or regenerate seals. Receipt signature checks have time/trust limits; no automatic legal preservation or compliance attestation. Use [backup](backup.md) and [recovery](recovery.md) as distinct procedures from access security.

## Rejection reason and report confidentiality

The backend returns current reasons only to authorized curators of already visible PEC. The badge does not alter ACL or expose reasons to ordinary operators through the API. XLSX reports omit body, attachments, subject and PEC addresses; IDs and rule name remain confidential. Text cells are not formulas. Do not publish report links or copies.

## Candidate 0.8.2 packaging

The new API image uses Python 3.13 on Alpine and retains UID/GID `10001:10001`; runtime dependency versions are constrained to those observed in the AMD64 lab. Runtime images do not provide `pip` or `ensurepip`; the `qa` build target is for testing only, not installation. Web runs non-root Nginx on internal port `8080`; the host mapping remains `127.0.0.1:${APP_HTTP_PORT:-8088}`. A Docker/NPM proxy must reach the Web alias on `8080`, not `80`. Integrated PostgreSQL 17 starts directly as user `postgres`, without `gosu` or automatic root volume ownership repair. Do not replace images independently of their corresponding port mappings.

Before upgrading, inspect the new image's actual UID/GID in a lab and compare existing PGDATA and mount ownership/modes; Docker handles fresh named volumes, while operators must provision bind mounts. Never use `chmod -R 777` or indiscriminate chown: stop on a mismatch, validate an isolated clone with a coherent DB/EML/key backup and approve targeted remediation. Preserve project, volumes and encryption key. This candidate is not approved for deployment; exact CI, image/digest, QA, restore and HTTPS documentation gates are required before release.


## Android 0.8.3

Native grants are encrypted, limited to device/binding/session and excluded from backups. ACL/MFA and preferences are rechecked before delivery. No service account in official image; fixed gateway and PEC-free protocol. Publication blocked pending real App Check/possession, revocation, rate limits, migration and FCM tests. See [0.8.3 contract](release-notes.md).


## Push gateway 0.1.0

Central candidate service implemented separately from instances. Contract 2 uses one-time App Check, FCM challenge, scoped grants, rate limits and maintainer-only secrets. Not operational yet; see [Push gateway](push-gateway.md) for configuration, security and tests.

## Dependency integration 0.8.3 — private candidate

Restore the full rclone recipe tested on 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, source lock and govulncheck) and Pydantic Settings 2.14.2 with verified wheel hash. Compatibility must be checked on the exact 0.8.3 commit. Migration 037 and push contract 2 are unchanged. The OpenSSL source experiment is not an approved runtime package: the candidate-build hold, library qualification and gateway review remain mandatory. No GHCR digest, release or deployment is attested. Use only a verified manifest and the documented backup/restore procedures before upgrading.

## rclone remediation 0.8.3 — private candidate

The backup binary retains rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 and all providers. The private lab's verified patch and locks update x/crypto to 0.59.0, x/sys to 0.50.0, x/term to 0.48.0, x/text to 0.44.0 and x/sync to 0.25.0; legacy OpenPGP is prohibited. The integrated build checks hashes, graph, binary and govulncheck without resolving new versions; CI compares the actual API image binary and repeats smoke, raw Trivy and SBOM. No GUI field, API, schema, permission, configuration or backup format changes; Italian and English UI strings remain unchanged. Before upgrading use only approved images and digest manifests, verify coherent backup and isolated restore, and test actual providers. On failure do not promote the candidate; retain previous image and configuration. The lab passed; the new integrated CI remains unverified. Embedded OpenSSL libraries, QA/DR, HTTPS documentation and approvals remain mandatory gates; no release or deployment is authorized.

## Native dependencies 0.8.3 — private candidate

The Linux AMD64 API moves to psycopg C 3.3.2, built only from the official SHA256-verified sdist with setuptools 80.3.1 and wheel 0.46.3 in a separate stage. Alpine libpq/libpq-dev 18.7-r0 are pinned; QA and runtime share dependencies, PSYCOPG_IMPL=c and matching build/runtime versions, no psycopg-binary wheel or compiler in the runtime. Client libpq 18.7 does not change PostgreSQL server major 17 or schema 037. The lab passed verify-full TLS, wrong CA/hostname rejection, migration and regression tests; integrated CI repeats them on actual images and records hashes, linkage and raw scans. Local source development requires a compiler and libpq headers; users of approved images do not install them. The gateway pins the verified gRPC 1.85.4 musllinux wheel and cygrpc native hash; lab BoringSSL markers and TLS do not attest the wheel's source commit. No UI, IT/EN strings, API, permissions, data, configuration or backup format change. Do not change live stacks; retain coherent backup and verified restore, use only approved digests. On failure do not promote the candidate. System/cryptography OpenSSL remediation, advisory review, QA/DR, provider/FCM tests, HTTPS docs and approvals remain blocking. No newly qualified image or release is claimed before exact CI.

## Candidate 0.8.3 gate: identity and scan coverage

The private gate requires raw reports and CycloneDX SBOMs for API, Web, PostgreSQL and the central gateway from the same candidate. It checks the SHA256 of configuration bytes in Docker archives, local tag, linux/amd64 platform, OCI revision/version and DiffIDs against scans and SBOMs, then rechecks identities after archiving. These are not registry digests or independent verification of layer bytes. HIGH, CRITICAL, UNKNOWN, invalid severity, secrets, missing/malformed reports, mismatched SBOMs and mandatory CMS/CRL and Go advisories even at lower severity block the gate. The gateway uses common QA/runtime layers, 18 synthetic tests, import/CRC32C/App Check and credential absence checks; its separate archive is private only, never a customer asset. This does not attest FCM delivery, restore, full QA, registry provenance/signatures or independent review. No installation setting, schema, UI or IT/EN string changes. The explicit OpenSSL hold remains before any candidate build; validator tests do not authorize release. Correct failures and repeat on the exact commit without excluding findings. No deployment or rollback is required for these CI-only tools.

## Android passkeys — private 0.8.3 integration

Selectively integrate DAL and native WebAuthn from the previous lab without legacy FCM transport. Two optional environment settings, empty defaults; no migration, dependency or GUI change. Android origin derived only from configured signing certificate, exact HTTPS/RP and Secure cookies; signature, UV, challenge, CSRF, MFA and counter checks unchanged. Public no-store discovery and 404 without association; Nginx forwards exact path. Push contract 2 unchanged. Added HTTP tests with synthetic ES256 and attestations, negative cases and both-factor policy; exact CI result pending. Physical device, HTTPS proxy, review and all release gates remain mandatory. To disable, clear both settings after verifying alternative factors; no automatic passkey deletion.

## PostgreSQL concurrency — private 0.8.3 verification

The SQLite suite retains the four PostgreSQL-specific skips and records their reasons. Private CI repeats the existing two lock/disconnection tests and additionally requires both application-level tests: concurrent PEC reply acquisition (one success and one conflict) and concurrent email MFA code consumption (exactly one session). Application tests use the QA target sharing runtime dependencies, ephemeral PostgreSQL 17, an internal network, verify-full TLS, a separate synthetic database and a non-administrative role. The named report must show both tests passing with no skips; any error fails the job. No production setting or application behaviour changes; never run these fixtures against a real database. Results require exact CI and do not replace immutable candidate acceptance, DR verification, independent review or other gates. The OpenSSL hold is unchanged.


### API native input lock — private 0.8.3 preparation

The AMD64 API recipe uses the pinned Python base and exact closure of 31 signed Alpine APKs and four Python build inputs for psycopg C 3.3.2. Acquire only exact URLs, byte sizes and SHA256 hashes or reuse identical bytes from the verified archive; no dynamic APK upgrade, alternate version resolution or fallback. Separate builder (56 packages) and runtime (33 packages) stages verify vendor signatures and complete inventories offline, build the wheel with networking disabled, retain libpq 18.7 build/runtime checks and pinned base timezone/CA packages. Normal source builds retain rclone source compilation; the focused private CI reuses the exact qualified binary and repeats smoke, API/PG TLS QA, raw scans and SBOM. This is not final OpenSSL qualification: the candidate hold and all release gates remain active. No UI, IT/EN strings, API, schema, configuration or permissions change. If an official input disappears, stop and recover the same verified bytes, never replace versions or hashes silently. Do not distribute this test build; use approved images and verified backup/rollback only.

### Private 0.8.3 candidate — native integration

The private rootless path integrates signed OpenSSL 3.5.9-r9000, Cryptography 50.0.2 with OpenSSL 4.0.3 and gRPC 1.85.4 with the BoringSSL backport, preserving locked libpq 18.7-r0 and the qualified rclone binary. Effective recipes are generated from the exact source, not experimental images; all input hashes, native/TLS/CMS/CRL tests, QA, Compose, raw scans and SBOMs are mandatory. The actual build has not yet been attested. Publisher remains blocked; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` and `fdm91/xtrapec:X.X.X` are the requested API alias contract to qualify, not monolithic images or already published tags. Approved Compose retains separate API/Web/PostgreSQL images and exact digests. Complete documentation: [docs.xtrapec.it](https://docs.xtrapec.it/).

### Startup and PEC archive encryption — schema 037

Version 0.8.3 requires PostgreSQL schema `037_mobile_push` at startup. The archive guard recognises this revision while retaining authenticated marker validation and refusal of unverified archives, obsolete or unknown runtime schemas. The offline `python -m app.cli.encrypt_pec_archive` converter also recognises revision 037 alongside the explicitly supported earlier encrypted schemas. Never edit `alembic_version` manually, create or remove the marker, or bypass these checks. If conversion is required, verify a coherent backup, stop all writers, perform the dry run and only then follow the documented backup-confirmed procedure. Verify migration, startup, health, integrity and rollback on a clone before production.

## Runtime input update

**Security update 3 December 2026 (private candidate):** signed official Alpine 3.24 inputs, OpenSSL 3.5.10-r0 and BusyBox 1.37.0-r32; Cryptography 51.0.0 with OpenSSL 4.1.1 and pyOpenSSL 26.5.1. Offline replay on the four previous runtimes and Python compatibility probes passed. The new private path freezes SHA256, APK signatures and native payloads, reuses qualified gRPC/BoringSSL, libpq and rclone; it does not reuse obsolete custom libraries. Full new candidate build, CMS/CRL/legacy, PostgreSQL tests, raw scans and QA remain mandatory and not yet run. No functional, schema 037, configuration or data changes. No publication or live update. Custom versions cited historically belong to the previous candidate blocked by the December 3 refresh.


## Pre-stable review: untrusted inputs

The daticert.xml parser rejects DTDs and declared entities at XML parser level regardless of encoding, preserving the 256 kB limit and original EML bytes. Signed receipt matching requires unambiguous references and a recipient: absent values do not establish valid evidence. Android push registration rejects duplicate JSON fields and malformed structures before contacting the gateway. No dependency, schema migration or valid client contract changes.

## rclone update — 1.0.0 candidate

rclone 1.0.0 security update: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) uses Go 1.27.5, x/net 0.64.0 and x/crypto 0.60.0 to address CVE-2026-97044, 97047, 97048, 97049, 97050 and 97053. Private input-only qualification verified the exact module delta, source and binary govulncheck, Trivy and isolated smoke. Providers, backup format, APIs, schema, configuration and Italian/English strings are unchanged. The final build must verify the installed binary and license, Go inventory, SBOM, full scans and affected backup/restore paths. Retain the prior input and evidence; do not distribute private candidates. Reconciliation of licenses and corresponding sources for the new input, including rebuild/relink where required, remains a publication gate.
