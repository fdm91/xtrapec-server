## Beta.25 extension

Durable audit delivery queue and bounded expiry with signed proofs; hold unsent and uncertain evidence, actual PG/collector tests pending. SQL notification paging and index. Integrated administrator backup is roadmap, not available yet.

> **0.3.0-beta.24 — Development preview.** Combined one-coordinator default; experimental coordinator/imap split with PostgreSQL and shared storage, all beta.24+. Pin mailbox session lock to ORM physical connection with reconnect forbidden. Single EML claim/CAS, no replay; latest authenticated checkpoint verified before succession (authenticated time, not mtime). External immutable retention required. PG fault/load/restore pending.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 one coordinator with optional PG IMAP concurrency 1–4; row-locked bulk claim and bounded reconciliation one recipient/60s, max 3 receipts, no replay. Opt-in exact audit JSONL checkpoint via `python -m app.services.audit_archive create /mount` and `verify /mount/file.jsonl`, HMAC, max 1M, independent WORM retention. Real PG stress/fault/restore pending.

---

# Reliability, performance and settings — 0.3.0-beta.20

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


Development source preview; production and public release gates remain open.

## Settings

Preferences and Administration use a single disclosure card: one summary title, directly embedded fields and actions, no repeated border, heading or padding. LDAP opens directly, without a Configure button; editing is blocked until settings load. Advanced mapping remains a genuine nested disclosure. Closing a section preserves form state. Authorization is unchanged.

## Search and pagination

Advanced filters offer the existing substring mode (default) and PostgreSQL word search, with AND terms and the `simple` dictionary, no stemming. GIN indexes up to 4096 subject characters, 1024 sender, 4096 serialized TO recipients and 32768 text body characters, not attachments or the complete EML. Use substring search outside these limits. Migration 018 adds B-tree/GIN indexes: measure locks, disk and time on a clone first. `GET /api/v1/messages` accepts `search_mode=contains|fulltext` and optional opaque `cursor` from `next_cursor`. Identical filters/limit and fresh permissions are required. Sort is descending date/ID. Exact authorized total remains; numbered UI pagination still uses offset. Cursor is not a database snapshot. SQLite word search returns 422. Exact counts may still be expensive.

## Operations and audit

Administration > Monitoring and integrity: manually refresh database/worker cycle, duration/errors, offline mailboxes and queue status counts. Admin-only endpoints `GET /api/v1/operations/health`, `GET /api/v1/operations/audit-integrity?limit=500&after=...`. New events carry HMAC SHA-256 with a domain-separated key derived from the existing Fernet key; historic events remain unsealed. Verification reports valid/mismatched/legacy/unavailable in batches. Not append-only: deleted events, cleared digests or changes by key holders cannot be detected; legitimate FK nulling may produce mismatches. Investigate, do not automatically reseal. External immutable anchoring remains pending. Preserve the key.

A dedicated PostgreSQL session advisory lock serializes overlapping worker cycles. Keep one replica; this is not horizontal processing, HA or SMTP exactly-once. SQLite has a process-local guard only. No automatic ambiguous-send retry.

## Advanced PEC

Nested RFC822 extraction uses original bytes (7bit/8bit/binary/base64/quoted-printable), with no reserialization fallback for unsupported or malformed originals. Forwarding optionally attaches the entire original EML as opaque bytes, including embedded attachments, after download ACL checks and within composer limits (5 files, 20 MB each, 100 MB total). Review sensitive recipients and content before forwarding. Archive remains unchanged.

CMS integrity and optional current-time PKIX+CRL chain checks are separate. Mount a verified CA/CRL PEM bundle read-only in the API container, e.g. `/etc/xtrapec/trust/pec.pem`, and set `PEC_TRUST_BUNDLE=/etc/xtrapec/trust/pec.pem` in its environment. Disabled by default; do not treat generic system CAs as the PEC provider trust list. No network CRL/OCSP fetching, provider identity validation, historical time/revocation checks, qualified timestamp or legal preservation guarantee. Real CA/CRL and provider tests still required.

On an isolated clone with worker stopped, run `python -m app.cli.reconcile_receipts --mailbox-id UUID --max-items 1000` in the API container. Dry run is default; only after reviewed candidates, backup and approval use `--apply` and optional `--after` with `resume_after`. Requires matching stored EML hash, metadata and unambiguous same-mailbox correlation. Does not import unindexed messages or resend. Message delivery is observational; individual campaign row state reconciliation remains pending. Sender/recipient domain rule conditions extend spam classification, not a reputation or content-learning engine.

## Backup and benchmark

Freeze all API writes and sends, stop only the worker, verify physical mounts and preserve Fernet. Use `XTRAPEC_CONFIRM_WRITES_FROZEN=yes bash scripts/preupgrade_backup_0.3.0-beta.20.sh /private/new-backup`. Local images `postgres:17-alpine` and `alpine:3.21` required. The flag is an operator acknowledgement, not an automatic freeze. `bash scripts/verify_restore_030b20.sh /private/new-backup` restores into a disposable offline PostgreSQL container, checks archive path inventory without extracting, verifies checksums; does not restore production. Also verify EML hashes, attachment contents, credentials, ACL and application boot on an isolated clone with worker disabled. Docker absent here; restore script syntax checked only.

`python scripts/benchmark_030b20.py` runs 500,000 synthetic messages and 15,000 synthetic users in a disposable SQLite DB, including four concurrent readers. See QA; no PostgreSQL/GIN/API load or concurrent-send validation implied. Before RC1: PostgreSQL EXPLAIN ANALYZE/scale and failure tests, provider E2E, backup restore, tracked npm lockfile/full build, security assessment and reviewed publication.
