# Backup and restore

## Define a plan

Establish RPO (tolerated data loss), RTO (recovery time), capacity, retention and owner. An office example is 24-hour RPO with daily backups, adapt to risk and verify through timed restore. Preserve DB, EML, configuration and keys; SQL dump without archive/key cannot fully recover. Protect an independent copy and test access periodically.

## Application backup

Enable `BACKUP_ENABLED` only after preparing mounts, storage, dedicated key and destination per [configuration](configuration.md). Keep `BACKUP_RESTORE_ENABLED=false` on normal systems; enable only on isolated recovery after target checks. In Administration → Backup configure plan, categories, destination and retention; schedule off-peak, run test and inspect outcome, hash, size and logs. Selective categories are not a full copy: verify plan includes all required data. Do not rely only on successful job status. For native backup and recovery see [disaster recovery](recovery.md).


## Strategy
Maintain coherent native PostgreSQL + EML/archive backup and separate configuration/keys, not DB only. Define RPO/RTO, independent copies, retention and restore drill. Keep application and backup keys offline separately. No secrets in repository. No schema downgrade by image tags alone.

## Application backup
Disabled by default. Provision private `/data/backups`, distinct recovery key at `/run/secrets/xtrapec_backup_key` (read-only, application UID 10001), capacity and free-space reserve; enable `BACKUP_ENABLED=true` after tests. In Administration > Backup and restore create config-only, data/archive or complete plan, select categories and destination. Local config-only short retention, manual download, verified NAS mount with `.xtrapec-backup-target`, or configured rclone remote. Set schedule/timezone and retention. Check checksum/completion, readback and restore; monitor errors. Authenticated encrypted logical `.xpb` is not `pg_dump` or legal preservation. Host keys, `.env`, external trust/CA and runtime sessions excluded; back them up separately. Incomplete or uncertain jobs are not valid backups.

## Isolated restore
Prepare PostgreSQL clone with different DB name, exact target schema and separate EML volume, stopped services and blocked provider egress. Set identical UUID marker in `xtrapec_restore_target` table and `.xtrapec-isolated-restore` file in clone volume; marker alone does not prove isolation. Mount target URL only in worker at `/run/secrets/xtrapec_restore_url`, volume `/recovery/mail`, original application and backup keys; enable `BACKUP_RESTORE_ENABLED` only in a controlled environment. Prepare/import archive, choose coherent categories, explicitly confirm with strong session. Transactional merge, no automatic PEC deletion; hash/PK/FK conflicts must fail. Recovery revokes sessions/tokens and disables sync/external channels: manually validate before cutover. Never restore into live. Verify counts, ACL, EML bytes/hash, audit, identities, mode and reconcile out-of-snapshot writes/sends.


## Further reference


## Destinations
Local storage: config-only, mandatory 1-7 day retention. Browser download: manual encrypted streaming, temporary archive removed after server-side completion or 24h TTL; verify the downloaded SHA256, server completion cannot prove disk persistence. NFS/SMB/NAS: mount on Docker host then in API/worker at `/backup/remote`, create unique `.xtrapec-backup-target` marker on actual remote filesystem and existing writable dedicated subfolder; specify marker and relative path. Missing mount fails closed, not fallback to local.

S3-compatible: AWS/Other, HTTPS endpoint (mandatory Other), region/access/secret key; bucket/prefix as relative plan path. Test each MinIO, Wasabi, B2 S3 deployment. SFTP: host/port/user, password or private key file and trusted `known_hosts` (relative to private `/run/backup-config`); remote shell disabled. SharePoint: rclone onedrive documentLibrary drive ID, root folder ID, OAuth token and optional client ID/secret; Microsoft Graph with minimum privileges. Google Drive: root folder ID, optional shared-drive ID, OAuth token and client ID/secret where required. Dedicated path. Do not use the project owner's Drive for installation backups.

GUI accepts typed provider settings, encrypts credentials at rest and never returns them; temporary rclone configuration in `/dev/shm`, managed refresh token persisted encrypted. Obtain initial OAuth JSON (including refresh token) via authorized external `rclone config`/`rclone authorize`; no integrated consent wizard. Alternatively mount preconfigured private writable `rclone.conf` at `/run/backup-config/rclone.conf` with same TLS/host-key/folder constraints. Create new profile to replace an old one; old archives retain old association. Test destination writes/reads/deletes a probe. Real backup verifies remote full readback SHA256; transfer cost possible. No guarantee of provider durability, immutability or permanent deletion from trash. Configure least privileges, independent/WORM copies and provider policies separately.


