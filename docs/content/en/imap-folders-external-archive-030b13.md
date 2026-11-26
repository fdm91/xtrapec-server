# IMAP folders, Sent and external PEC archive — beta.13

## Mailbox folder mapping

When creating a PEC mailbox, **Discover folders** performs an IMAP `LIST` on the configured account (without modifying provider mail). Classify each folder as *primary Inbox*, *Sent*, *incoming with an automatic label*, or *do not sync*. The optional label is based on the remote folder name. Extra folders use independent UIDVALIDITY and UID cursors. After the first import, changing the primary INBOX requires a controlled migration rather than a silent reset.

Provider Sent is always outgoing mail; it never has managed/unmanaged workflow status. Imported historical messages have **unknown operator attribution**. XtraPEC-authored sends retain the actual authenticated author (`created_by_id`). Never guess who sent a legacy message.

## Separate external archive

An external paid PEC archive is **not** an IMAP subfolder. Configure at most **one independent IMAP-only account** per primary PEC mailbox, with dedicated TLS host/port, username and encrypted password, and explicitly selected folders. No SMTP is configured or attempted for the archive. Archive folders use their own UID namespace and message-location table. Reconfiguration of a live account identity with historic UID cursors is blocked; recoveries require an assisted migration. Previous “archive” subfolders of the main account remain unchanged, treated as regular incoming subfolders; no historic EMLs are moved.

## Quota status

The app examines `GETQUOTAROOT` and the separate untagged `QUOTA` response, then probes `GETQUOTA` on returned quota roots as needed. If no valid figures are returned, the UI says *Quota unavailable via IMAP* and does not invent a percentage. On a particular provider, proprietary methods may still require a separate documented adapter. Real provider validation is pending.

## Rollout safety

Backup database and original EMLs together, verify isolated restore and PostgreSQL clone migration before preflight. Preserve Fernet key, existing stack/volume identities, and IMAP cursors. Imported Sent must not be assignable or marked managed. External historic archive mail must not produce new-mail notifications. Do not deploy as stable without browser/provider E2E.
