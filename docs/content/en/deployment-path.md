# Deployment selection and first installation

Audience: system administrator authorized to create a new stack on the Docker Engine. Never apply fresh-install templates over an existing installation.

## Select infrastructure

Four paths cover three common setups: single Linux server with host proxy, Docker Standalone with Nginx Proxy Manager, or dedicated external PostgreSQL. The selector shows files and instructions for the current version only; it generates no secrets and changes no server.

[**A — CLI, integrated DB, host proxy**](installation.md) · [**B — Portainer/NPM, integrated DB**](portainer.md) · [**C — CLI, external DB**](external-db.md) · [**D — Portainer/NPM, external DB**](portainer.md)

## A. Single Linux host, Docker Compose and host Nginx

1. Check [requirements](requirements.md), Docker Compose v2, DNS, time and volume space. Reserve new directory and project. Prepare [compose.integrated.yaml](../downloads/compose.integrated.yaml) and [env.cli.integrated.txt](../downloads/env.cli.integrated.txt). Host port is limited to 127.0.0.1:8088.
2. Prepare exact images and secrets according to [configuration](configuration.md) and [tags](release-channels.md). Protect `.env` with mode 0600. Stop if an image is missing or does not match the manifest.
3. Follow the [CLI procedure](installation.md): validate, start DB/migrator/API/web without worker; host proxy to 127.0.0.1:8088. Configure HTTPS, MFA and first mailbox; enable worker after smoke tests. Do not use loopback from NPM in another container.

## B. Docker Standalone and Portainer with NPM

1. Verify Portainer manages Docker Standalone on the same Engine as NPM. Reserve dedicated web ingress bridge and unique alias; check collisions, membership and default route before attaching NPM. Never reuse DB/API networks.
2. Portainer → Stacks → Add stack, unique name; Web editor or Upload. Use [integrated preflight YAML](../downloads/portainer.integrated.preflight.yaml). Add env in Advanced mode, preserve volume mapping and stack name. Do not force image repull.
3. Check migrator exit 0, DB/API healthy and no worker; new NPM vhost to web alias:8080, TLS, private ACL. Complete wizard and configuration. Replace only with [integrated sync YAML](../downloads/portainer.integrated.sync.yaml) after diff review; preserve other settings. Follow [Portainer](portainer.md).

## C and D. DBA-managed external PostgreSQL

1. Prepare dedicated PostgreSQL 17, non-elevated schema owner, verify-full TLS and firewall allowlist. No shared database or read-only replica. Follow [external DB](external-db.md), create password and CA files on Docker host readable by runtime.
2. Fill `EXTERNAL_POSTGRES_*`, remove `POSTGRES_PASSWORD` from env to avoid confusion; no `DATABASE_URL`. External Compose contains no db service; EML and backup volumes remain local. CLI uses [compose.external.yaml](../downloads/compose.external.yaml) and host proxy; Portainer uses [preflight](../downloads/portainer.external.preflight.yaml) and [sync](../downloads/portainer.external.sync.yaml) with dedicated ingress. Never overlay the two topologies.
3. Check real network connection, role, schema, TLS, migration and health; coordinate PostgreSQL backup with EML. Verify access and permissions on a test mailbox before enabling worker.

## Application mode (independent of database)

Private: local owner, each user bound to one free mailbox, no enterprise directory/groups/campaigns. Enterprise: local/LDAP users, grants, groups, controlled access and workflow. Initial choice is permanent in the database. Stack name does not select mode: wizard does. Complete [first access](first-access.md), [admin sequence](admin-sequence.md) and [acceptance](production-checklist.md) before real traffic.

## Decide before creating the stack

- New single host, SSH and proxy on the host: choose integrated Compose. Keep web port on loopback; public proxy must not forward directly to PostgreSQL/API.
- Existing Docker Standalone managed by Portainer with NPM on same engine: choose Portainer YAML. Prepare dedicated ingress network and unique alias; attach only web and proxy to it. Verify proxy routes and existing upstreams before any recreation.
- DBA-managed PostgreSQL: choose external variant, define TLS hostname matching certificate, dedicated database and role, password/CA files readable by intended containers and network rules. Do not start integrated DB alongside it.

Record project, domain, file paths, volume names, approved images, key custody, DB mode and owner role. Templates are for a **new installation**, not upgrades. If a stack already exists compare its volumes/configuration with [upgrade](upgrade.md); do not import the template over it.
