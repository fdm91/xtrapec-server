# XtraPEC beta.8 — upgrade safety

Development preview only. Use the existing `xtrapec` Portainer stack; do not create a second stack, rotate Fernet, change physical DB/EML volume names, run `down -v` or scale the worker.

1. Generate and commit `frontend/package-lock.json` using an approved npm registry; run `npm ci` and `npm run build`.
2. Build local images from `/opt/xtrapec/XtraPEC_v0.3.0-beta.8` with `bash scripts/build_local_0.3.0-beta.8.sh`.
3. Stop only XtraPEC worker and pause sending; verify real mounts; run `bash scripts/preupgrade_backup_0.3.0-beta.8.sh /opt/xtrapec-backups/pre-0.3.0-beta.8` and test PostgreSQL+EML restore in isolation.
4. Validate Alembic migration 008 on a PostgreSQL clone. Update existing Portainer stack using `config/compose.portainer-0.3.0-beta.8-preflight.yaml` without worker; check API, login, messages and schema 008.
5. Test LDAP manual and optional scheduled sync with a scoped directory, verify grants; test IMAP QUOTA on a provider supporting it and an unsupported provider.
6. Only after passing gates update same stack to `config/compose.portainer-0.3.0-beta.8-sync.yaml`, one worker.

Rollback: restore coherent DB+EML snapshot and matching images with original Fernet key; no automatic schema downgrade.
