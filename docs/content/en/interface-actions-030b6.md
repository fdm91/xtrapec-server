# PEC message UI, actions and audit - beta.6

This is a **development beta pending live build and browser validation**. Preserve backups before any upgrade.

## Inbox, Sent and message details

Display-only formatting removes certified transport wrapper prefixes from senders and subjects; the underlying EML remains untouched. Applied labels use the user-selected fill color with automatically contrasted black/white text. Every message row has an **Actions** menu. Bulk actions become available with **one or more** selected messages and are restricted by mailbox permissions.

When a MIME HTML part is available, the message drawer uses a sanitized iframe sandbox with scripts, forms and remote resource requests blocked. A text-only option is always available. This improves fidelity compared with plain text but intentionally differs from Outlook when external resources or unsafe formatting are present. Original EML and attachments remain downloadable.

Marking a received message as Managed requires an explicit confirmation and nonempty operator note. A message can be restored to Unmanaged. Read-only operators cannot change labels, status, assignment or send rights; technical receipts do not participate in workflow status.

## Conversations and audit

**Find conversation** searches accessible received and sent messages by normalized subject. This is a convenience search, **not verified RFC Message-ID threading**. **History** displays actor, time, action and state transitions **From -> To**. A per-message audit CSV is available, and authorized administrators can filter export by a user or multiple mailbox IDs. The server applies the same authorization to list and export.

## Development contract

The mandatory internal `docs/UX_UI_DESIGN_SYSTEM.md` defines reusable CSS tokens, common buttons, form controls, layout spacing, label colors, accessible contrasts and UI testing. Changes must update both Italian and English and the relevant documentation before release.

## Not yet complete

IMAP Sent and multiple archives, administrative SMTP/alert/reset delivery, quota monitoring, CSV/XLSX personalized mass sending, Web Push/Graph/Exchange, complete custom RBAC/LDAP scheduling, cryptographic receipt verification and GitHub/Docker Hub stable publishing remain open.
