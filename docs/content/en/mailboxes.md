# Configure a PEC mailbox

## Configure and verify a PEC mailbox

From PEC Mailboxes, choose Add mailbox. Prepare address, display name, hosts, ports and credentials supplied by your provider. Do not infer host/TLS mode from the domain; consult the provider documentation. Typical ports are IMAPS 993, SMTPS 465 or STARTTLS submission 587, only when supported. Remote archives may use distinct credentials.

| Field | Guidance |
|---|---|
| IMAP host/port/TLS | Read-only provider connection; verify certificate |
| SMTP host/port/TLS | Authenticated sending, separate configuration |
| Username/password | Provider identity, encrypted secret |
| Access | Full or controlled in Business mode |
| Initial sync | All managed, up to date, none managed |

Test both connections before saving. IMAP success does not establish SMTP delivery; SMTP success does not establish certified delivery. Configure folders/archive after identifying actual remote folders. Verify mailbox and grants before enabling the worker. Monitor snapshot, counters, errors and disk space; never reset UIDs or remove volumes to fix an error.

## Disable and re-enable

An administrator can disable new synchronization and access while retaining history. Confirm the action, check queues and in-flight operations, retain data and configuration. Re-enable after checking credentials and connectivity. Disabling does not delete provider content. Do not assume permanent deletion is supported merely because it was a project requirement; use version-supported actions with backups and verified consequences.

See [IMAP folders](imap.md), [permissions](identity.md) and [troubleshooting](troubleshooting.md).


## Form fields (backend validation)

| Field | Default / range |
|---|---|
| Name | 1–120 characters |
| Description | optional, max 2000 |
| Address | valid email, verify actual PEC |
| Mode | `shared` / `controlled`, default shared |
| IMAP/SMTP host | 3–253 characters, provider hostname |
| Ports | 1–65535, default 993 and 465 |
| Security | `ssl` / `starttls`, default ssl for both |
| Primary IMAP folder | `INBOX` |
| Same SMTP credentials | `smtp_same_credentials`; otherwise SMTP username/password required |
| Poll interval | 120 s, 60–86400 s |
| Active | true; suspend until ready |
| Initial sync | required `all`, `until_date`, `none`; date only for until_date |
| Additional folders | max 200, no primary duplicates |

Initial sync date uses provider IMAP INTERNALDATE in Europe/Rome. Choice fixed at mailbox creation. Avoid very short intervals for dozens of mailboxes; measure worker latency and provider limits.

## Parameters — MailboxIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `description` | `str` | `''` | `max_length=2000` | Mailbox description, not credentials. |
| `email_address` | `EmailStr` | `Required` | — | Mailbox PEC address, not operator username. |
| `mode` | `Literal['shared', 'controlled']` | `'shared'` | — | shared = full authorized access; controlled = assignment-based ACL. |
| `imap_host` | `str` | `Required` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str` | `Required` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_password` | `str` | `Required` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |
| `imap_folder` | `str` | `'INBOX'` | `min_length=1, max_length=250` | Exact primary folder, typically INBOX; do not duplicate mapping. |
| `smtp_host` | `str` | `Required` | `min_length=3, max_length=253` | PEC SMTP hostname; distinct from notification SMTP. |
| `smtp_port` | `int` | `465` | `ge=1, le=65535` | Provider SMTP port, typically 465/587 depending on TLS. |
| `smtp_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | Implicit ssl TLS or verified STARTTLS. |
| `smtp_username` | `str` | `''` | `max_length=254` | Provider SMTP identity, required for separate credentials. |
| `smtp_password` | `str` | `''` | `max_length=500` | Provider SMTP secret, required for separate credentials. |
| `smtp_same_credentials` | `bool` | `False` | — | Reuse IMAP username/password for SMTP only if provider supports it. |
| `poll_seconds` | `int` | `120` | `ge=60, le=86400` | Mailbox sync interval in seconds; shorter intervals increase load. |
| `active` | `bool` | `True` | — | Active record state; deactivation is not deletion. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `Required` | — | Initial historical state: all = handled, until_date = handled through date, none = not premarked. Does not delete mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Inclusive cutoff required only for until_date, evaluated against INTERNALDATE. |
| `folder_mappings` | `list['FolderMappingIn']` | `factory: list` | `max_length=200` | Unique additional folders with type and mapping. |

## Parameters — MailboxUpdate

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `smtp_same_credentials` | `bool \| None` | `None` | — | Reuse IMAP username/password for SMTP only if provider supports it. |
| `name` | `str \| None` | `None` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `description` | `str \| None` | `None` | `max_length=2000` | Mailbox description, not credentials. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Provider IMAP hostname, not URL; verify certificate. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | IMAP port; 993 typical implicit TLS, 143 typical STARTTLS. Check provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = implicit TLS; starttls = mandatory TLS upgrade. Never plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider IMAP identity, often full PEC address. |
| `imap_folder` | `str \| None` | `None` | `min_length=1, max_length=250` | Exact primary folder, typically INBOX; do not duplicate mapping. |
| `smtp_host` | `str \| None` | `None` | `min_length=3, max_length=253` | PEC SMTP hostname; distinct from notification SMTP. |
| `smtp_port` | `int \| None` | `None` | `ge=1, le=65535` | Provider SMTP port, typically 465/587 depending on TLS. |
| `smtp_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | Implicit ssl TLS or verified STARTTLS. |
| `smtp_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Provider SMTP identity, required for separate credentials. |
| `mode` | `Literal['shared', 'controlled'] \| None` | `None` | — | shared = full authorized access; controlled = assignment-based ACL. |
| `active` | `bool \| None` | `None` | — | Active record state; deactivation is not deletion. |
| `poll_seconds` | `int \| None` | `None` | `ge=60, le=86400` | Mailbox sync interval in seconds; shorter intervals increase load. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | IMAP password/app password; test rotation. |
| `smtp_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Provider SMTP secret, required for separate credentials. |

## Accept a new mailbox with a real provider

Prepare an authorized test mailbox. Record address, IMAP/SMTP hostnames, ports and provider-specific TLS mode; check app passwords if needed. Do not reuse XtraPEC account password. Create mailbox and keep worker stopped until mode, grants and history import are chosen. Connection test may use saved or form values depending on function: read back effective values and results separately. IMAP bind success does not prove SMTP. Discover provider primary/Sent folders, verify additional folders, then start sync. Check initial acquisition, no duplicates on second cycle, counters and authorized test PEC; send one controlled reply/PEC only after rights review. Verify original receipt and receipts, not SMTP status alone.

## Lifecycle: choose the right action

Rename retains ID/history. Pausing sync prevents new acquisitions but is not deletion and does not replace access revocation. Hiding from Overview is personal administrative preference. Disabling mailbox stops use while retaining data according to workflow. Permanent deletion requires review of obligations, backup, campaigns, assignments and originals; identify exact mailbox and recoverable copy first. Do not delete for full quota, expired credentials or incorrect folder; fix cause. After reactivation check sync continues from its state without duplicating history.

## IMAP retention and restore (private 0.8.3 candidate)

Admin only: PEC retention on the provider in mailbox settings and individual PEC details. Initial sync must complete; policy defaults off. Configure days, review preview, confirm with TOTP/passkey; 0 covers all previously synchronized PECs. Journal shows status and quota-checked restore. Do not enable without the [IMAP retention prerequisites](imap.md); disabling does not restore already deleted messages.
