# Disaster recovery and native backups

## Consistent native backup (integrated PostgreSQL)

Requires approved maintenance window: block new proxy requests, stop only target API/worker, leave DB running. Verify no active jobs or other writers. Never operate on unknown stack names, mounts or topology. For external DB coordinate snapshots/dumps with DBA.

Example from the real integrated installation directory; substitute actual project/file, never reuse a new-install template against production:

```bash
umask 077
mkdir -p /secure/backups/xtrapec-test
# Approved freeze after blocking ingress and reviewing jobs
docker compose -p xtrapec-new -f compose.integrated.yaml stop worker api web
docker compose -p xtrapec-new -f compose.integrated.yaml exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > /secure/backups/xtrapec-test/db.dump
```

Check exit code, `pg_restore --list` with compatible client and sizes; stop on error. Copy actual EML volume using consistent storage snapshot or approved temporary container with read-only volume, preserving permissions/metadata. Include protected Compose/env, key, secret files, external configuration, image/schema manifest; never upload cleartext to Drive. Hash, protect and transfer to independent destination. After verified backup restart original services in DB/API/web/worker order, check health/queues. Never regenerate key.

## Restore to isolated clone

1. Create new project, DB, network and volumes; no worker, real provider access or public DNS.
2. Use compatible image/schema, check hashes, key and permissions. Restore to empty DB and coherent EML clone storage. Never import into active DB.
3. Start API/web without worker; check schema, counts, decryption, login/MFA, sample EML hash, receipts, ACLs, audit and settings. Identify suspended/uncertain jobs without sending.
4. Record times, errors and findings. On failure retain original and backup, fix clone only.
5. Real cutover requires authorization, freeze, final backup, queue/data reconciliation and rollback plan. Original key must remain available; no automatic downgrade.

Measure RPO/RTO through actual restore. Selective application recovery requires dedicated configuration in [backup](backup.md).

## Parameters — RestoreIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `groups` | `list[str]` | `Required` | `min_length=1, max_length=len(GROUPS)` | Backup groups allowed by contract; select coherent dependencies. |
| `confirmation` | `str` | `Required` | — | Recovery confirmation string; do not blindly automate. |

## Recovery runbook on separate machine

Before rehearsal identify selected backup, version/schema, exact images, config, app/backup keys, EML inventory and last recoverable point. Prepare new isolated project, DB and volumes; block real SMTP/IMAP/LDAP and queues. Verify archive checksum and key availability without printing keys. Restore according to format: application backup and physical PostgreSQL copy are not interchangeable. Physical copy requires compatible PostgreSQL and clean shutdown at copy time; logical dump needs objects/owners restored according to plan. Compare schema and data; start without worker, verify login, originals, attachments, audit, ACL and sample receipts. Config-only backup cannot establish recovered archive.

Record time from recovery request to verified availability (RTO) and difference between last recovered data point and simulated incident (RPO). Before real cutover freeze writers, assess new messages and in-flight/uncertain sends, reconcile with provider; never start workers on duplicate copies. If check fails preserve clone/evidence and fix cause without touching originals. Successful restore does not authorize automatic return to production.

## Check jobs after recovery

With an application backup verify transient rule jobs and reports were not restored. A physical 036 clone can contain prior operational records: keep workers isolated, review state and ACL without restarting processing or sends. Validate the PEC archive and downloaded documents separately.
