# Docker Compose installation

## 1. Select a package

These files are adapted from the 0.8.2 source Compose files for isolated new installations. Approved local images are required; no unverified tag pulls or deployment-time builds. The original reference template is available separately. For existing installations see [upgrades](upgrade.md).

| Topology | Download |
|---|---|
| Integrated PostgreSQL | [compose.integrated.yaml](../downloads/compose.integrated.yaml) |
| External PostgreSQL | [compose.external.yaml](../downloads/compose.external.yaml) |
| Environment | [env.example.txt](../downloads/env.example.txt) |
| Original reference | [compose.prod.yaml](../downloads/source-compose.prod.yaml) · [external](../downloads/source-compose.external.prod.yaml) |

Integrated starts `db`, `migrate`, `api`, `worker`, `web`; external omits `db`. Migrator must exit 0 before API startup. The worker handles synchronization, sending and other queues. Web binds `127.0.0.1:8088` by default; DB and API are not published. A containerized proxy should use the [Portainer](portainer.md) template instead.

## 2. Prepare the files

Choose a new project name and dedicated directory. Download the Compose and environment example from the table, verify the version and transfer to the server. Integrated example:

```bash
mkdir -p /opt/xtrapec-new
cd /opt/xtrapec-new
umask 077
cp env.example.txt .env
chmod 600 .env
```

Edit `.env` locally; replace **all** applicable `CHANGE_ME` values. External DB variables are not needed for integrated topology. Generate unique secrets, never reuse another installation's key. Generate a Fernet-compatible key and random DB password:

```bash
python3 -c 'import secrets,base64;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())'
openssl rand -hex 32
```

Store both in a secret manager. Set a controlled bootstrap email and unique password. Never publish `.env` or screenshots of secrets. Configure HTTPS RP ID and origin (replace `pec.example.invalid` and `https://pec.example.invalid`). See [environment reference](configuration.md).

## 3. Preflight without startup

Set `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE`, `XTRAPEC_POSTGRES_IMAGE` to the exact approved, locally loaded image references. Verify each using `docker image inspect REFERENCE`. Candidates do not imply published tags; obtain source and built images through the maintainer's QA process, never use `latest`. Stop if any image is missing.

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env config --quiet
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env config --images
docker ps --format 'table {{.Names}}	{{.Status}}'
docker volume ls
ss -lnt
```

Ensure project and volumes are new, loopback port free and no conflicts. Do not print full `docker compose config`: it contains secrets. For external DB complete its chapter and replace the filename in commands.

## 4. Start without the worker

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env up -d --pull never db migrate api web
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env ps -a
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env logs --tail 80 migrate api web
curl -fsS http://127.0.0.1:8088/api/health
```

Omit `db` for external DB. Migrator must be `Exited (0)`, API healthy and web reachable. Do not bypass dependencies or failed migrations. Configure HTTPS before login, complete [first access](first-access.md), verify account permissions and intended test mailbox. Never enter real credentials in a demo.

## 5. Enable the worker when authorized

