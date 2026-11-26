# PEC message operations, labels and rules — beta.5

## Beta.14 — labels and filters

IMAP subfolder labels use short names and distinct colors; managers may edit label colors. Inbox and Sent can filter by labels at SQL level. See [Labels and filters](labels-filters-030b14.md).


**Status:** development beta source only, not deployed. Backend permission tests pass; full production Vite build is still required.

## Message operations
To mark a message **Managed**, enter a mandatory operator note and confirm. The API rejects changes missing either confirmation or the note. To undo, choose **Mark unmanaged**. Technical acceptance/delivery receipts have no operational state. Read-only accounts can view and download but not mutate messages.

The message history displays authorized audit events with actor and timestamp. Select multiple messages for state and label updates after server-side per-message permission checks.

## Shared labels and rules
One label identity can be assigned to multiple mailboxes, and applied labels are shown in message rows. The new AND/OR/NOT editor accepts one condition or nested groups, with functional removal and collapsing one-child groups.

## Pagination and credentials
Supported lists have 20 (default), 50, 100, or 250 items per page. IMAP credentials can be reused for mailbox SMTP during creation and update. Provider presets remain editable.

**Not available yet:** IMAP Sent/archives, platform notification SMTP/password reset, quota alarms, group message assignment, bulk personalized PEC campaigns and remaining roadmap items. Consult release notes for testing limitations.
