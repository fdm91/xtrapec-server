# Read, search and organize PEC

Audience: readers, operators and managers of authorized mailboxes. Inbox contains already synchronized messages; it does not query the provider in real time. Sent includes XtraPEC sends and imported history. Opening the list or a message does not automatically change the workflow status or the provider's IMAP Seen flag.

## Navigate the lists

Open **Inbox** for received mail and **Sent** for outgoing mail. Rows show sender/recipients, subject, date, labels and relevant status; contact names may appear alongside the address representation. Rows may show assignments or a reply lock. Open a row for details; its checkbox selects it for batch operations rather than reading. On phones the same information can be arranged as cards.

## Filters field by field

Open **Filters**. Standard fields update the selection and return to the first page. Fields in **Advanced filters** are applied using the apply control; closing the dialog does not necessarily apply advanced fields. Reset advanced filters clears that section: check standard filters separately.

| Control | Use and result |
|---|---|
| Search messages | Searches subject, sender, recipients and textual body, not PDF or other attachment contents. The server considers at most 200 query characters. |
| Mailbox filter | All authorized mailboxes or one specific mailbox. Use first to narrow results. |
| Message status (Inbox) | All, unmanaged, handled, spam; unassigned is available for managers with controlled mailboxes. |
| Delivery status filter (Sent) | All, sending, submitted (SMTP), accepted, delivered, delivery error, uncertain, SMTP error and partial. |
| From / to date | Inclusive days in Europe/Rome. Either bound may be omitted; use a short period for broad searches. |
| Label | A particular existing label. Identical names in two mailboxes need not represent the same ID; select the mailbox first if in doubt. |
| Show technical receipts in Inbox | Includes recognized receipts normally hidden. Use all statuses when looking for receipts because workflow filters exclude them. |
| Search mode | Contains text searches substrings; word search uses indexed words. It is not semantic search and does not guarantee stemming or spelling correction. |
| Sender / Recipient / Subject | Separate substring criteria, up to 150 characters each, combined with other criteria. |
| Labels present | Any, with labels, without labels; without labels is incompatible with a specific label. |
| Send origin (Sent only) | All, sent by XtraPEC, imported from provider. Distinguishes historical sends from those with an application author. |

Substring search over encrypted fields examines a bounded candidate set (25,000). An overly broad query may request a narrower period/mailbox; a rejected query does not prove the message is absent. Word search uses blind indexes rather than traditional full-text search. Pagination is server-side: the next page changes the visible subset.

## Search examples

**Case received during a known interval:** Inbox, Office mailbox, 1–15 November, search `P-104` using contains text. Add Sender if too many matches. If you know complete words from the subject, try word search. Apply advanced filters. Verify the actual subject and sender in the reader: the same case code may appear in other messages.

**Unclassified cases:** select unmanaged, open Advanced filters > Labels present > Without labels and apply. Results are not necessarily unread; they match operational status and absence of labels.

**Unassociated receipt:** open Inbox, select the mailbox used for sending, all statuses, include technical receipts, narrow dates and search for the relevant subject/address. Inspect the receipt. Do not invent a manual association or resend merely because it is not in the Sent detail.

**Send outside XtraPEC:** in Sent select the mailbox, origin imported from provider, dates and recipient. An absent operator name is normal for imported history; do not attribute it to the current owner.

## Single-message actions

| Action | Effect |
|---|---|
| Mark handled | Requires an operator note and confirmation; changes shared workflow state, not the original. |
| Mark unhandled | Directly reopens workflow state. Verify that the row appears in the unmanaged filter. |
| Mark spam | Changes operational spam state; does not delete via IMAP or create an antispam rule by itself. |
| Add/remove label | Select an authorized label; changes classification, not the EML. |
| Download EML | Downloads the original with download rights; does not modify or forward it. |
| Assignment / claim | Depends on mode and grants; see [collaboration](collaboration.md). |

Technical receipts and sent mail do not have the same workflow states as operational incoming PEC. If an action is absent, check direction, type, state and capability. The management note can contain up to 2,000 characters; avoid passwords, irrelevant data or entire PEC bodies.

## Batch operations

1. Narrow filters to the relevant mailbox or case. Select the required row checkboxes or select all messages on the page. Selection applies **only to the current page**; changing page, search or filter clears it.
2. Check the count and open batch actions. An action is available only if compatible with the entire selection (rights and message type). For one row use its actions menu or single selection.
3. When marking handled, enter the note and confirm; for labels choose one available in all selected mailboxes. Mark unhandled/spam are direct actions: check selection first. They do not automatically assign the case to someone else.
4. Wait for the result, refresh and verify status. The backend validates the selection; an unauthorized or no longer eligible item may block the operation. Do not repeat indiscriminately with a larger selection.
5. To export, download selected EML as ZIP: at most 50 messages and 100 MiB of original files per request. All EML files must exist and be authorized. Reduce selection if it exceeds the limit. Do not bypass rights by requesting file IDs.

If a message is missing, reset status and filters, check technical receipts and origin, interval/time, grants and synchronization. Refresh reloads portal data; it is not a command to force IMAP. See [reader](operator-reader.md) and [support](operator-support.md).

## Rejected badge in the list

For controlled mailboxes an authorized admin or manager sees Rejected instead of Unassigned when the current reason is available. A Reply badge can remain visible: it does not mean the PEC is Handled. Open Unassigned and inspect the reason by hover, Tab or tap, then reassign. There is no new Rejected filter: use Unassigned. See [rejections](assignment-rejection.md).
