> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

# Updates and compatibility — 0.3.0-rc.2

**Status: release candidate, not stable.** The agreed beta.30 checklist passed 11/11, with 267 backend tests; the RC2 requires fresh evidence and approval. Do not use public image tags before they exist.

## Automatic discovery

When `UPDATE_IMAGE_NAMESPACE` is configured and `UPDATE_AUTO_CHECK=true`, the API checks in the background without requiring login. Normal checks occur every six hours, with approximately 15-minute retry after errors. Manual checks retain a 15-minute cache (two minutes on errors). Results are held in API process memory and refreshed after restart. Missing, stale or failed checks never imply that the installation is up to date. `UPDATE_CHANNEL=latest` includes approved public RCs; `stable` considers final releases only. Public Compose defaults the namespace to `XTRAPEC_IMAGE_NAMESPACE`; local builds may leave it empty.

The version dialog requires completed authentication and shows status, version, platform, time, local bilingual notes, GitHub/Docker Hub links and the declared upgrade path. Administrators see a passive footer update notice, not a persistent in-app/email notification. No container auto-upgrade, Docker socket, image download or PEC data access. GET `/api/v1/release` reads the cache, POST `/api/v1/release/check` requires a session and CSRF. HTTPS requests go to Docker Hub and the official GitHub `upgrade-manifest.json` asset; links derive from validated version strings.

## Compatibility manifest

Release asset format 1 contains namespace, target, release schema, PostgreSQL major, API/web/PostgreSQL digest per platform and explicit `tested_edges` (source version, destination, source schema, source PostgreSQL major and tested architectures). The platform-specific target API/web digests must match the channel. The planner follows only explicit increasing-version edges; it never assumes version-range compatibility. Missing/invalid manifests, untested sources and unsupported paths yield no executable recommendation. Metadata is retrieved via TLS from the official repository; independent manifest signing is not yet implemented. Verify every step's digest and availability before maintenance.

Future examples only: 0.3.0-rc.2 → 0.4.7 or 0.4.4 → 0.4.7 if explicitly tested; 0.3.0-rc.2 → 0.8.3 → 1.0.0 if intermediate steps are mandatory. These future releases have not been tested. The first RC is planned for Linux amd64 only, with an actual local beta.30 → RC2 acceptance test still required.

## New installation (only after the official release)

On a new dedicated host/project, obtain the exact release source/Compose and verify its checksums. Create a private `.env` from `.env.example` only if it does not already exist; set mode 0600, strong unique database/admin credentials and a newly generated Fernet key. Set the three immutable image references and namespace from the release manifest, use HTTPS and the loopback web port via a trusted reverse proxy. Keep backup/restore and optional external mounts disabled until separately configured. Validate `docker compose --env-file .env -f compose.prod.yaml config --quiet`, then `docker compose --env-file .env -f compose.prod.yaml pull` and `docker compose --env-file .env -f compose.prod.yaml up -d` only for that new installation. Check migrate exit 0, API health, initial login and required strong factor. In Portainer create a new stack only for a new installation, paste the official production Compose and supply the same private environment values; do not expose PostgreSQL or API ports. Use `compose.external.prod.yaml` only with a separately provisioned PostgreSQL 17 database, restricted role and verified TLS CA/secret mounts. Never run the fresh-install sequence over an existing stack without the upgrade preflight.

## Safe upgrades

1. Obtain the official GitHub release and compatibility asset. Identify current version, `SELECT version_num FROM alembic_version`, architecture and PostgreSQL major. Do not change databases, volume names or encryption keys in an application upgrade.
2. Read each step's notes and guide. Check image digests, disk space, mounts, TLS and environment changes. Public Compose requires `XTRAPEC_API_IMAGE=<namespace>/xtrapec-api@sha256:...`, `XTRAPEC_WEB_IMAGE=<namespace>/xtrapec-web@sha256:...`, `XTRAPEC_POSTGRES_IMAGE=<namespace>/xtrapec-postgres@sha256:...` (integrated only), `XTRAPEC_IMAGE_NAMESPACE` as the official namespace. Historical `XTRAPEC_TAG` examples are insufficient. Keep the external DB when using external mode; this is not a DB server migration.
3. Freeze writes/sends/sync and backup jobs in an approved window, stop worker and prevent API mutations. Securely preserve YAML/env, APP_ENCRYPTION_KEY, recovery key, external mounts, consistent PostgreSQL dump and EML archive. Restore on an isolated clone without egress or mail replay. Stop if recovery is not verified.
4. Use the exact step's Compose and isolated volumes on the clone. Validate Compose, pull declared immutable digests, verify them, run migrate, inspect exit code, Alembic head and API/web health. Validate ACLs, credentials, EML, cursors, MFA, queues and uncertain sends. Repeat all required checkpoints on the clone.
5. Only after approval, apply the same tested path to the existing stack and volumes. Verify migration and health, login, permissions, mail and monitoring at each step. Restart one worker only after acceptance. Never upgrade by blindly pulling `latest`, run `down -v`, prune, downgrade Alembic automatically or reset IMAP UIDs.
6. On failure, keep writes frozen, collect logs and inspect DB/schema/EML state. Do not automatically downgrade. Restore a coherent snapshot and previous images if necessary; reconcile sends after the snapshot before reopening service. Recovery time depends on the actual installation and its backups.

`scripts/plan_upgrade.py --help` exposes an offline read-only planner. It requires verified expected source schema/version and target digests; it never pulls or applies updates. Historical beta instructions are not public installation templates.

### RC2: database image and security

Integrated deployments use the XtraPEC PostgreSQL 17 derivative with supported Alpine updates, identified in the manifest. RC2 is not published; beta.30 → RC2 still requires actual clone testing. Original scans remain intact and each exception requires demonstrated non-applicability and explicit review.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.
