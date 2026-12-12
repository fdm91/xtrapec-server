# Troubleshooting

## Before changing anything

Isolate DNS/TLS, web, API, migrator, DB, worker, provider or permissions. Collect time/version/container IDs, HTTP code and scoped logs without secrets. Do not restart everything or NPM for one failure. On upgrades never change DB/key or repeat failed migrations blindly.

| Symptom | First check | Safe action |
|---|---|---|
| Proxy 502 | Alias, network, healthy web/API | Inspect upstream/logs; do not edit all vhosts |
| 401/403 | Account, MFA, role, mailbox, session | Verify policy/ACL, no bypass |
| 413/504 | EML size, timeout, space | Review scoped limits, not global |
| Migration fails | Migrator log, schema, DB TLS/space | Keep writers stopped; clone and approved rollback |
| Sync stopped | Worker, IMAP, UIDVALIDITY, credentials | Fix provider/resources; no UID reset |
| Uncertain PEC | SMTP log, receipts/reconciliation | No resend without verified outcome |
| Passkey missing | HTTPS origin, RP ID, browser/time | Supported recovery, no MFA weakening |
| Disk full | EML/DB/WAL/backup filesystem | Pause and expand capacity; no prune |

For CLI use `docker compose ... ps -a` and `logs --tail 100 SERVICE` with actual project. In Portainer open affected container Logs; do not export full Inspect containing secrets. After correction verify affected service then user task, record result.


| Symptom | Non-destructive check | Action |
|---|---|---|
| API unhealthy / migration failure | `docker compose ps -a`, migrator/API logs, schema, DB reachability | Keep worker off, do not delete volumes; fix cause and verify clone |
| DB password mismatch | Compare configuration presence without values, authenticated TCP test | Initialized volume retains former password; reconcile role with DBA, never reinitialize |
| IMAP stalled | Mailbox state, TLS, quota, UIDVALIDITY, error and PEC size | Check provider, do not skip UID or oversize message; review RAM |
| SMTP uncertain / missing receipt | Queue, original receipts, logs and recipient | Reconcile with provider; no automatic retry |
| Passkey failure | HTTPS origin/RP ID, certificate, clock and browser | Use alternative enrolled strong factor, never bypass MFA |
| LDAP failure | DNS/TCP/TLS/bind, BaseDN, filters and mapping | Test account, never disable certificate validation |
| Missing message | Mode, effective rights, assignment, preferences and filters | Correct authorized settings, no blanket escalation |
| Backup failure | Space, NAS marker, keys, worker, checksum and state | Fix destination and isolated restore drill |
| Encryption/EML error | Original key, schema, readiness, volume integrity | Stop operations, clone and verify; no blind re-encryption |
| Missing notification | Global/child preferences, session, browser, mail provider and worker | Test channel, never expose PEC content |

Collect version, schema, health, timestamps and minimized logs without passwords, tokens, OTP, EML, personal data or keys. Report bugs using synthetic reproduction; distinguish production, lab and demo.

## Administrator triage: evidence before attempts

With Compose use real project name, `docker compose ps -a` and bounded relevant service logs; in Portainer filter stack and check health/ExitCode. Avoid full `docker inspect` if it may expose secrets. Compare local web/HTTPS endpoint, DB schema, heartbeat, queues and space. Diagnose by layer: browser, proxy, web/API, DB, worker, provider. Do not restart all containers for login error or unresolved upstream.

| Evidence | Next check |
|---|---|
| Proxy 502, web healthy | Alias/port/network from proxy, DNS, vhost log |
| API unhealthy / migrate exit != 0 | Migration log, DB target, local credential/CA, schema and volume mapping |
| Sync offline | Last check, consecutive failures, DNS/TLS/IMAP and provider account |
| Worker stale and pending queue | Heartbeat, job states, load/RAM/space, intended coordinator |
| PEC readable but download fails | Download ACL, EML file, hash/key/volume, request limit |
| SMTP unknown | Freeze new attempt, EML/receipt/provider search; never return to pending |
| Ready backup cannot restore | Key, format, hash, schema and isolated target; do not delete copy |

Correct narrowest cause and verify on test case. For data/send outcomes prioritize preservation and reconciliation. Record version, time, error, command and result without sensitive values. For user problems use [support](operator-support.md).

## Historical rules and rejections

| Symptom | Check |
|---|---|
| Preview has zero results | Should complete without confirmation; check worker health if still running. |
| Report missing | Unconfirmed, nonterminal, legacy without outcomes, expired or unauthorized job. |
| Reject action unavailable | Check sole assignment, read rights, mode, Unhandled state and lease; a completed reply alone does not block it. |
| Badge missing after rejection | Check manage grant, reassignment, operational state, retention and resolvable history. |

Do not directly edit assignments, jobs or audit in PostgreSQL; use authorized actions and see [reports](rule-executions.md) and [rejection](assignment-rejection.md).

With the new Web check alias/internal port 8080 and file modes; a 502 does not justify root startup. If PGDATA is inaccessible, stop the plan and verify UID/GID on a clone, never live chown.

## Android passkeys

Native association is optional and empty by default. Before enabling or disabling, verify permitted alternative factors, actual APK signer and HTTPS DAL. Do not change RP ID, delete passkeys or disable TLS/MFA to resolve an error. See [Mobile](mobile.md) for settings, verification and rollback.

### Startup and PEC archive encryption — schema 037

Version 0.8.3 requires PostgreSQL schema `037_mobile_push` at startup. The archive guard recognises this revision while retaining authenticated marker validation and refusal of unverified archives, obsolete or unknown runtime schemas. The offline `python -m app.cli.encrypt_pec_archive` converter also recognises revision 037 alongside the explicitly supported earlier encrypted schemas. Never edit `alembic_version` manually, create or remove the marker, or bypass these checks. If conversion is required, verify a coherent backup, stop all writers, perform the dry run and only then follow the documented backup-confirmed procedure. Verify migration, startup, health, integrity and rollback on a clone before production.
