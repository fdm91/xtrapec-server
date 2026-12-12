# Architecture and data

## Data flow

Browser → HTTPS reverse proxy → frontend web → FastAPI → PostgreSQL. Worker accesses PostgreSQL, EML volume, IMAP/SMTP providers and configured notification channels. One-shot migrator precedes API/worker. DB/API internal; reverse proxy accesses web only. DB and EML must be consistent: separately timed backups may leave missing references. API enforces server-side ACLs; frontend is not a security boundary. Combined worker coordinates queues and sync; adding replicas does not imply distributed HA. See [installation](installation.md) and [recovery](recovery.md).


## Components
React/TypeScript frontend, FastAPI backend, PostgreSQL with Alembic migrations, Python IMAP/SMTP/job worker and Nginx web. API and worker share DB/archive; web proxies API, never connects directly to DB. Migrator is a separate job. One combined coordinator by default; split mode/concurrency only after acceptance. Separate encrypted EML storage; PostgreSQL stores data, indexes, audit and queues. No mandatory cloud service for basic operation.

## Data and scalability
Pagination, ACL before counts/results, indexes and blind search since 0.6.0. Exact word search is not FTS; substring bounded. Benchmark representative PostgreSQL workload, query plans and real traffic, review large EML RAM, WAL/backup disk and restore time. Sizing guidance is not an SLA. Do not claim HA, automatic multi-worker failover or 500,000 PEC performance without dedicated acceptance.

## Historical archives and PST
Optional CLI PST import, never automatic. Preserve original PST; parse with `readpst` offline without application secrets, immutable staging with manifest/hash, explicit folder/direction mapping, dry-run `python -m app.cli.import_pst --sha256 HASH --mailbox-id UUID --mapping /imports/pst/map.json`, apply only after backup and test on isolated PostgreSQL. Ledger reduces same archive/byte duplication, not semantic equivalence or later IMAP dedup. Reconstructed EML is not original certified evidence; preserve PST. Real providers/PST need separate acceptance.

## Flows and persistence boundaries

Browser reaches web via HTTPS/proxy; web routes app requests to API, which validates session, ACL and state before DB/files. Migrator applies schema before writers. Worker synchronizes IMAP, correlates receipts and handles jobs such as campaigns, alerts and backups according to configured mode. Single composer send follows API/SMTP with persisted attempt; distinct from bulk worker. PostgreSQL stores identities, config, metadata, operational data and file references; EML volume stores encrypted originals and other protected files. Backup spool and backup key differ from app key. Coherent recovery needs all relevant elements, not DB dump alone. Do not indiscriminately scale coordinators: locks, modes and limits are specific. Blind indexes and bounded encrypted-field search trade performance and information leakage; size against real workload. Synthetic tests do not automatically measure hundreds of thousands of PEC.

## Candidate 0.8.2 packaging

The new API image uses Python 3.13 on Alpine and retains UID/GID `10001:10001`; runtime dependency versions are constrained to those observed in the AMD64 lab. Runtime images do not provide `pip` or `ensurepip`; the `qa` build target is for testing only, not installation. Web runs non-root Nginx on internal port `8080`; the host mapping remains `127.0.0.1:${APP_HTTP_PORT:-8088}`. A Docker/NPM proxy must reach the Web alias on `8080`, not `80`. Integrated PostgreSQL 17 starts directly as user `postgres`, without `gosu` or automatic root volume ownership repair. Do not replace images independently of their corresponding port mappings.

Before upgrading, inspect the new image's actual UID/GID in a lab and compare existing PGDATA and mount ownership/modes; Docker handles fresh named volumes, while operators must provision bind mounts. Never use `chmod -R 777` or indiscriminate chown: stop on a mismatch, validate an isolated clone with a coherent DB/EML/key backup and approve targeted remediation. Preserve project, volumes and encryption key. This candidate is not approved for deployment; exact CI, image/digest, QA, restore and HTTPS documentation gates are required before release.


## Android 0.8.3

The additive 0.8.3 native push outbox (schema 037) runs on the coordinator/combined worker, independent of Web Push/email. HTTPS to fixed maintainer gateway; FCM credentials only in its trusted runtime. No extra container required in individual installations, no PEC content at gateway. Push outage does not block mail. Gateway/client implementation and QA still pending: [contract](release-notes.md).


## Push gateway 0.1.0

Central candidate service implemented separately from instances. Contract 2 uses one-time App Check, FCM challenge, scoped grants, rate limits and maintainer-only secrets. Not operational yet; see [Push gateway](push-gateway.md) for configuration, security and tests.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.
