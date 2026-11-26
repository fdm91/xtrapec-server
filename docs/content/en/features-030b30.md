> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

# Beta.30 — configuration and monitoring

Development candidate, not approved for distribution. The HIGH/CRITICAL gate remains blocked pending new evidence and review.

## External database (PostgreSQL 17)

The integrated database remains the default. For a new external installation select **only** `compose.external.yaml` (local build) or `compose.external.prod.yaml` (published images once available), never overlay either on the integrated topology. No local db service or dependency. Provision a dedicated empty PostgreSQL 17 database and non-superuser owner without CREATEDB, CREATEROLE, REPLICATION or BYPASSRLS; grant public schema USAGE/CREATE. Require a writable primary, trusted CA and matching TLS hostname. Limit firewall and pg_hba.conf to authorized clients; do not expose the database to the Internet.

| `.env` / Portainer setting | Value |
|---|---|
| `EXTERNAL_POSTGRES_HOST` | Certificate-matching FQDN |
| `EXTERNAL_POSTGRES_PORT` | 5432 or dedicated port |
| `POSTGRES_DB`, `POSTGRES_USER` | Dedicated database and role |
| `EXTERNAL_POSTGRES_PASSWORD_FILE` | Absolute host path to password file |
| `EXTERNAL_POSTGRES_CA_FILE` | Absolute host path to PEM CA |

Make the password file readable only by application UID/GID 10001 (0400); mount password and CA read-only for migrate, API and worker. Never place secrets in URLs, logs or sources. Preserve `APP_ENCRYPTION_KEY`. External mode rejects conflicting DATABASE_URL/inline password, host db or incomplete settings; verify-full is mandatory. Read-only preflight verifies database, role, PostgreSQL 17, writable primary, TLS and permissions before migration/startup. No automatic fallback. `docker compose -f compose.external.yaml config --quiet` validates configuration, not connectivity. API and worker wait for successful migration. Existing installations require a separate, planned migration: freeze writes/sending, back up coherent DB+EML, validate isolated restore, preserve encryption key, permissions and IMAP cursors, verify destination then explicitly cut over with rollback plan. Never run old and new workers concurrently. Do not initialize an alternate database on failure. No other database engines or major PostgreSQL versions in this profile.

## Version information

After full authentication click the footer version for the shared dialog, installed application version, local IT/EN release notes, channel latest, architecture and last check. Login/MFA footer stays plain text. Explicit check only: no pull, Docker socket or automatic update. Configure `UPDATE_IMAGE_NAMESPACE` only after the official public Docker Hub repositories `xtrapec-api` and `xtrapec-web` exist. Fixed HTTPS Docker Hub requests, match each architecture's latest digests to a common explicit version for both images, not unrelated newer tags. Cache valid results for 15 minutes and failures for 2 minutes per process; distinguish unpublished, unavailable, inconsistent, stale and rate-limited states. Search is bounded to two pages (200 tags per repository). Matching version does not attest the local image digest. Approved public RCs may be latest; stable remains separate.

## Host storage monitoring

Optional Linux host collector and systemd timer: statvfs for actual root and optional local Docker, EML, backup and integrated PostgreSQL directories, grouped by device. No file contents, network calls, Docker socket or full host mounts in application containers. Do not use potentially blocking network mounts or mislabel remote PostgreSQL storage as local. After operator approval, install collector and service/timer files using the commands in the [Italian guide](../funzioni-030b30.md#monitoraggio-dello-spazio-host). Root-owned `/var/lib/xtrapec-monitor` must not be writable by other users. Use a systemd drop-in to reset ExecStart and supply optional `--docker`, `--mail`, `--backup`, `--postgres` with real existing absolute local paths. Root collector has systemd hardening and no network. Mount only the snapshot directory read-only at `/run/xtrapec-monitor` for API and worker and set `HOST_STORAGE_MONITOR_ENABLED=true`; the optional `compose.storage.yaml` overlay implements this. Merge these settings into the existing Portainer stack without replacing existing volumes. Do not activate before a valid snapshot exists. QA does not install systemd units.

Administration > Monitoring shows total, used and available GiB, df-style used/(used+available), timestamp and state. Reserved blocks may account for the difference between total and used+available. Normal up to 80%, amber >80% and <=90%, red >90%; exact unrounded comparison. Samples older than 180 seconds are stale; missing or invalid samples are unavailable. Neither triggers a false recovery. The coordinator persists transitions, creates in-app notices for active admins, and optionally queues email when system and personal sync-error email preferences allow it. Recipient eligibility is rechecked before sending. No repeat in the same severity band; return to normal triggers recovery. Changes in filesystem role grouping can establish a new state. Alert timing depends on worker cycles. Remote database disk is explicitly not measured. Disable the timer and mount/setting for rollback after review; do not remove data.

## QA and security

Additive migration `024_storage_monitor` adds one runtime-state table, no PEC rewrites. Portable format 1 schema 023 archives remain readable by 024; restore only to an isolated clone already upgraded to 024. Runtime storage-alert state is excluded and reset on recovery. No backward restore/downgrade. Run `QA_LOW_MEMORY=1 bash scripts/check_candidate_030b30.sh` on the authorized Docker host. It includes new isolated PostgreSQL TLS and wrong-hostname rejection checks and correlated image scans. Actual Docker acceptance is pending. No production deployment or publication.
