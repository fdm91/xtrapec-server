# Production acceptance and checks

## Entry criteria

Approved stable release, actual digest manifest, matching HTTPS documentation, installation/migration QA, security and restore. A candidate in selector is not production authorization. Define service owner, window, RPO/RTO and incident plan; store config and keys off-server in secret manager. No floating latest.

## New installation runbook

| Order | Action | Required evidence | STOP if |
|---|---|---|---|
| 1 | Host/project/network/volume/DNS/storage inventory | No collision, supported version, digests | Insufficient resources, missing tag |
| 2 | Prepare files/secrets | Valid YAML, protected env, CA/key | Placeholder or shared DB |
| 3 | Start DB/migrator/API/web, no worker | Migrator exit 0, expected schema, health | Migration/health/ID mismatch |
| 4 | TLS proxy, private access list | Verified HTTPS, no DB/API port | Wrong certificate or route |
| 5 | Owner/MFA, permanent mode, policy | Separate login, unauthorized access denied | Lockout/wrong mode |
| 6 | Test mailbox, grant and config | Authorized IMAP/SMTP tests, no excess access | ACL/connectivity failure |
| 7 | Backup and recovery rehearsal | Independent copy, hash, readable clone | Unverified restore |
| 8 | Enable worker, controlled sync and send | One coordinator, reception and receipts | Unknown, duplicates, growing queue |
| 9 | Open to authorized users and observe | Internal SLA and monitoring baseline | New errors or critical resources |

## Host checks

Example project `xtrapec-new`; replace with actual name. Never print env or configs containing secrets. In Portainer inspect container status and migrate exit code; with CLI use same `-f`, `-p` and `--env-file` as deployment.

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new --format 'table {{.Names}}	{{.Image}}	{{.Status}}'
docker stats --no-stream
free -h
df -h
```

Read schema from running API only:

```bash
docker exec API_NAME alembic current
```

Replace `API_NAME` after inventory. Verify UID/mount and storage marker, image via `docker inspect --format '{{.Image}}' API_NAME`, without reading env. Health service does not prove provider availability. Perform authorized end-to-end test including original EML, ACL, audit, receipts, notifications and restore.

## Acceptance and day 2

Record date, version, schema, digest, owner, results and limitations. Daily check errors, queues, quota, DB/EML space, backup and last sync; regularly test restore, TLS renewal, user revocation, privileges and vulnerability scans. On 5xx or migration error, do not cycle restarts or delete volumes: restrict access, stop affected worker, save protected evidence, follow [troubleshooting](troubleshooting.md) and [rollback](upgrade.md). Reconcile uncertain sends with provider before sending again. Never change only tags after migration.

## Acceptance matrix before enabling real users

| Test | Required outcome |
|---|---|
| Owner/operator login | Correct MFA, temporary password change and session; no PEC access before completion |
| ACL with two users | Authorized reader reads; outsider cannot see/download even knowing ID; reply/send/download separated |
| Test inbound PEC | One acquisition, intact EML, correct state/assignments, no duplicate |
| Authorized single send | One attempt, original and ID, per-recipient receipts; no timeout replay |
| Campaign if enabled | Two test recipients, two EMLs, report and pause/error handling |
| Notifications | Authorized recipients only, preferences and browser consent respected |
| Backup and restore | Coherent copy verified on clone with keys, schema, EML, ACL and audit; RPO/RTO recorded |
| Browser and proxy | Valid HTTPS, theme/language/mobile/download/upload, no public DB/API ports |

Tests must match exact candidate digests and test DB, not a prior execution with other artifacts. Record time, test identity and result; STOP if a mandatory check fails or is missing. Enable worker only after no-worker smoke and recovery rehearsal. In production check intended coordinator count, queues, quotas and storage. Approved documentation gate precedes release/production; existence of this guide is not approval.