Only after checks, with no competing coordinator on this DB and a test mailbox configured:

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env up -d --pull never worker
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env logs --tail 80 worker
```

The worker can perform real external actions. Test synchronization, download and one test PEC to a consenting recipient. Verify receipts, audit and backup. Stop a new instance using `docker compose -p xtrapec-new -f compose.integrated.yaml stop`; do not use `down -v`, `prune` or deletion. [Acceptance](acceptance.md) remains mandatory.


## Complete integrated Compose

The block below is identical to this version's download. Use the complete file without removing dependencies, networks or volumes. Set variables before starting.

```yaml
# XtraPEC 0.8.2 - NEW ISOLATED INSTALLATION ONLY / NUOVA INSTALLAZIONE ISOLATA
# Local approved images required. No automatic pull or build. Do not overwrite existing stacks.
x-backend-env: &backend-env
  DATABASE_MODE: integrated
  POSTGRES_HOST: db
  UPDATE_IMAGE_NAMESPACE: ${UPDATE_IMAGE_NAMESPACE:-}
  UPDATE_AUTO_CHECK: ${UPDATE_AUTO_CHECK:-false}
  UPDATE_CHANNEL: ${UPDATE_CHANNEL:-latest}
  HOST_STORAGE_MONITOR_ENABLED: ${HOST_STORAGE_MONITOR_ENABLED:-false}
  POSTGRES_DB: ${POSTGRES_DB:?Configure POSTGRES_DB}
  POSTGRES_USER: ${POSTGRES_USER:?Configure POSTGRES_USER}
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Configure POSTGRES_PASSWORD}
  APP_ENCRYPTION_KEY: ${APP_ENCRYPTION_KEY:?Configure APP_ENCRYPTION_KEY}
  BOOTSTRAP_ADMIN_EMAIL: ${BOOTSTRAP_ADMIN_EMAIL:-}
  BOOTSTRAP_ADMIN_PASSWORD: ${BOOTSTRAP_ADMIN_PASSWORD:-}
  COOKIE_SECURE: ${COOKIE_SECURE:-true}
  STORAGE_ROOT: /data/mail
  PROVIDER_RETENTION_ENABLED: ${PROVIDER_RETENTION_ENABLED:-false}
  PROVIDER_RECOVERY_ROOT: ${PROVIDER_RECOVERY_ROOT:-}
  BACKUP_ENABLED: ${BACKUP_ENABLED:-false}
  BACKUP_RESTORE_ENABLED: ${BACKUP_RESTORE_ENABLED:-false}
  BACKUP_RESTORE_URL_FILE: /run/secrets/xtrapec_restore_url
  BACKUP_RESTORE_ROOT: /recovery/mail
  BACKUP_MAX_BYTES: ${BACKUP_MAX_BYTES:-107374182400}
  BACKUP_MIN_FREE_BYTES: ${BACKUP_MIN_FREE_BYTES:-2147483648}
  BACKUP_ROOT: /data/backups
  BACKUP_KEY_FILE: /run/secrets/xtrapec_backup_key
  BACKUP_RCLONE_CONFIG: /run/backup-config/rclone.conf
  BACKUP_MOUNT_ROOT: /backup/remote
  MAX_MESSAGE_BYTES: ${MAX_MESSAGE_BYTES:-150000000}
  APP_WEBAUTHN_RP_ID: ${APP_WEBAUTHN_RP_ID:-}
  APP_WEBAUTHN_ORIGIN: ${APP_WEBAUTHN_ORIGIN:-}
  APP_ANDROID_PASSKEY_PACKAGE: ${APP_ANDROID_PASSKEY_PACKAGE:-}
  APP_ANDROID_PASSKEY_CERT_SHA256: ${APP_ANDROID_PASSKEY_CERT_SHA256:-}
  PEC_TRUST_BUNDLE: ${PEC_TRUST_BUNDLE:-}
  PEC_HISTORICAL_BUNDLE: ${PEC_HISTORICAL_BUNDLE:-}
  PEC_TSA_BUNDLE: ${PEC_TSA_BUNDLE:-}
  PEC_TIMESTAMP_DIR: ${PEC_TIMESTAMP_DIR:-}
  WORKER_MODE: ${WORKER_MODE:-combined}
  WORKER_IMAP_CONCURRENCY: ${WORKER_IMAP_CONCURRENCY:-1}
  SYSLOG_CA_FILE: ${SYSLOG_CA_FILE:-}
  AUDIT_CHECKPOINT_DIR: ${AUDIT_CHECKPOINT_DIR:-}
  AUDIT_CHECKPOINT_INTERVAL_HOURS: ${AUDIT_CHECKPOINT_INTERVAL_HOURS:-0}

services:
  db:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_POSTGRES_IMAGE:?Use the exact PostgreSQL digest from the release manifest}
    pull_policy: never
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?}
      POSTGRES_USER: ${POSTGRES_USER:?}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 10s
      timeout: 5s
      retries: 10
    networks: [appnet]

  migrate:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    environment: *backend-env
    command: ["alembic", "upgrade", "head"]
    depends_on:
      db: { condition: service_healthy }
    restart: "no"
    networks: [appnet]

  api:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    environment: *backend-env
    volumes:
      - mail_data:/data/mail
      - backup_data:/data/backups
      # Optional operator-provisioned mounts; enable BACKUP_ENABLED only after setup.
      # - /private/xtrapec-backup-key:/run/secrets/xtrapec_backup_key:ro
      # - /mnt/independent-provider-vault:/recovery/provider-vault
      # - /private/xtrapec-rclone:/run/backup-config
      # - /mnt/backup:/backup/remote
      # Optional recovery clone ONLY on worker; separate DB and volume.
      # - /private/xtrapec-restore-url:/run/secrets/xtrapec_restore_url:ro
      # - /mnt/xtrapec-recovery-mail:/recovery/mail
    depends_on:
      migrate: { condition: service_completed_successfully }
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=5)"]
      interval: 15s
      timeout: 8s
      retries: 6
    networks: [appnet]

  worker:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    command: ["python", "-m", "app.worker"]
    environment: *backend-env
    volumes:
      - mail_data:/data/mail
      - backup_data:/data/backups
      # Optional operator-provisioned mounts; enable BACKUP_ENABLED only after setup.
      # - /private/xtrapec-backup-key:/run/secrets/xtrapec_backup_key:ro
      # - /mnt/independent-provider-vault:/recovery/provider-vault
      # - /private/xtrapec-rclone:/run/backup-config
      # - /mnt/backup:/backup/remote
      # Optional recovery clone ONLY on worker; separate DB and volume.
      # - /private/xtrapec-restore-url:/run/secrets/xtrapec_restore_url:ro
      # - /mnt/xtrapec-recovery-mail:/recovery/mail
    depends_on:
      migrate: { condition: service_completed_successfully }
    networks: [appnet]

  web:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_WEB_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    ports:
      - "127.0.0.1:${APP_HTTP_PORT:-8088}:8080"
    depends_on:
      api: { condition: service_healthy }
    networks: [appnet]

