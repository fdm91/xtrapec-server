# Direct and bulk PEC actions — 0.3.0-beta.7

> **Development beta.** Do not change production until the new build and recovery steps are verified.

## Per-message actions

Use the **Actions** menu on a PEC row. **Mark as unmanaged** and **Mark as spam** perform the server operation directly without sending the user to another selection toolbar. **Mark as managed** still needs the mandatory operator note in one focused dialog. Adding/removing a label opens a label picker only. Reply and Forward open the compose dialog directly. EML download, history and conversation search remain direct menu actions.

## Bulk actions

Select multiple PEC messages with the checkboxes. The contextual toolbar appears only when at least one message is selected and shows **Bulk actions** for two or more. The same action menu lets you mark messages managed/unmanaged/spam, attach/remove a label, and **Download selected EML files (ZIP)**. There is no separate action dropdown and Apply to selection form anymore.

Mutation commands are available only if **every selected message** can be modified. Read-only users, technical receipts and Sent messages may still be selected for authorized original EML export, but cannot be mutated. APIs revalidate access to every message before any batch write.

## Download multiple original EMLs

Maximum **50 PEC messages** and **100 MiB total uncompressed** per ZIP. Split larger selections into separate downloads. All original message bytes are retained and no IMAP flags or UID cursors change. Controlled-access mailbox rules apply individually. Exports are audit-logged.

## Release status

This beta still requires a complete frontend build, real-browser tests, PostgreSQL backup/restore validation and real provider integration tests before deployment. See the [roadmap](roadmap.md) for other pending features.
