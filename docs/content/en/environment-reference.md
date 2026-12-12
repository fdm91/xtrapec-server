# Complete backend environment reference

Values below come from this version's `Settings` model. Compose may override backend defaults; not all fields are mapped by templates. Adding a Portainer variable without an `environment` mapping does not change container. Do not change unmapped internal settings without reviewing mounts, networking and restart. Secrets stay local and protected.

## Backend parameters

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `APP_VERSION` | `str` | `'0.8.2'` | — | Embedded application version; do not override. Must match images and schema. |
| `DATABASE_MODE` | `Literal['integrated', 'external']` | `'integrated'` | — | Integrated/external database topology fixed by Compose, not private/enterprise application mode. |
| `POSTGRES_PORT` | `int` | `5432` | `ge=1, le=65535` | PostgreSQL TCP port; external: use EXTERNAL_POSTGRES_PORT. |
| `POSTGRES_PASSWORD_FILE` | `str` | `''` | — | Container path to external DB password file. Mutually exclusive with POSTGRES_PASSWORD and DATABASE_URL. |
| `POSTGRES_SSLROOTCERT` | `str` | `''` | — | PEM CA in container for external DB; verify-full TLS mandatory. |
| `UPDATE_IMAGE_NAMESPACE` | `str` | `''` | — | Verified Docker Hub distributor namespace; empty = not configured. Not a token. |
| `UPDATE_AUTO_CHECK` | `bool` | `True` | — | Background update checks, not installation. New templates default to false. |
| `UPDATE_CHANNEL` | `Literal['latest', 'stable']` | `'latest'` | — | Alias queried by checker: latest or stable. No configurable alpha/beta/rc support in this version. |
| `HOST_STORAGE_MONITOR_ENABLED` | `bool` | `False` | — | Enable storage collector snapshot reads; requires separate collector and mount, not Docker socket. |
| `HOST_STORAGE_SNAPSHOT` | `str` | `'/run/xtrapec-monitor/storage.json'` | — | Internal collector JSON path; not an arbitrary host path. |
| `BACKUP_ROOT` | `str` | `'/data/backups'` | — | Backup spool directory; persistent volume, separate from EML root. Allow staging space. |
| `BACKUP_MOUNT_ROOT` | `str` | `'/backup/remote'` | — | NAS backup mount root, with destination marker and dedicated subdirectory. |
| `BACKUP_KEY_FILE` | `str` | `'/run/secrets/xtrapec_backup_key'` | — | Independent recovery key file mounted read-only in API/worker. Keep offline; never regenerate. |
| `BACKUP_RCLONE_CONFIG` | `str` | `'/run/backup-config/rclone.conf'` | — | rclone config file in private mount; OAuth refresh requires controlled write access. |
| `BACKUP_MAX_BYTES` | `int` | `107374182400` | `ge=1048576` | Backup archive/payload limit in bytes. Default 100 GiB; check space, proxy and restore time. |
| `BACKUP_MIN_FREE_BYTES` | `int` | `2147483648` | `ge=1048576` | Minimum backup disk headroom in bytes. Default 2 GiB; not physically reserved against other writers. |
| `BACKUP_ENABLED` | `bool` | `False` | — | Enable only after mounts, separate key and destination test. Does not create a plan. |
| `BACKUP_RESTORE_ENABLED` | `bool` | `False` | — | Enable recovery against verified clone only, never production database. |
| `BACKUP_RESTORE_URL_FILE` | `str` | `'/run/secrets/xtrapec_restore_url'` | — | Isolated clone DSN file, mount only on recovery worker. Secret. |
| `BACKUP_RESTORE_ROOT` | `str` | `'/recovery/mail'` | — | Clone EML storage with verified marker; never point to live /data/mail. |
| `SYSLOG_CA_FILE` | `str` | `''` | — | CA for TLS syslog collector, inside container. Verify hostname and chain. |
| `PEC_TRUST_BUNDLE` | `str` | `''` | — | Verified PEM CA/CRL bundle for current PEC evidence; optional read-only mount. Not legal validity guarantee. |
| `PEC_HISTORICAL_BUNDLE` | `str` | `''` | — | Historical trust bundle for PEC evidence; do not substitute current bundle without validation. |
| `PEC_TSA_BUNDLE` | `str` | `''` | — | TSA CA bundle for timestamp verification, not a timestamping service. |
| `PEC_TIMESTAMP_DIR` | `str` | `''` | — | External timestamp evidence directory, read-only mount, preserve integrity and provenance. |
| `WORKER_MODE` | `Literal['combined', 'coordinator', 'imap']` | `'combined'` | — | combined: single complete worker; coordinator and imap for advanced tested topologies. Never duplicate coordinator. |
| `WORKER_IMAP_CONCURRENCY` | `int` | `1` | `ge=1, le=4` | Concurrent IMAP syncs per worker; start at 1, increase only with measured resources and quotas. |
| `AUDIT_CHECKPOINT_INTERVAL_HOURS` | `int` | `0` | `ge=0, le=168` | Checkpoint interval in hours; 0 disables. Requires separately protected destination and validation. |
| `AUDIT_CHECKPOINT_DIR` | `str` | `''` | — | Audit checkpoint directory; copy to independent storage, not same database alone. |
| `DATABASE_URL` | `str \| None` | `None` | — | Historical development/test DSN override; forbidden with external database mode. Do not bypass preflight. |
| `POSTGRES_DB` | `str` | `'megapec'` | — | Dedicated DB name. Preserve identity on upgrades; template xtrapec, backend default megapec. |
| `POSTGRES_USER` | `str` | `'megapec'` | — | Non-elevated schema-owner role for external DB; template xtrapec. Do not use external superuser. |
| `POSTGRES_PASSWORD` | `str` | `''` | — | Random integrated DB password; file for external DB. Do not rotate only env of initialized DB. |
| `POSTGRES_HOST` | `str` | `'db'` | — | db in integrated topology; verified hostname other than db for external DB. |
| `APP_ENCRYPTION_KEY` | `str` | `''` | — | Persistent instance Fernet key for secrets and encrypted archive. Generate once; loss may make data unreadable. |
| `COOKIE_SECURE` | `bool` | `True` | — | true for HTTPS, required in production; false only in isolated loopback HTTP lab. |
| `SESSION_HOURS` | `int` | `8` | `ge=1, le=168` | Fallback session duration in hours before UI policy exists; does not override saved policy. |
| `BOOTSTRAP_ADMIN_EMAIL` | `str` | `''` | — | First owner email used only on uninitialized DB. Does not reset existing accounts. |
| `BOOTSTRAP_ADMIN_PASSWORD` | `str` | `''` | — | Unique initial policy-compliant password, remove from environment after verified bootstrap. |
| `STORAGE_ROOT` | `str` | `'/data/mail'` | — | Root of encrypted EML/attachments. API and worker must share the same volume. |
| `PST_IMPORT_ROOT` | `str` | `''` | — | Optional isolated protected PST import directory; follow dedicated procedure and authorized files. |
| `WORKER_POLL_SECONDS` | `int` | `15` | `ge=5` | Seconds between worker cycles, separate from each mailbox poll_seconds. |
| `MAX_MESSAGE_BYTES` | `int` | `150000000` | `ge=1048576` | Application message limit in bytes; distinct from HTTP and provider limits. Check memory and full EML. |
| `APP_WEBAUTHN_RP_ID` | `str` | `''` | — | RP domain without scheme or port, matching origin and certificate. Changing it may break existing passkeys. |
| `APP_WEBAUTHN_ORIGIN` | `str` | `''` | — | Exact HTTPS origin, no path; include nonstandard port if present. Empty: do not enable passkeys without configuration. |
| `APP_ANDROID_PASSKEY_PACKAGE` | `str` | `''` | — | Empty disables; `it.xtrapec.android` for official app, `it.xtrapec.android.test` for isolated lab only. Also requires fingerprint, canonical HTTPS and Secure cookies. |
| `APP_ANDROID_PASSKEY_CERT_SHA256` | `str` | `''` | — | Public SHA-256 fingerprint of the APK signing certificate, 64 hex characters or 32 colon-separated octets. Not the TLS certificate or Play upload key. |

