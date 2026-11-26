# Upgrade XtraPEC 0.3.0-beta.25 — IT / EN

Development preview. Additive `022_log_policy` after `021_client_ip`, new policy/outbox/expiry tables and notification index. Preserve PostgreSQL/EML volumes, Fernet, ACL, UID and stack. No automatic deployment.

1. Verify SHA256, extract to `/opt/xtrapec/XtraPEC_v0.3.0-beta.25`; run `bash scripts/build_local_0.3.0-beta.25.sh` (build only). Reuse validated previous npm lock or resolve on build host, version real lockfile.
2. Freeze writes/sends in agreed window, stop worker, verify mounts and secrets. `XTRAPEC_CONFIRM_WRITES_FROZEN=yes bash scripts/preupgrade_backup_0.3.0-beta.25.sh /percorso/privato/backup-nuovo`; `bash scripts/verify_restore_030b25.sh /percorso/privato/backup-nuovo` in isolated environment. Full PG+EML restore/ACL/keys and clone migration 021→022 before any live upgrade. New index may require lock/disk space; measure on clone.
3. Test compiled SPA and notifications with roles, disabled card, footer, search, admin membership; log policy 0/disabled default, audit and rollback, collector TCP/TLS handshake and actual persisted unique IDs, collector outage/recovery, checkpoint expiry and uncertain-send evidence. Validate PG transaction locks and outbox concurrency; no real sends.
4. After successful gates and authorization, use existing stack `xtrapec` preflight without worker, then one `WORKER_MODE=combined`, `WORKER_IMAP_CONCURRENCY=1`. No down -v, prune, UID reset, key rotation or blind rollback/replay. New instance only `python3 scripts/setup_new_instance_030b25.py`.

## Log collector and retention

Default off and no deletion. Configure collector in Admin > Audit log and syslog; TLS certificate/hostname validation and CA file inside API/worker optional read-only mount; no TLS downgrade. TCP only protected networks; RFC5424 octet-counted frames. Test connection is not disk acknowledgement. Start collector, verify actual messages and retention/ACL before opting into expiry. Pending jobs prevent target change; no automatic export of history. For pre-enable logs, export/protect separately and plan compliant expiry. If legal hold, disable expiry. Previous archive/expiry verification requires same key. Monitor pending queue, disk capacity, delivery, immutable independent archive and restore. Integrated backup GUI is roadmap only; use existing verified pre-upgrade procedure.

**Gate RC1:** full build, PostgreSQL/restore/load/fault, compiled SPA, real providers and syslog, security review, backup feature and tested destinations, donation URL, publication/pilot. / Non promuovere RC1 finché i gate non sono superati.
