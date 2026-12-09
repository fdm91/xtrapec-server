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

### Provider PEC retention and restore (1.0.0, private candidate)

Additive migration `038_provider_retention` persists per-mailbox policy, generation and per-location journal with UID/UIDVALIDITY, EML proof, attempt state and restored UID. Policy defaults off. The worker holds the pinned mailbox session lock, reconciles unresolved attempts read-only before ingestion and processes at most one queued or automatic candidate after successful sync. Unresolved APPEND holds mailbox ingestion; restored UIDs require exact evidence and never generate a new message, notification or rule. Independent external archives are excluded.

**Prerequisites and activation:** keep `PROVIDER_RETENTION_ENABLED=false` until the candidate passes all QA gates. IMAP mutations require PostgreSQL. Provision an independent backup key and `BACKUP_ENABLED=true`. Mount independent storage on API and worker (e.g. `/recovery/provider-vault`), set `PROVIDER_RECOVERY_ROOT` to that path; the mount must use a different device from EML storage, owned by the application UID, directory mode 0700 and a 0600 `.xtrapec-provider-vault` marker containing `XTRAPEC-PROVIDER-VAULT-1` plus newline. Separate mounts alone do not prove physical independence: protect both key and vault independently. Deletion also requires `BACKUP_RESTORE_ENABLED=true` and a verified full schema-038 isolated restore from a recent authenticated archive within the preceding 24 hours. An existing disposable lab may be rebuilt without preserving its old state, but remote deletion still requires these safeguards. Do not remove backup or vault access while unresolved operations or PECs to restore exist.

Under PEC Mailboxes → Settings → PEC retention on the provider, an administrator can enable **Delete PEC from server**, enter an integer 0–36500 (0: all previously synchronized messages; N: older than N days), inspect the first 25 potential locations and confirm using a fresh TOTP/passkey. The policy also applies to future eligible messages. The panel and individual message details allow manual deletion requests (enabled policy) and restore requests for deleted locations with preview and one-use strong proof. Previews expire after five minutes, MFA proof within 90 seconds; queued requests are not completed operations. The journal shows actual states, unresolved outcomes and errors. Disabling cancels only unattempted deletion. Never retry an ambiguous operation or edit cursors or journal manually.

Before STORE/UID EXPUNGE, the worker verifies UIDPLUS/IMAP4rev2, account identity, UID/UIDVALIDITY, INTERNALDATE, exact BODY.PEEK bytes and authenticated local EML, saves and reads back an AES-256-GCM .xpr capsule, commits intent before I/O, then rechecks permissions/configuration. No global EXPUNGE/CLOSE or local deletion. Restore uses APPEND (not SMTP), fresh quota across all applicable STORAGE/MESSAGE roots, conservative margin, no exact duplicate, APPENDUID and readback. Quota is an estimate, not a reservation; unsupported, ambiguous or insufficient results block work. Restored positions are excluded from automatic deletion.

Logical backup includes policy and journal in mailbox/message groups; prior backup schemas use the compatibility decoder. .xpr capsules are not part of logical backups. Restored clones disable policies and mailboxes, cancel unattempted work, retain attempted unresolved states as uncertain and invalidate sessions. Roll back via coherent backup and remote-state reconciliation, never automatic downgrade.

**Private qualification 1.0.0:** IMAP interoperability fix: after login accept at most eight complete CAPABILITY replies only when byte-for-byte identical; conflicting or malformed replies block the operation. Only the server-owned transient `\Recent` flag is excluded from proof comparison. UID, UIDVALIDITY, date, size, EML bytes, persistent flags, quota, vault and recent complete restore remain mandatory. Diagnostic Aruba and PosteCert tests deleted and restored only one synthetic EML in newly created folders; this is not worker or modified-candidate acceptance. Two new regressions raise the expected backend gate to 582 passes and six PostgreSQL-only skips recovered in the TLS lab. The offline verifier also accepts pytest's hours:minutes:seconds elapsed suffix without changing counts or requirements. No schema, dependency, API or UI change; retention remains disabled by default and publication blocked.

References: https://www.rfc-editor.org/rfc/rfc4315.html, https://www.rfc-editor.org/rfc/rfc9208.html, https://www.rfc-editor.org/rfc/rfc3501.html.