## Application recovery on a clone

Never target live DB or resolving alias. Clone must use target schema `036_rule_run_reports`, different DB name, separate EML storage and matching UUID marker. DBA creates table `xtrapec_restore_target (marker text NOT NULL)` on recovery only and inserts one random UUID; write same UUID to `.xtrapec-isolated-restore` in clone EML root. Verify network/storage/destination separation and no clone writers first. Marker is not isolation proof.

Mount protected DSN file `/run/secrets/xtrapec_restore_url:ro` and clone root `/recovery/mail` into recovery job worker only. Preserve original keys. In Backup and restore select Prepare restore for remote archive or Import `.xpb`; wait for verification, choose coherent categories and explicit confirmation/strong session. Logical merge by keys, rejects hash/FK/unique conflicts, does not automatically delete existing data. Category dependencies must exist; not destructive point-in-time restore. Sessions/tokens revoked and external channels/sync disabled in recovery: don't enable until acceptance. Reconcile uncertain sends, never replay. After checks set `BACKUP_RESTORE_ENABLED=false`, remove recovery mounts through controlled procedure; no automatic promotion. See [native DR](recovery.md).

## Parameters — PlanIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `groups` | `list[str]` | `Required` | `min_length=1, max_length=len(GROUPS)` | Backup groups allowed by contract; select coherent dependencies. |
| `destination` | `Literal['local', 'download', 'mount', 's3', 'sftp', 'sharepoint', 'gdrive']` | `'local'` | — | Backup destination; local/download/mount/s3/sftp/sharepoint/gdrive with different constraints. |
| `remote` | `str` | `''` | `max_length=64` | Configured remote alias or target identifier, required for remote destinations. |
| `path` | `str` | `''` | `max_length=1024` | Safe relative target path, no absolute path or traversal. |
| `retention_days` | `int \| None` | `7` | `ge=1` | Local 1–7 days and config only; remote >=1 days or null no expiry; download null. |
| `scheduled` | `bool` | `False` | — | Enable daily backup schedule; download is manual only. |
| `hour` | `str` | `'03:00'` | `pattern='^(?:[01][0-9]\|2[0-3]):[0-5][0-9]$'` | Local HH:MM backup time. |
| `timezone` | `str` | `'Europe/Rome'` | `max_length=100` | IANA timezone, e.g. Europe/Rome; check DST. |

## Operational references

[Backup destination profiles](backup-profiles.md)

## Backup acceptance worksheet before scheduling

For each plan record included/excluded categories, destination, time/time zone, retention, recovery key and staging capacity. Run authorized test backup, inspect job state, size, SHA and destination; read independent copy without changing catalogue. Ready does not equal restore: restore in isolated environment with original keys and check DB, EML, attachments, audit, grants, users, included settings and receipts. Measure actual duration and latest recoverable point. Config-only does not include full PEC archive; for DR retain coherent DB/files/config/keys. Configure retention only after checking it cannot remove sole recoverable copy; keep independent plan outside server. Do not delete spool/jobs from DB to resolve backup error. During restore isolate worker and providers so historical archive does not trigger duplicate sends.

## Historical runs and schema 036 backups

Application backups do not export `rule_runs`, `rule_run_items` or `rule_run_results`; transient jobs are cleared on restore. A coherent physical backup includes those tables. Download needed reports before the seven-day expiry, retain them in authorized storage according to policy and finish or cancel jobs before freeze. Data recovery does not reconstruct expired application reports. The decoder supports 035 and compatible older versions, but the current target must use schema 036 and the original key.

Backup mounts must be readable/writable by UID/GID 10001 as appropriate; verify non-root PostgreSQL recovery on a clone before any upgrade. Do not mass-change keys or ownership.


## Android 0.8.3

Schema 037: Android device grants and delivery jobs are transient and excluded from selective archives. Isolated restore clears them on the target too; the app must enroll again. Decoder retains schema 036 compatibility. Preserve coherent backups and keys separately; never restore a session or grant.

