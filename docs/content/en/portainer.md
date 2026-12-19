# Portainer installation

## 1. Prerequisites and files

Use Portainer Docker Standalone on the same Engine as the reverse proxy for the ingress templates. These are not Swarm stacks. Images must exist locally, the dedicated bridge network must exist and be reachable by the proxy, and resources must not belong to another project.

| Database | Preflight without worker | Sync with worker |
|---|---|---|
| Integrated | [Preflight YAML](../downloads/portainer.integrated.preflight.yaml) | [Sync YAML](../downloads/portainer.integrated.sync.yaml) |
| External | [Preflight YAML](../downloads/portainer.external.preflight.yaml) | [Sync YAML](../downloads/portainer.external.sync.yaml) |

Download [env.example.txt](../downloads/env.example.txt). Do not change existing NPM Compose or reuse another PEC stack's networks without reviewing the topology.

## 2. Create the stack

1. Select the correct Docker environment, **Stacks → Add stack**.
2. Choose a unique name, for example `xtrapec-new`. This determines volume names and must remain unchanged in subsequent phases.
3. Choose **Web editor** and paste the full preflight YAML, or upload the YAML file.
4. Under Environment variables, Advanced mode, paste the locally completed environment example. Replace applicable placeholders. Use unique secrets as described in the [Compose guide](installation.md), exact local images, secure cookies and actual HTTPS RP ID/origin. Set `XTRAPEC_PROXY_NETWORK` to the exact network and `XTRAPEC_WEB_ALIAS` to an unused alias such as `xtrapec-new-web`. External password/CA files are on the Docker host, not inside Portainer.
5. Ensure there are no published host ports, only `web` joins ingress, and no unrelated production mounts or volumes. Do not force image pulls.
6. Deploy the stack. Check DB healthy (integrated only), migrator Exited 0, API healthy and web started; no worker. If any fail, review only the affected stack logs and stop.

## 3. Set up NPM

Create a new Proxy Host with dedicated DNS name, `http` scheme, hostname matching `XTRAPEC_WEB_ALIAS`, port `8080`. NPM and `web` must share the network. Set valid TLS, Force SSL after checking, and private access until acceptance. No proxy restart is needed to create a vhost. See [reverse proxy](proxy.md). Complete the first login and wizard.

## 4. Enable synchronization

Open **Stacks → xtrapec-new → Editor**, replace YAML with the sync file for the **same topology and version**. Keep name, variables and volumes. Review the diff: add worker, do not change DB, key, images or mounts. Update without forced pulls. Check logs and health, test with an isolated mailbox. Never run competing coordinators on one DB. If checks fail, stop only the affected worker/stack and restore the preflight YAML without deleting volumes.

## 5. Post-installation check

From SSH, without printing environment:

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new
docker network inspect NETWORK_NAME --format '{{range .Containers}}{{println .Name}}{{end}}'
```

Replace `NETWORK_NAME`. Verify HTTPS through a browser and authorized account, version/schema, no direct DB/API exposure and existing services still reachable. Securely save Compose and variables; complete [acceptance](acceptance.md).


## Integrated YAML — preflight (no worker)

Copy this complete block into Portainer editor or download from the table. For sync use the corresponding complete file; do not manually combine two Compose files.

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

  web:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_WEB_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    depends_on:
      api: { condition: service_healthy }
    networks:
      appnet: {}
      ingress:
        aliases:
          - ${XTRAPEC_WEB_ALIAS:?Set unique web alias}

networks:
  appnet:
  ingress:
    external: true
    name: ${XTRAPEC_PROXY_NETWORK:?Set existing dedicated proxy network}
volumes:
  backup_data:
  postgres_data:
  mail_data:
```

## Operational references

[Deployment selection and first installation](deployment-path.md) · [Network, firewall and HTTPS exposure](network-production.md) · [Production acceptance and checks](production-checklist.md)

## Portainer: checks before Deploy

In Stacks ensure the chosen name is unused. For external networks select the correct Docker endpoint and inspect exact name, subnet, membership and conflicts in Networks. Use the preflight YAML. In Environment variables choose the matching integrated/external variant, replace placeholders locally without sharing screenshots of values; encryption key must be unique and stored independently. For preloaded images verify digest/ID on target node and keep Re-pull disabled. A file on the computer accessing Portainer does not automatically exist on the Docker host: bind mount sources must exist on the endpoint host.

After Deploy open Containers, filter stack and inspect health/status and migrate logs; for an exited container inspect ExitCode. Check network, web alias and response from NPM before creating Proxy Host. If web is unreachable, check alias/internal port and membership; do not publish DB/API ports to bypass the issue. After HTTPS access and initial acceptance update the same stack using sync-phase file, preserving env, volumes and network. Review YAML diff: it should add the intended worker without replacing DB. On STOP retain previous Compose and exact project name; avoid destructive stack/volume removal.

## Version and revision verification

Check API and web image IDs matching REV2 in Portainer, not just the 0.8.2 tag. App version is 0.8.2 and schema 036. Do not change stack name or volumes during upgrade; these templates are for new installations, not replacements for an existing encrypted archive Compose. See [upgrades](upgrade.md).

For the new packaging use HTTP `8080` on the Web alias; do not change other NPM hosts. Templates and images must belong to the same candidate.

## Remote reverse proxy — 1.1.0 candidate (not yet released)

Use the remote preflight/sync variants from the **qualified** 1.1.0 installation kit when the proxy is on a different Docker host. The kit generator `release/publisher/remote_portainer.py` takes the candidate directory containing all four matching local Portainer templates; run it before creating the ZIP and its checksum inventory. It retains the local templates and generates remote alternatives for both integrated and external databases. It does not publish or deploy anything.

Set `APP_HTTP_BIND` to an explicit private address assigned to the Docker host and `APP_HTTP_PORT` to a free port (default 8088). Never bind to a wildcard. Restrict Docker forwarded traffic to the trusted reverse proxy at the host/network firewall before deployment; ordinary host input rules alone may not filter published Docker ports. The proxy uses HTTP to that private endpoint and terminates HTTPS with a valid certificate; keep secure cookies and the public HTTPS origin. Only the Web service is published, never API or PostgreSQL. Verify the reachable and denied paths in isolated QA, then move from preflight to sync on the same stack without changing its name or volumes.

For an existing 1.0.0 deployment, keep the original images/volumes and back up the running configuration. A reviewed local Compose change can replace the web-only external proxy network attachment with an explicit private host-IP/port binding to container port 8080, leaving the app network attached. Do not edit the historical published kit. This workaround requires the same firewall and TLS checks and a planned rollback to the original configuration.
