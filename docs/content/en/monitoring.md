# Monitoring and service health

## Daily checks

Open Administration → Monitoring and integrity. Review service status and snapshot time, mailbox quotas, sync errors, queues and audit. Stale snapshots do not prove health. Offline mailbox KPI indicates consecutive primary IMAP failures, not SMTP state. Verify individual tests. Host storage collector is optional: do not mount Docker socket or the entire host filesystem for metrics. Use only the documented collector/snapshot for this version.

From Docker Standalone (replace project):

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new
docker stats --no-stream
free -h
df -h
```

Inspect worker, available memory/swap, EML, DB/WAL, backups, last sync age and queue. Diagnose before modifying resources. If storage is nearly full, pause new activity with controlled procedure, expand capacity or apply approved retention; never use generic `docker system prune` as remedy. See [troubleshooting](troubleshooting.md).

## Further reference


## Monitoring and integrity
Administration shows a persistent panel, fetching immediately and every 30 seconds while the tab is visible. Manual refresh reads the latest backend snapshots, not new PEC connections or sends. Panel update time and actual per-mailbox IMAP check time are distinct. Green = recent successful access; red = at least three consecutive access failures; warning = degraded/stale; grey = never checked or paused. Unknown is not online. Worker, queues, database and audit are separate. Audit automatically samples the latest 100 events; manual verification uses bounded batches of at most 500 events. A successful sample is not a complete historical audit.

## Operational references

[Log retention and syslog](logging-settings.md) · [Production acceptance and checks](production-checklist.md)

## Interpret snapshots and heartbeat

| Indicator | Meaning | Initial action |
|---|---|---|
| Online | Recent successful check | Inspect trend; not proof of future connections |
| Unknown | No verifiable check | Check worker/config, wait for first authorized cycle |
| Degraded | Failures or incomplete/running cycle | Inspect duration, errors and provider |
| Offline | At least three consecutive primary access failures | Check network/TLS/credentials without aggressive retry |
| Stale | Snapshot old relative to polling | Inspect worker, load and last completion |
| Paused | Mailbox inactive according to state | Confirm intended suspension |

Open admin monitoring, compare snapshot time, worker start/finish, duration and errors with expected interval. Queue counts aggregate states: an unknown row is not necessarily active job. For IMAP quotas request authorized check and read supported/unsupported/error, not host storage estimates. For host storage compare filesystem and collector snapshot; unavailable does not mean zero. For sampled audit integrity valid/mismatch/legacy_unsealed/unavailable differ: mismatch requires incident and evidence preservation, legacy is not a valid seal. Do not restart worker automatically on first stale snapshot: check in-flight sends/backups and memory first.
