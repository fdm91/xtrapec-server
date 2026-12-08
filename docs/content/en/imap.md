# IMAP folders and archive

## Initial import

Before enabling the worker, choose historical state: all managed, managed through an inclusive date, or none managed. This is not reapplied to new PEC. Initial sync uses provider UIDVALIDITY and UID boundary, not sender Date header. Restart resumes from the stored cursor. Managed state is internal, not IMAP Seen. See [mailbox setup](mailboxes.md).

## Folders and archive

Use LIST discovery, verify full names and mappings, then save. Test on a mailbox without sensitive data. External archive is a second connection; verify credentials, TLS and that it is not the same already imported source. Do not change indexed folder identities without a migration procedure. Verify UIDs, counts and a sample EML after the first cycle.

## Further reference


## Mailbox folder mapping
When creating a PEC mailbox, **Discover folders** performs an IMAP `LIST` on the configured account (without modifying provider mail). Classify each folder as *primary Inbox*, *Sent*, *incoming with an automatic label*, or *do not sync*. The optional label is based on the remote folder name. Extra folders use independent UIDVALIDITY and UID cursors. After the first import, changing the primary INBOX requires a controlled migration rather than a silent reset.

Provider Sent is always outgoing mail; it never has managed/unmanaged workflow status. Imported historical messages have **unknown operator attribution**. XtraPEC-authored sends retain the actual authenticated author (`created_by_id`). Never guess who sent a legacy message.

## Separate external archive
An external paid PEC archive is **not** an IMAP subfolder. Configure at most **one independent IMAP-only account** per primary PEC mailbox, with dedicated TLS host/port, username and encrypted password, and explicitly selected folders. No SMTP is configured or attempted for the archive. Archive folders use their own UID namespace and message-location table. Reconfiguration of a live account identity with historic UID cursors is blocked; recoveries require an assisted migration. Previous “archive” subfolders of the main account remain unchanged, treated as regular incoming subfolders; no historic EMLs are moved.

## Quota status
The app examines `GETQUOTAROOT` and the separate untagged `QUOTA` response, then probes `GETQUOTA` on returned quota roots as needed. If no valid figures are returned, the UI says *Quota unavailable via IMAP* and does not invent a percentage. On a particular provider, proprietary methods may still require a separate documented adapter. Real provider validation is pending.

## Rollout safety
Backup database and original EMLs together, verify isolated restore and PostgreSQL clone migration before preflight. Preserve Fernet key, existing stack/volume identities, and IMAP cursors. Imported Sent must not be assignable or marked managed. External historic archive mail must not produce new-mail notifications. Do not deploy as stable without browser/provider E2E.

## Parameters — FolderMappingIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `remote_name` | `str` | `Required` | `min_length=1, max_length=250` | Exact IMAP folder name, no extra whitespace/newline. |
| `kind` | `Literal['sent', 'inbound']` | `Required` | — | Folder/resource type allowed by model; choose for context. |
| `create_label` | `bool` | `True` | — | Create label for mapping. |

## Parameters — FolderIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `kind` | `Literal['sent', 'inbound', 'archive']` | `Required` | — | Folder/resource type allowed by model; choose for context. |
| `enabled` | `bool` | `True` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `'none'` | — | Initial historical state: all = handled, until_date = handled through date, none = not premarked. Does not delete mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Inclusive cutoff required only for until_date, evaluated against INTERNALDATE. |

## Parameters — FolderToggle

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |

## Parameters — ImapDiscoveryIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `imap_host` | `str` | `Required` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str` | `Required` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str` | `Required` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |

## Parameters — MailboxArchiveIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `folder_mappings` | `list[FolderMappingIn]` | `factory: list` | `max_length=200` | Unique additional folders with type and mapping. |

## Parameters — MailboxArchiveUpdate

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool \| None` | `None` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |

## Plan history and reconcile folders

Before enabling worker discover provider folders and choose primary, Sent and additional folders according to required data. Do not assume every provider calls Sent the same name. Avoid mapping a folder twice. Historical state choice affects work queue: to distinguish previously processed mail, choose historical criterion before first sync; align dates with INTERNALDATE and check boundary sample. Do not mass-mark the entire archive to fix wrong mapping. After adding a folder check acquisition count, sample EMLs, direction, duplicates and receipts. If provider changes UIDVALIDITY or folder do not delete cursors manually; gather evidence and follow reconciliation. Separate archive needs capacity planning and mount protection; do not delete provider originals to reduce quota without approved process.


### IMAP retention safety preparation (issue #7, inactive)

The private protocol core checks provider UIDVALIDITY, UID, INTERNALDATE, size and exact local EML bytes; it never uses global EXPUNGE or CLOSE. UIDPLUS or IMAP4rev2 and a mandatory durable attempt/recovery-copy callback are required before STORE/APPEND. Restoration of a deleted location verifies every reported quota root, applicable STORAGE/MESSAGE limits, conservative margin, absence of an exact-byte duplicate, APPENDUID and readback; no automatic retry after uncertain results. STORAGE is an estimate, not a reservation (RFC 9208); unsupported responses block the operation. Experimental `.xpr` capsules retain original EML and authenticated metadata under AES-256-GCM on a separate path beneath the backup root, exclusive creation, fsync and full readback, without automatic cleanup. Disjoint paths do not prove independent physical devices: the DR plan must protect capsules and the independent recovery key. No worker/API/UI call sites or new schema in this phase; these operations cannot be activated. Durable journal, isolation, backup/DR, migration, per-mailbox settings, authorization, reconciliation of attempts and restored UIDs, provider/PostgreSQL and visual QA, and a new candidate are required before activation. No runtime change. References: https://www.rfc-editor.org/rfc/rfc4315.html and https://www.rfc-editor.org/rfc/rfc9208.html.


### IMAP retention journal (issue #7, private candidate)

Additive migration `038_provider_retention` from `037_mobile_push`: absent/disabled policy for existing mailboxes, configuration generation, per-source journal with UID/UIDVALIDITY, EML proof, attempt state and restored UID. Proof and attempt are committed before IMAP writes; ambiguous outcomes are reconciled read-only. Logical backups include policy and journal in mailbox/message groups; prior archives remain readable according to the updated decoder, pending integrated regression. Restored clones disable policies, cancel unattempted work, retain attempted unresolved outcomes as uncertain and cannot reuse sessions. Protect the encrypted `.xpr` vault and recovery key separately on independent storage and backups; the logical archive alone does not include that vault. Roll back via coherent backup and remote-state reconciliation, not automatic downgrade. Orchestration verified with synthetic SQLite/IMAP; runtime, API, UI, PostgreSQL and provider QA still pending. No deletion can be activated.

**2026-12-08 — Restored ingestion protection (private, not yet qualified).** Read-only INBOX and additional-folder sync consults the journal before creating messages. A restored UID is recognized only with matching account identity, folder, UIDVALIDITY, size, hash, decrypted local EML and exact IMAP readback; no new message, rule or notification. After attempted/uncertain APPEND, the cursor stops before possible new UIDs until reconciliation; external archive accounts are excluded. Eleven isolated SQLite selector scenarios passed; integrated suite and PostgreSQL have not run. Worker mutation scheduling, API, UI and DR remain to integrate/qualify; destructive operations remain unavailable. New expected gate: 542 passes plus the five PostgreSQL-only skips recovered as before.
