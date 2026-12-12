# Environment and configuration

## Where to configure values

[env.example.txt](../downloads/env.example.txt) is a new-install template, not a working configuration. Replace placeholders and choose actual topology. In Portainer use Environment variables, Advanced mode; mounts refer to Docker host. CLI uses protected `.env`. Variables not passed by Compose never reach containers: do not add settings blindly. Preserve keys and DB identity on upgrades. See [external DB](external-db.md) and [security](security.md).


## Initial settings
| Variable | Purpose |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Integrated DB; preserve existing values on upgrades |
| `APP_ENCRYPTION_KEY` | Instance Fernet key; never regenerate during upgrade |
| `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` | First administrator creation only |
| `APP_HTTP_PORT` | Local web port, default 8088 |
| `COOKIE_SECURE` | true with HTTPS; false only for local HTTP testing |
| `APP_WEBAUTHN_RP_ID`, `APP_WEBAUTHN_ORIGIN` | Actual HTTPS RP domain and origin |
| `APP_ANDROID_PASSKEY_PACKAGE`, `APP_ANDROID_PASSKEY_CERT_SHA256` | Optional Android association, empty by default; see [Mobile](mobile.md) |
| `MAX_MESSAGE_BYTES` | Default 150,000,000 bytes; raise only after resource/proxy review |
| `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE`, `XTRAPEC_POSTGRES_IMAGE` | Exact approved manifest references, not example tags |
| `EXTERNAL_POSTGRES_HOST`, `EXTERNAL_POSTGRES_PORT`, `EXTERNAL_POSTGRES_PASSWORD_FILE`, `EXTERNAL_POSTGRES_CA_FILE` | External Compose only; private files and validated CA |
| `WORKER_MODE`, `WORKER_IMAP_CONCURRENCY` | Default combined and 1; avoid competing coordinators |
| `BACKUP_ENABLED`, `BACKUP_RESTORE_ENABLED`, `BACKUP_MAX_BYTES`, `BACKUP_MIN_FREE_BYTES` | Optional backups and isolated restore, initially off |
| `PEC_TRUST_BUNDLE`, `PEC_HISTORICAL_BUNDLE`, `PEC_TSA_BUNDLE`, `PEC_TIMESTAMP_DIR` | Optional read-only trust/evidence |
| `SYSLOG_CA_FILE`, `AUDIT_CHECKPOINT_DIR`, `AUDIT_CHECKPOINT_INTERVAL_HOURS` | Optional TLS logs and checkpoints |
| `HOST_STORAGE_MONITOR_ENABLED`, `PST_IMPORT_ROOT` | Optional storage collector/PST archive dedicated mounts |
| `UPDATE_IMAGE_NAMESPACE`, `UPDATE_AUTO_CHECK`, `UPDATE_CHANNEL` | Update checks, not automatic deployment approval |

Never copy real credentials into guides or logs. Manage functional settings in Administration; TLS, mounts and host secrets remain infrastructure concerns. Preserve DB, EML (`/data/mail`), backups (`/data/backups`) and keys with separate access. API uses internal port 8000, web 8080 and PostgreSQL 5432; do not expose internal ports.

## Reverse proxy and resources
The browser must access frontend and API through the same HTTPS origin. Configure timeouts and body limits for PEC/backup sizes and avoid excessive buffering on large downloads. Require authentication for administrative endpoints; do not expose direct DB/API ports. Validate forwarded IP headers and trusted proxies; do not blindly trust X-Forwarded-For.

## Other backend and Compose settings

Not all are exposed in `.env.example`: change only variables actually passed by your Compose. Never replace secret files with plaintext values.

| Variable | Purpose |
|---|---|
| `DATABASE_MODE` | Integrated/external mode, set by Compose. |
| `POSTGRES_HOST` | Database host; db in integrated Compose. |
| `POSTGRES_PORT` | DB port; default 5432. |
| `POSTGRES_PASSWORD_FILE` | DB password file inside container, for external deployment. |
| `POSTGRES_SSLROOTCERT` | PostgreSQL CA inside container; validate hostname and CA. |
| `DATABASE_URL` | Optional DSN; may contain secrets, never publish. Use only if intended by deployment. |
| `SESSION_HOURS` | Session lifetime, default 8 hours, 1–168. |
| `STORAGE_ROOT` | EML archive root; preserve volume. Default /data/mail. |
| `WORKER_POLL_SECONDS` | Worker poll interval, default 15 seconds, minimum 5. |
| `HOST_STORAGE_SNAPSHOT` | Collector snapshot file, default /run/xtrapec-monitor/storage.json. |
| `BACKUP_ROOT` | Backup root, default /data/backups. |
| `BACKUP_MOUNT_ROOT` | Remote mount, default /backup/remote. |
| `BACKUP_KEY_FILE` | Recovery key file path, default /run/secrets/xtrapec_backup_key. |
| `BACKUP_RCLONE_CONFIG` | rclone config path, default /run/backup-config/rclone.conf. |
| `BACKUP_RESTORE_URL_FILE` | Restore URL file, default /run/secrets/xtrapec_restore_url. |
| `BACKUP_RESTORE_ROOT` | Isolated restore root, default /recovery/mail. |
| `XTRAPEC_IMAGE_NAMESPACE` | Historical sample namespace; use approved image references. |
| `XTRAPEC_TAG` | Historical sample tag; do not use in production without manifest. |
| `APP_VERSION` | Internal version value; never change to simulate a release. |


