# Upgrades and rollback

## Gate before upgrades

Do not promote without QA, image scans, release notes, IT/EN documentation verified for exact commit and corresponding online version. Docs do not constitute application approval. Read migrations, dependencies, compatibility and limitations. 0.8.2 expects schema `036_rule_run_reports`. Never swap images or use `latest` based on this page alone.

## Procedure

1. Inventory active version, API/web/DB image IDs/digests, Alembic schema, volumes, networks, variables and resources without printing secrets; keep project and topology unchanged.
2. Validate candidate images on separate host, with regression tests and upgrade on coherent PostgreSQL clone. Preserve DB+EML+key backup, test restore, arrange window.
3. Block new requests, finish/stop jobs and worker per procedure, take final backup. Ensure no remaining writer.
4. Apply only reviewed upgrade Compose and approved image references, no unexpected pulls. Run migrator, check exit 0/schema; never bypass migration. Start API/web without worker, verify login, ACLs, read, EML, settings and UI.
5. Enable worker only after authorization; check sync, queues, uncertain sends and external services. Record evidence and restore ordinary access.

## Rollback

Before migration, returning to previous references may suffice if state unchanged. After migration or new writes, tag rollback is not guaranteed. Restore coherent pre-cutover DB, EML and keys with compatible images; assess lost post-backup operations and reconcile sends. No improvised Alembic downgrade, `down -v` or re-encryption. See [recovery](recovery.md) and [acceptance](acceptance.md).


## Before upgrading
Identify actual version, mode, images/digests, Alembic schema, real project/volumes/mounts, resources, worker and queues. Read version notes, verify manifest/checksum and docs gate. Do not overwrite actual YAML with a new template. Preserve exact configuration and keys. Plan maintenance, suspend new sends, inspect leases/jobs/uncertain SMTP, take coherent frozen backup and rehearse restore on isolated clone. Rehearse migration on clone, compare counts, original bytes/hashes, audit and ACL; retain protected old volumes. Never use `down -v`, prune or automatic downgrade.

## Cutover
Only after PASS and authorization use exact approved images and same volume mapping. Start migrator and API/web without worker; check target schema, health, mode, UI and authorized PEC, MFA, rights and receipts. Re-enable one worker after smoke; observe synchronization and approved test send. Keep private logs; do not upload PEC data. Do not change keys/networks without approved reason.

## Rollback
On error stop new writes/sends, do not blindly retry SMTP. Image-only rollback only if documented compatible; after schema change restore coherent DB+EML and original keys to separate volumes with exact former images and offline checks. Reconcile sends/writes since backup before reopening traffic. Restoring data cannot undo already sent PEC. See [backup](backup.md).

## 0.8.2 REV2 migration and compatibility

| Source version | Path to verify on an isolated clone |
|---|---|
| 0.7.1 / `034_password_change_required` | 034 → 035 → 036; existing rules retain stop_processing false |
| 0.8.0 / `035_rule_runs` | 035 → `036_rule_run_reports`: four operational columns and `rule_run_results` table |
| 0.8.1 / `036_rule_run_reports` | Same schema; verify migrator and exact REV2 application |

Migrations are additive; no PEC/EML rewrite or new key. Do not manually downgrade. Finish or cancel historical jobs, reconcile uncertain SMTP outcomes, preserve actual volume mapping, key and configuration. Application backups exclude temporary jobs/reports; the decoder accepts schema 035 and compatible earlier schemas. Verify coherent backup and recovery rehearsal before freeze. Returning to 0.8.1 with schema 036 does not require a downgrade but requires checking writes and configuration compatibility; it is not a guarantee of safe rollback.

## Operational references

[Versions, tags and channels](release-channels.md) · [Production acceptance and checks](production-checklist.md)

## Cutover decisions

