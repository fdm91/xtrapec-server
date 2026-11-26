## Beta.27 — Readable backup details

Plan name and category count are separate; expand Backup contents for the complete list. Destination/profile and schedule/timezone use separate lines. History separates name/date, operation, state and size. Details show structured labels and values, categories, wrapped hashes/errors and unavailable duration/size as a dash. No job, schema or retention changes.

---

# Backup and restore (0.3.0-beta.26)

Development preview, off by default. Administrator-only; state changes, transfers, tests and restores require MFA/passkey login within the last ten minutes. Not a qualified PEC preservation service. Real PostgreSQL, compiled UI, storage/provider and recovery tests are release gates.

## Select individual categories

Administration > Backup and restore: up to 50 independent plans, configuration/data/full presets and individually selectable categories. Each selection covers whole tables/datasets, not individual mailboxes or users.

| Category | Contents |
|---|---|
| Administration settings | Authentication, IP, sessions, audit/syslog, bulk and backup policy, plans and encrypted profiles |
| Users, groups and factors | Local/LDAP identities, memberships, password hashes, TOTP/passkeys |
| Roles, permissions and tokens | PEC roles, user/group grants, token records (revoked on recovery) |
| PEC mailboxes and credentials | IMAP/SMTP, external archives, mappings/cursors |
| LDAP, SMTP, Graph and Web Push | Settings and encrypted secrets |
| Theme, logo and branding | Settings and logo |
| Rules, contacts and preferences | Labels, assignment rules, contact books and email preferences |
| PEC messages and receipts | DB records, statuses, receipts, assignments, labels, IMAP locations |
| Original EML and PEC attachments | Exact referenced EML bytes, attachments inside MIME |
| Audit and integrity evidence | Events, expiry proof and forwarding queue |
| Drafts and campaigns | Drafts/files, campaigns, recipients, binary attachments |
| Notification history | In-app records |

The first seven are config-only. Runtime sessions/challenges, quota/health snapshots, push subscriptions/queues, email outbox and backup job catalogue are excluded. Original APP_ENCRYPTION_KEY and recovery key are not in the archive. External trust/TSR/CA/checkpoint mounts, environment/host secrets, externally managed rclone profiles, images, OS/proxy/collector logs must be backed up independently. Logical database export, not native pg_dump; keep native database backups as well. PostgreSQL repeatable-read snapshot, streamed table records, referenced EML validated against size and available hash; concurrent deletion/missing files fail the job rather than advertising a valid incomplete copy. DB-only cannot reconstruct original PEC bytes.

## Docker setup

Provide private `/data/backups` storage, preferably a separate physical filesystem (named volume alone does not ensure this). Size for snapshot, encryption, verification and remote readback at once. Defaults BACKUP_MAX_BYTES=107374182400 (100 GiB archive and payload), BACKUP_MIN_FREE_BYTES=2147483648 (2 GiB reserve). Free-space checks cannot reserve space against other processes. Protect/encrypt the private staging filesystem at rest; crash remnants may remain until cleanup. Generate a separate recovery key once: `umask 077; python3 -c 'from secrets import token_bytes; from base64 import urlsafe_b64encode; print(urlsafe_b64encode(token_bytes(32)).decode())' > /private/new-backup-key` (new path, never overwrite). Mount read-only in API/worker at `/run/secrets/xtrapec_backup_key`, readable by UID 10001. Retain both keys offline separately from backups; do not share them in logs/chat. Enable BACKUP_ENABLED=true after preflight. BACKUP_RESTORE_ENABLED remains false until an isolated target exists. Single coordinator, approximately 15-second backup polling. Configure external reverse proxy body-size, timeout and buffering rules for streaming uploads/downloads.

## Destinations

Local storage: config-only, mandatory 1-7 day retention. Browser download: manual encrypted streaming, temporary archive removed after server-side completion or 24h TTL; verify the downloaded SHA256, server completion cannot prove disk persistence. NFS/SMB/NAS: mount on Docker host then in API/worker at `/backup/remote`, create unique `.xtrapec-backup-target` marker on actual remote filesystem and existing writable dedicated subfolder; specify marker and relative path. Missing mount fails closed, not fallback to local.

S3-compatible: AWS/Other, HTTPS endpoint (mandatory Other), region/access/secret key; bucket/prefix as relative plan path. Test each MinIO, Wasabi, B2 S3 deployment. SFTP: host/port/user, password or private key file and trusted `known_hosts` (relative to private `/run/backup-config`); remote shell disabled. SharePoint: rclone onedrive documentLibrary drive ID, root folder ID, OAuth token and optional client ID/secret; Microsoft Graph with minimum privileges. Google Drive: root folder ID, optional shared-drive ID, OAuth token and client ID/secret where required. Dedicated path. Do not use the project owner's Drive for installation backups.