## Complete `.env` example (new installation)

Never use placeholders in production. The download is reproduced below. External values are commented; external DB password is read from the mounted file.

```dotenv
# XtraPEC 0.8.2 - new isolated installation / nuova installazione isolata
# Replace every CHANGE_ME. Keep existing DB identity and encryption key on upgrades.
XTRAPEC_API_IMAGE=CHANGE_ME_VERIFIED_LOCAL_API_IMAGE
XTRAPEC_WEB_IMAGE=CHANGE_ME_VERIFIED_LOCAL_WEB_IMAGE
XTRAPEC_POSTGRES_IMAGE=CHANGE_ME_VERIFIED_LOCAL_PG17_IMAGE
POSTGRES_DB=xtrapec
POSTGRES_USER=xtrapec
POSTGRES_PASSWORD=CHANGE_ME_RANDOM_PASSWORD
APP_ENCRYPTION_KEY=CHANGE_ME_FERNET_KEY
BOOTSTRAP_ADMIN_EMAIL=admin@example.invalid
BOOTSTRAP_ADMIN_PASSWORD=CHANGE_ME_UNIQUE_OWNER_PASSWORD
COOKIE_SECURE=true
APP_HTTP_PORT=8088
APP_WEBAUTHN_RP_ID=
APP_WEBAUTHN_ORIGIN=
APP_ANDROID_PASSKEY_PACKAGE=
APP_ANDROID_PASSKEY_CERT_SHA256=
MAX_MESSAGE_BYTES=150000000
WORKER_MODE=combined
WORKER_IMAP_CONCURRENCY=1
UPDATE_IMAGE_NAMESPACE=
UPDATE_AUTO_CHECK=false
UPDATE_CHANNEL=latest
BACKUP_ENABLED=false
BACKUP_RESTORE_ENABLED=false
HOST_STORAGE_MONITOR_ENABLED=false
# Only Portainer with a dedicated proxy network / solo Portainer con rete proxy dedicata
XTRAPEC_PROXY_NETWORK=CHANGE_ME_EXISTING_INGRESS_NETWORK
XTRAPEC_WEB_ALIAS=CHANGE_ME_UNIQUE_WEB_ALIAS
# External database ONLY / solo DB esterno: uncomment and fill these, remove POSTGRES_PASSWORD.
# EXTERNAL_POSTGRES_HOST=postgres.example.invalid
# EXTERNAL_POSTGRES_PORT=5432
# EXTERNAL_POSTGRES_PASSWORD_FILE=/secure/xtrapec/postgres.password
# EXTERNAL_POSTGRES_CA_FILE=/secure/xtrapec/postgres-ca.pem
```

## Operational references

[Complete backend environment reference](environment-reference.md)

## Effective configuration inventory

Keep a private inventory of three layers: Compose infrastructure variables (images, DB, ports, mounts), backend Settings (limits/paths) and persistent GUI settings (mailboxes, roles, providers and policies). A model/API or Settings default can differ from a value imposed by Compose; identify which applies. Never change `APP_VERSION` to simulate an upgrade or `APP_ENCRYPTION_KEY` to fix decryption errors. Retain original key and protected copies independent of server.

For infrastructure changes record baseline, identify consumers (migrate/API/worker), assess effect and downtime, validate YAML with `config --quiet` without printing secrets, apply only to intended services and recheck health/schema. Restarting a container does not automatically acquire changed env: controlled recreation is required when definition changes. A GUI setting should instead be saved and reread; application may occur on the next worker cycle rather than immediately. Verify feature with synthetic data and record result. See [environment reference](environment-reference.md).

## Operator provider retention gate (private candidate)

`PROVIDER_RETENTION_ENABLED=false` (secure default); `PROVIDER_RECOVERY_ROOT=` (empty by default). Configure the same independent mount and recovery key on API and worker. The mount must not share the EML storage filesystem. These parameters do not replace per-mailbox GUI policies. Backup, recent restore, permissions and marker requirements: [IMAP](imap.md).