## Orchestration variables (not backend Settings)

| Name | Set when | Example/limit |
|---|---|---|
| XTRAPEC_API_IMAGE | always | approved API digest shared by migrator/API/worker |
| XTRAPEC_WEB_IMAGE | always | matching web digest |
| XTRAPEC_POSTGRES_IMAGE | integrated DB | tested PG17 digest; not external DB |
| APP_HTTP_PORT | CLI | default 8088, 127.0.0.1 only; check unused port |
| XTRAPEC_PROXY_NETWORK | Portainer | existing dedicated external bridge |
| XTRAPEC_WEB_ALIAS | Portainer | unique web alias, NPM upstream:8080 |
| EXTERNAL_POSTGRES_HOST | external DB | hostname with verifiable TLS SAN |
| EXTERNAL_POSTGRES_PORT | external DB | default 5432 |
| EXTERNAL_POSTGRES_PASSWORD_FILE | external DB | absolute host private password file |
| EXTERNAL_POSTGRES_CA_FILE | external DB | absolute host PEM CA file |

## Apply a change

Save previous YAML/env privately, review diff, validate `docker compose config --quiet` (do not print resolved config), plan recreation of affected services only. Changing `.env` or Portainer variables is not applied by simple restart: recreate according to plan. Never change key, storage root, DB name or volumes to fix startup. Verify health, schema, mounts, provider and audit after change. For backup, collector or trust bundle explicitly add mounts; string value alone creates no file.

## Using reference defaults

The 45 settings derive from the selected version's `Settings`. Not all appear in minimal templates. For example `WORKER_POLL_SECONDS` backend default is 15 and minimum 5, `WORKER_IMAP_CONCURRENCY` default 1 maximum 4, while `UPDATE_AUTO_CHECK` is true in model but false in candidate template. `POSTGRES_DB` and `POSTGRES_USER` have historical `megapec` backend defaults but new templates explicitly use `xtrapec`; do not rename an existing DB to match. File paths are inside containers: a host file is not readable without appropriate mount. Never include real `APP_ENCRYPTION_KEY`, password or token in a report. Record presence, vault reference and usage verification only. After env changes test consumers and retain previous coherent configuration, particularly DB and keys.