## Dependency integration 0.8.3 — private candidate

Restore the full rclone recipe tested on 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, source lock and govulncheck) and Pydantic Settings 2.14.2 with verified wheel hash. Compatibility must be checked on the exact 0.8.3 commit. Migration 037 and push contract 2 are unchanged. The OpenSSL source experiment is not an approved runtime package: the candidate-build hold, library qualification and gateway review remain mandatory. No GHCR digest, release or deployment is attested. Use only a verified manifest and the documented backup/restore procedures before upgrading.

## rclone remediation 0.8.3 — private candidate

The backup binary retains rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 and all providers. The private lab's verified patch and locks update x/crypto to 0.59.0, x/sys to 0.50.0, x/term to 0.48.0, x/text to 0.44.0 and x/sync to 0.25.0; legacy OpenPGP is prohibited. The integrated build checks hashes, graph, binary and govulncheck without resolving new versions; CI compares the actual API image binary and repeats smoke, raw Trivy and SBOM. No GUI field, API, schema, permission, configuration or backup format changes; Italian and English UI strings remain unchanged. Before upgrading use only approved images and digest manifests, verify coherent backup and isolated restore, and test actual providers. On failure do not promote the candidate; retain previous image and configuration. The lab passed; the new integrated CI remains unverified. Embedded OpenSSL libraries, QA/DR, HTTPS documentation and approvals remain mandatory gates; no release or deployment is authorized.


### IMAP retention safety preparation (issue #7, inactive)

The private protocol core checks provider UIDVALIDITY, UID, INTERNALDATE, size and exact local EML bytes; it never uses global EXPUNGE or CLOSE. UIDPLUS or IMAP4rev2 and a mandatory durable attempt/recovery-copy callback are required before STORE/APPEND. Restoration of a deleted location verifies every reported quota root, applicable STORAGE/MESSAGE limits, conservative margin, absence of an exact-byte duplicate, APPENDUID and readback; no automatic retry after uncertain results. STORAGE is an estimate, not a reservation (RFC 9208); unsupported responses block the operation. Experimental `.xpr` capsules retain original EML and authenticated metadata under AES-256-GCM on a separate path beneath the backup root, exclusive creation, fsync and full readback, without automatic cleanup. Disjoint paths do not prove independent physical devices: the DR plan must protect capsules and the independent recovery key. No worker/API/UI call sites or new schema in this phase; these operations cannot be activated. Durable journal, isolation, backup/DR, migration, per-mailbox settings, authorization, reconciliation of attempts and restored UIDs, provider/PostgreSQL and visual QA, and a new candidate are required before activation. No runtime change. References: https://www.rfc-editor.org/rfc/rfc4315.html and https://www.rfc-editor.org/rfc/rfc9208.html.


### IMAP retention journal (issue #7, private candidate)

Additive migration `038_provider_retention` from `037_mobile_push`: absent/disabled policy for existing mailboxes, configuration generation, per-source journal with UID/UIDVALIDITY, EML proof, attempt state and restored UID. Proof and attempt are committed before IMAP writes; ambiguous outcomes are reconciled read-only. Logical backups include policy and journal in mailbox/message groups; prior archives remain readable according to the updated decoder, pending integrated regression. Restored clones disable policies, cancel unattempted work, retain attempted unresolved outcomes as uncertain and cannot reuse sessions. Protect the encrypted `.xpr` vault and recovery key separately on independent storage and backups; the logical archive alone does not include that vault. Roll back via coherent backup and remote-state reconciliation, not automatic downgrade. Orchestration verified with synthetic SQLite/IMAP; runtime, API, UI, PostgreSQL and provider QA still pending. No deletion can be activated.

## Provider retention recoverability (schema 038)

Logical backups include provider policies and location journal. Remote deletions require a recent authentic full archive successfully restored to an isolated target within 24 hours, an independent recovery key and separate available `.xpr` vault. Capsules preserve the exact current EML; the full restore qualifies DR procedure. Capsules are not included in logical backups: protect them and the recovery key separately. Clones disable mailboxes and policies, cancel unattempted work, retain ambiguous attempts and invalidate sessions; do not activate until remote identity is reconciled. See [IMAP](imap.md).