GUI accepts typed provider settings, encrypts credentials at rest and never returns them; temporary rclone configuration in `/dev/shm`, managed refresh token persisted encrypted. Obtain initial OAuth JSON (including refresh token) via authorized external `rclone config`/`rclone authorize`; no integrated consent wizard. Alternatively mount preconfigured private writable `rclone.conf` at `/run/backup-config/rclone.conf` with same TLS/host-key/folder constraints. Create new profile to replace an old one; old archives retain old association. Test destination writes/reads/deletes a probe. Real backup verifies remote full readback SHA256; transfer cost possible. No guarantee of provider durability, immutability or permanent deletion from trash. Configure least privileges, independent/WORM copies and provider policies separately.

## Scheduling, retention and monitoring

Manual or daily schedules at chosen local HH:MM/IANA timezone; once per local date, catch up today's due job only, not every missed day. Browser download cannot be scheduled. Local configuration retention 1-7 days, enforced while worker operates. Remote retention arbitrary positive days or unlimited (platform numeric representation applies); use original job policy, only owned objects, preserve last recorded good remote copy per plan/destination. Test that it still exists periodically. Fail closed on destination change. Interrupted job fails without automatic ambiguous retry; inspect any orphan provider object manually. Paginated catalogue reports timestamps, status, size, hash, duration and destination; health reports last/next, last verified archive, last isolated restore, queue. Automatic failure in-app admin notification and system email if configured. No real SMTP/provider test in local QA.

## Isolated selective restore

1. Choose Prepare restore from a completed backup or import `.xpb`; wait for verified completion, then select available categories. Authenticated AES-256-GCM chunks/EOF and manifest/table/file hashes; tar payload, schema `023_backups`, original app key required. No archive-supplied SQL executed. Versioned development format, not a qualified preservation standard.
2. DBA prepares a **differently named** PostgreSQL database with schema 023 and separate EML volume (new migrated or coherent clone); stop all clone app/worker processes, block provider egress, retain target snapshot. On target DB create `CREATE TABLE xtrapec_restore_target (marker text NOT NULL);` insert one randomly generated UUID; place identical UUID in `.xtrapec-isolated-restore` at separate target volume root. No live DB/volume, aliases, nested mounts or symlinks. This marker is an operator assertion, not proof of offline status.
3. Mount private target URL only in worker at `/run/secrets/xtrapec_restore_url:ro`, target volume `/recovery/mail`; enable BACKUP_RESTORE_ENABLED=true. GUI requires fresh strong login, selection and explicit confirmation. Actual database name/schema and both markers checked. Never send target URL or recovery key to API.
4. Transactional primary-key merge without deleting existing PEC; FK/unique checks and immutable message/audit/EML conflicts fail. Config-only preserves existing cursors, new folders begin at 1. Dependencies must already exist in target or be restored together: messages need matching identities/mailboxes/files; rights need identities/mailboxes; audit may require history. Not destructive point-in-time overwrite. Recovery revokes sessions, tokens, credential cache; disables all mailbox sync, LDAP, SMTP, push, bulk campaigns, syslog/pruning and backup schedules; no automatic sends or replay; reconcile uncertain/out-of-snapshot sends. If conflict/uncertain commit, inspect or discard the clone, no automatic retry.
5. Validate ACL, exact EML hashes, owner/factors, credentials, logs and completeness before any authorized cutover. Full real PostgreSQL restore/drill, RPO/RTO, cutover/rollback and disaster recovery runbook remain subsequent acceptance work. CLI offline shares target validation: `python -m app.cli.restore_backup --archive /path/archive.xpb --target-url-env XTRAPEC_RESTORE_DATABASE_URL --mail-root /recovery/mail --groups admin appearance --confirm-isolated ISOLATED-OFFLINE-CLONE`. Set target URL via private environment, original keys; omit groups to restore all present categories. Never promote automatically or connect clone to real PEC providers.

## API

`/api/v1/backups`: GET catalogue offset/limit; POST `/remotes`, POST `/plans`, PUT `/plans/{id}`, POST `/plans/{id}/run` and `/test`; POST `/jobs/{id}/stage`, POST `/import` (octet-stream, Content-Length), GET `/jobs/{id}/download`, POST `/jobs/{id}/restore` with groups and confirmation=ISOLATED-OFFLINE-CLONE. Admin sessions only, existing CSRF and recent strong authentication for operations, no range/cross-site download. No generic API token access. Pending/running/ready/failed/expired/consumed states; backup/test/stage/import/restore are distinct. See isolated instance OpenAPI.


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.
Format 1 schema 023 logical backups are readable on 024; restore only to an isolated clone already migrated to 024. Runtime storage state excluded.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.