Record actual version, schema, mode, API/web/DB IDs/digests, current volumes/mappings. Read target notes/manual. Retain private YAML/env/keys and fresh coherent backup, test restore/migration on clone; compare EML bytes and prior data according to plan. Schedule window and stop new sends, campaigns, backups/jobs. Uncertain SMTP outcomes need reconciliation before change; never return them to pending. Stop only relevant writers after checks; retain originals. Update image references matching manifest/schema, no indiscriminate pull or volume change. Start DB/migrator/API/web without worker, verify exit0/schema/health, login, visibility, reading, signatures and changed features; then restore intended worker and run authorized cycle.

If migration fails retain logs and DB; no stamp or arbitrary downgrade. Once new schema is written old tag alone is insufficient rollback: restore coherent compatible DB/files/config/keys, assess writes/sends since cutover. If reconciliation without duplicates/loss is impossible, keep freeze and manage incident. No public promotion before approved documentation, security and backup gates.

## Candidate 0.8.2 packaging

The new API image uses Python 3.13 on Alpine and retains UID/GID `10001:10001`; runtime dependency versions are constrained to those observed in the AMD64 lab. Runtime images do not provide `pip` or `ensurepip`; the `qa` build target is for testing only, not installation. Web runs non-root Nginx on internal port `8080`; the host mapping remains `127.0.0.1:${APP_HTTP_PORT:-8088}`. A Docker/NPM proxy must reach the Web alias on `8080`, not `80`. Integrated PostgreSQL 17 starts directly as user `postgres`, without `gosu` or automatic root volume ownership repair. Do not replace images independently of their corresponding port mappings.

Before upgrading, inspect the new image's actual UID/GID in a lab and compare existing PGDATA and mount ownership/modes; Docker handles fresh named volumes, while operators must provision bind mounts. Never use `chmod -R 777` or indiscriminate chown: stop on a mismatch, validate an isolated clone with a coherent DB/EML/key backup and approve targeted remediation. Preserve project, volumes and encryption key. This candidate is not approved for deployment; exact CI, image/digest, QA, restore and HTTPS documentation gates are required before release.


## Android 0.8.3

Candidate 0.8.3 adds two transient tables in migration 037. The decoder reads schema-036 archives, but the 036→037 migration and real restore must be verified in the lab. Retain exact 0.8.2 digests, DB/storage/config backup and key; no automatic downgrade or published new digest. The 0.8.2 kit is not a 0.8.3 release kit. Do not upgrade production until all gates pass.

## Android passkeys

Native association is optional and empty by default. Before enabling or disabling, verify permitted alternative factors, actual APK signer and HTTPS DAL. Do not change RP ID, delete passkeys or disable TLS/MFA to resolve an error. See [Mobile](mobile.md) for settings, verification and rollback.


### IMAP retention journal (issue #7, private candidate)

Additive migration `038_provider_retention` from `037_mobile_push`: absent/disabled policy for existing mailboxes, configuration generation, per-source journal with UID/UIDVALIDITY, EML proof, attempt state and restored UID. Proof and attempt are committed before IMAP writes; ambiguous outcomes are reconciled read-only. Logical backups include policy and journal in mailbox/message groups; prior archives remain readable according to the updated decoder, pending integrated regression. Restored clones disable policies, cancel unattempted work, retain attempted unresolved outcomes as uncertain and cannot reuse sessions. Protect the encrypted `.xpr` vault and recovery key separately on independent storage and backups; the logical archive alone does not include that vault. Roll back via coherent backup and remote-state reconciliation, not automatic downgrade. Orchestration verified with synthetic SQLite/IMAP; runtime, API, UI, PostgreSQL and provider QA still pending. No deletion can be activated.

Official Server release assets and `upgrade-manifest.json` are distributed through [xtraPEC Server releases](https://github.com/fdm91/xtrapec-server/releases) after the release gates pass. Do not rely on redirects from historical private repositories. An unavailable or unverified manifest never authorizes an upgrade.

The first public release, Server 1.0.0, is intended for new installations. Later releases include the manifest only when an upgrade path has been verified.


Version 1.2.0 enables periodic release checks by default. Before applying a verified path, create a backup and test it in isolation. If the manifest is unavailable or differs from published digests, review the target release instructions.
