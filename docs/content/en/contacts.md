# Contacts and conversations

## Personal and shared address books

Personal mode provides a personal address book. In Business, the address book type selector allows Personal and, if enabled, Shared. Personal contacts are private to the owner. Shared contacts are a Business feature enabled by admin; authorized managers may administer them according to configuration, ordinary readers may use them when available. Switching type changes displayed content: always check which book you are editing. A contact does not grant access to mailboxes or messages associated with the address.

## Create a contact from scratch

1. Open **Contacts** and select the desired type. Open New contact (a collapsible section on mobile).
2. Enter Name and Email address, both required. Synthetic example: `Processing office`, `processing@example.invalid`. The address must be syntactically valid; the application does not certify that it is active or belongs to a PEC provider.
3. Fill Company, Phone and Notes as useful. Notes are limited to 1,000 characters in the interface. Use a department name and necessary data only; no credentials, keys or unnecessary confidential details.
4. Save the contact. Use Filters to search by name, address or company and verify. The server limits the search term to 120 characters. Lists are paginated; one page is not the entire address book.
5. To correct an address, edit and save. When no longer needed, delete only the correct entry after confirmation. Editing/deleting contacts does not rewrite existing original messages or receipts.

## Add from a PEC

In a message Actions menu, quick-add for unrecognized contacts may be available for inbound sender or outbound recipients. Select the actual address, verify it belongs to the correspondent rather than a provider transport address. Enter a useful name and save into the appropriate book. Existing contacts may not be offered; a technical receipt or your own mailbox is not a new correspondent. Verify in Contacts and message search. Name resolution is separate from EML content.

## Use suggestions and disambiguate names

In the composer type part of a name or address. Search includes personal and enabled shared contacts; for an identical address the personal entry takes precedence. A department saved as «Legal» in Shared and «Counsel» in your personal book may appear with your own label. This does not change the address. If two contacts have similar names but different addresses, verify the complete address before confirming. Do not select a suggestion only because it appears first. If a contact changes after draft creation, reopen the draft and verify existing recipients: do not assume a retroactive update to saved addresses.

## Conversations with a contact

From Contacts or relevant PEC actions, open conversations with the contact. The list searches authorized messages for the actual address, not all correspondence across all mailboxes. Technical receipts are excluded from contact search. Open a result and check direction, mailbox, subject and date; if missing, check ACL or whether a different historical address was used. Identical names do not make addresses equivalent. For specific case references and receipts use the reader and [receipts](receipts.md).

## When a contact does not appear

| Symptom | Check |
|---|---|
| Shared address book absent | Personal/Business mode and global enablement; do not request administrator rights just to read contacts. |
| Cannot edit a shared contact | Book type and management rights; ask the responsible maintainer to update it. |
| Name differs from original | Personal/shared resolution; check actual MIME address. |
| Missing suggestion | Search address and company, check active book and refresh after save. |
| Empty conversation | Exact address, ACL, synchronization and different historical addresses. |

Administrative request `SharedSettingsIn.enabled` is a required boolean; disabling does not equate to deleting contacts. [API models](api-models.md) lists creation/update request fields.
