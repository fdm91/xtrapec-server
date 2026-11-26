# IMAP labels, filters and colors — beta.14

**Automatic labels.** IMAP `INBOX.Contracts` creates the short label `Contracts`. New labels use random colors from a high-contrast palette distinct from the application's blue/cyan brand, avoiding repeat colors per mailbox while available. A manager may edit any managed label color in **Labels and rules → Save color**.

**Historical messages.** For a beta.13 auto-label saved with a full IMAP folder name, open **PEC mailboxes → Settings → IMAP folders and classification → Relink labels**. It safely renames clearly system-generated labels if no collision exists, and relinks up to 500 already indexed folder messages per operation. Repeat when needed; no UID cursor or EML changes. Messages that have not yet been imported still require an ordinary IMAP worker sync. A conflicting manual label is not overwritten.

**Mail filters.** Inbox and Sent now support labels, label presence/absence, sender, recipient, subject, dates, read and delivery/workflow status. Sent also supports filtering by origin (XtraPEC versus provider history). All queries run on the server before total counts and pagination, with the user's effective ACLs applied. Drafts gain search, mailbox and attachment filters. Campaigns gain search, mailbox and status filters. Existing audit, users and contacts filters remain available.

**Layout.** Folder mapping and independent PEC archive settings use the same canonical padded cards and controls. Folder discovery buttons explicitly distinguish the primary PEC connection from the external archive.

**Status:** development beta only; complete browser and real-provider integration tests have not yet been performed.
