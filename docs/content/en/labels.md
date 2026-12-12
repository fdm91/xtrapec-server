# Labels and filters

## Labels for departments and search

Manager/administrator configures labels for authorized mailboxes. Choose clear name, readable color and scope; save, then test applying to a PEC. Labels never grant access: grants and assignments remain the authorization boundary. Apply/remove labels on a single PEC or permitted bulk selection, reviewing selected scope. Filter by label and verify counts. For IMAP-derived labels use supported reconciliation; never rename remote folders or modify UIDs/EML.

## Further reference


**Automatic labels.** IMAP `INBOX.Contracts` creates the short label `Contracts`. New labels use random colors from a high-contrast palette distinct from the application's blue/cyan brand, avoiding repeat colors per mailbox while available. A manager may edit any managed label color in **Labels and rules → Save color**.

**Historical messages.** For a beta.13 auto-label saved with a full IMAP folder name, open **PEC mailboxes → Settings → IMAP folders and classification → Relink labels**. It safely renames clearly system-generated labels if no collision exists, and relinks up to 500 already indexed folder messages per operation. Repeat when needed; no UID cursor or EML changes. Messages that have not yet been imported still require an ordinary IMAP worker sync. A conflicting manual label is not overwritten.

**Mail filters.** Inbox and Sent now support labels, label presence/absence, sender, recipient, subject, dates, read and delivery/workflow status. Sent also supports filtering by origin (XtraPEC versus provider history). All queries run on the server before total counts and pagination, with the user's effective ACLs applied. Drafts gain search, mailbox and attachment filters. Campaigns gain search, mailbox and status filters. Existing audit, users and contacts filters remain available.

**Layout.** Folder mapping and independent PEC archive settings use the same canonical padded cards and controls. Folder discovery buttons explicitly distinguish the primary PEC connection from the external archive.

**Status:** development beta only; complete browser and real-provider integration tests have not yet been performed.

## Parameters — LabelIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_ids` | `list[str]` | `factory: list` | `max_length=25` | Authorized/associated mailbox list, verify scope. |
| `name` | `str` | `Required` | `min_length=1, max_length=80` | Display name in the relevant list. |
| `color` | `str \| None` | `None` | `pattern='^#[0-9A-Fa-f]{6}$'` | Label color in validated format; not a permission. |

## Parameters — LabelColorIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `color` | `str` | `Required` | `pattern='^#[0-9A-Fa-f]{6}$'` | Label color in validated format; not a permission. |

## Design useful classification

Choose consistent process labels (Contracts, Missing documents, Receipt check), not another label duplicating managed state. Define authorized mailboxes and readable color; color is not permission and same-named labels can have different identities. Create as authorized manager/admin, verify availability and apply to synthetic PEC. Test label and without-label filters, then multi-selection across two mailboxes: label must be available to entire selection. Before rename/delete check rule and process usage; do not delete messages to remove labels. Communicate changes and verify historical search. For automatic routing use [rules](workflow.md), do not treat label as assignment.
