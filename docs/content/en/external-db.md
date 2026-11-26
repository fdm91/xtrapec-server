# External PostgreSQL

## Prepare a dedicated database

Use PostgreSQL 17 with a hostname reachable from containers, matching certificate DNS and verified CA. Create a dedicated database and role owning its schema; never use a superuser or shared database. Restrict connectivity to the application network and review TLS, backups, space, connections and migrations with the DBA. For a new installation, from authorized administrative psql:

```sql
CREATE ROLE xtrapec LOGIN;
\password xtrapec
CREATE DATABASE xtrapec OWNER xtrapec;
```

`\password` is an interactive psql meta-command; do not put credentials in SQL or history. Never recreate an existing database, role or schema.

## Files and variables

Use [external Compose](../downloads/compose.external.yaml) or [Portainer](portainer.md) files. Prepare password and PEM CA in protected host files readable by the runtime UID, mounted read-only; keep contents out of Git/Drive. Set `EXTERNAL_POSTGRES_HOST`, `EXTERNAL_POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `EXTERNAL_POSTGRES_PASSWORD_FILE`, `EXTERNAL_POSTGRES_CA_FILE`. Compose configures `DATABASE_MODE=external`, `POSTGRES_PASSWORD_FILE`, `POSTGRES_SSLROOTCERT` and mounts files into migrate, API and worker. Do not overlay integrated and external YAML. Verify `sslmode=verify-full` through the actual network without exposing secrets. Migrator must succeed; never skip or initialize elsewhere after failure. EML and backup volumes remain local and must be backed up with the DB. HA/failover are DBA responsibilities and require separate acceptance.

## Acceptance with DBA before migrator

Agree on PostgreSQL 17, dedicated empty database, role owning required objects and no superuser privileges for XtraPEC. Migrator must create/update objects in the intended DB: read-only role is insufficient. Keep CA and password in separate protected files, not public YAML. Use a hostname resolving from container network and matching certificate, not an IP chosen to bypass TLS error.

Test `psql` from an authorized client in the same network zone, with `sslmode=verify-full` and configured CA; provide password through prompt or protected mechanism. `SELECT current_database(), current_user;` must identify the expected DB and role. Query `pg_stat_ssl` for your own PID to confirm TLS. Never disable verify-full for mismatch; fix DNS, CA or certificate. Do not print complete DSN. Confirm connection/pool limits with DBA, independent backups and coherent restore including EML volume. After migrate verify schema revision and integrity; do not permit public PostgreSQL access. External files mount password/CA: check paths on Docker host and container-user permissions without printing contents.