networks:
  appnet:
volumes:
  backup_data:
  postgres_data:
  mail_data:
```


## Obtaining images (verified source)

Before image publication a maintainer can build the candidate from an authorized source archive. Use a separate build host with adequate storage/RAM, verify external SHA256 and internal manifest, enter extracted version 0.8.2. The exact development QA script is:

```bash
sha256sum -c SOURCE_SHA256SUMS.txt
gh workflow run ci.yaml -R fdm91github/xtrapec --ref develop
# After CI succeeds on the exact commit:
gh workflow run candidate.yaml -R fdm91github/xtrapec --ref develop
```

The hosted runner uses the exact CI-approved commit, pinned base references, separate Alpine test target and runtime images, isolated PostgreSQL and HTTP smoke, raw Trivy scans and SBOM. It retains the exact three tested images only when the automated gates pass. A private candidate archive is not an approved registry release; separate review, staging, full QA, DR and HTTPS documentation approval remain mandatory. Do not build on existing production hosts.

## Operational references

[Deployment selection and first installation](deployment-path.md) · [Network, firewall and HTTPS exposure](network-production.md) · [Production acceptance and checks](production-checklist.md) · [Versions, tags and channels](release-channels.md)

## Interpret first startup

Using the project and file chosen above, run `docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env ps -a` (use actual external DB file if applicable). Integrated DB must be healthy; migrate must finish with exit code 0; API/web must be running and healthy. Migrator is a one-shot process: `Exited (0)` is expected, not a reason for continuous restart. Migration failure blocks writers; do not use `alembic stamp` to bypass it. Read relevant logs only and never share interpolated configuration dumps.

Check local web from the host, for example `curl -fsS http://127.0.0.1:8088/api/health` if the selected template mapping and route apply. Then verify HTTPS proxy, owner login, mode and schema; ensure no worker is running yet. Before enabling sync prepare rights, test target, backups and provider checks. If installation fails, do not blindly delete volumes: identify those created by the new project, stop only that project and retain evidence/volumes. Correct the specific cause and resume from a consistent point. For migrated data use a recovery plan, not tag-only rollback.

## Identifying the 0.8.2 REV2 artifact

Verify the exact REV2 source archive and its manifest before preparing images. Embedded APP_VERSION is 0.8.2: do not replace it with 0.8.2-rev2. The suffix identifies candidate package revision, not a published stable tag. The `source-compose*.yaml` files are unchanged original source references; use the isolated-installation templates only after topology acceptance. Never import old private Portainer templates over an existing encrypted archive. For an existing instance follow [upgrade](upgrade.md).

## Candidate 0.8.2 packaging

The new API image uses Python 3.13 on Alpine and retains UID/GID `10001:10001`; runtime dependency versions are constrained to those observed in the AMD64 lab. Runtime images do not provide `pip` or `ensurepip`; the `qa` build target is for testing only, not installation. Web runs non-root Nginx on internal port `8080`; the host mapping remains `127.0.0.1:${APP_HTTP_PORT:-8088}`. A Docker/NPM proxy must reach the Web alias on `8080`, not `80`. Integrated PostgreSQL 17 starts directly as user `postgres`, without `gosu` or automatic root volume ownership repair. Do not replace images independently of their corresponding port mappings.

Before upgrading, inspect the new image's actual UID/GID in a lab and compare existing PGDATA and mount ownership/modes; Docker handles fresh named volumes, while operators must provision bind mounts. Never use `chmod -R 777` or indiscriminate chown: stop on a mismatch, validate an isolated clone with a coherent DB/EML/key backup and approve targeted remediation. Preserve project, volumes and encryption key. This candidate is not approved for deployment; exact CI, image/digest, QA, restore and HTTPS documentation gates are required before release.


## Android 0.8.3

For 0.8.3 never put Firebase credentials in Compose, .env, images or repository. Native feature is included but not operational until official gateway and new APK. Additive migration 037: coherent backup and restore test before upgrade; schema 036 remains readable by decoder; no automatic downgrade. Historical 0.8.2 image digests/manifests are not valid for 0.8.3. Lab only; see [notes](release-notes.md).

### Private 0.8.3 candidate — native integration

The private rootless path integrates signed OpenSSL 3.5.9-r9000, Cryptography 50.0.2 with OpenSSL 4.0.3 and gRPC 1.85.4 with the BoringSSL backport, preserving locked libpq 18.7-r0 and the qualified rclone binary. Effective recipes are generated from the exact source, not experimental images; all input hashes, native/TLS/CMS/CRL tests, QA, Compose, raw scans and SBOMs are mandatory. The actual build has not yet been attested. Publisher remains blocked; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` and `fdm91/xtrapec:X.X.X` are the requested API alias contract to qualify, not monolithic images or already published tags. Approved Compose retains separate API/Web/PostgreSQL images and exact digests. Complete documentation: [docs.xtrapec.it](https://docs.xtrapec.it/).
