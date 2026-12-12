# Operator guide

This manual is for people who read, process and send certified email (PEC) in a browser. It requires neither server access nor IMAP/SMTP credentials. Ask your administrator which mailboxes and capabilities are assigned to you. Select the manual matching the installed version; do not follow instructions for features introduced only in a later release.

## Learning path

| Task | Chapter |
|---|---|
| Sign in, replace a temporary password and protect your account | [Account access and security](operator-access.md) |
| Navigate the workspace and interpret counters | [Overview and navigation](operator-dashboard.md) |
| Find a message, use filters and single or batch actions | [Inbox and Sent](inbox.md) |
| Inspect an envelope and download originals or attachments | [Reader and documents](operator-reader.md) |
| Compose, reply, forward and choose a signature | [Composition](send.md) |
| Resume saved work and share a draft | [Drafts](operator-drafts.md) |
| Check sending and recipient-specific receipts | [Receipts and outcomes](receipts.md) |
| Route, claim and close a case | [Collaboration](collaboration.md) |
| Manage names and addresses while retaining original evidence | [Contacts](contacts.md) |
| Prepare a personalized campaign | [Bulk campaigns](campaigns.md) |
| Manage alerts, channels and devices | [Operator notifications](operator-notifications.md) and [Preferences](preferences-reference.md) |
| Use the portal on a phone | [Mobile and PWA](mobile.md) |
| Document work and request support | [History, audit and support](operator-support.md) |

## What your account can do

A visible menu does not grant unrestricted access. The server rechecks rights on the mailbox and individual message. In Business mode the administrator can grant different roles and capabilities per mailbox or group; managing one mailbox does not make you an installation administrator. In Personal mode the owner has a private workspace and any local operators are each bound to one mailbox; Business groups, assignment workflows and campaigns are unavailable. Total access permits consultation within granted capabilities; controlled access depends on assignments, claim rights and specific visibility rules. Controlled sent mail has separate author and assignment visibility rules; it is not necessarily visible to every reader.

| Capability | Permits, when applicable | Does not imply |
|---|---|---|
| Read | Authorized list and message detail | Download, send, edit or administer |
| Download | Authorized original EML and attachments | Send or publish those files |
| Reply | Reply to the legitimate original message | Free composition, changing the primary recipient or forwarding |
| Send | New PEC from an enabled mailbox | Campaigns, assignments or changing policies |
| Workflow | Authorized status and label changes | Changing global policies |
| Claim | Take an eligible unassigned message | Reassign other people's work |
| Manage | Route and manage that mailbox | Administer other mailboxes |
| Bulk send | Use the enabled feature together with send rights | Bypass limits and confirmations |

Request only the capabilities needed for your job. If a feature is unavailable, do not use a colleague's account or direct URLs/API calls to obtain alternate access.

## Tutorial: a case from receipt to closure

Synthetic example: `office@example.invalid` receives «Documents requested for case P-104» from `requester@example.invalid`. These are not real destinations. The processing department must check the attachment and respond.

1. Sign in using your account. In Overview, check whether the mailbox has a synchronization error. Counters represent synchronized and authorized content, not everything that might exist at the provider.
2. Open **Inbox**. Choose the mailbox in Filters, select a relevant interval and search for `P-104`. If you manage a controlled mailbox, use the unassigned filter to find messages to route; otherwise search within messages you may view.
3. Open the result and verify sender, original subject, date, envelope and attachments. If the case requires originals, download the authorized EML and document into protected work storage; never forward them to personal email.
4. As manager, assign the message to the responsible user or group. As an operator with claim rights, claim only a message still available. The list may change after assignment according to effective visibility. Do not mark a request handled merely to hide work still outstanding.
5. Prepare the response from the original. Check actual recipient, CC, subject, body, attachments and signature. If a document is missing, save the draft and resume when it is available. Close the composer when not working on it to release collaboration locks.
6. When authorized, send once. The operation may wait for SMTP; do not duplicate it if the connection drops. Search for the same case in Sent, examine outcomes and available receipts for each recipient.
7. Complete the workflow status according to department procedure. When marking handled, enter a meaningful note, for example «Documents checked; response sent to the authorized recipient; receipts still to be checked». Do not claim delivery before verification. If a negative receipt or subsequent request reopens the case, report the problem and mark it unhandled when appropriate.
8. At the end of the shift, review open cases, drafts, uncertain sends and alerts. Share necessary references with the manager, not passwords or indiscriminate PEC copies.

**Expected result:** the original remains archived; any reply has its own EML and receipts; workflow changes are attributable in the log. Technical delivery and case closure are separate concepts. This tutorial does not guarantee delivery to an example address.

## Before irreversible operations

Do not send unchecked attachments, resend simply because a receipt is missing, or delete a draft before clarifying whether sending is in progress. If you handle evidentiary documents, retain original EML files and receipts according to organizational rules: the XtraPEC archive does not automatically replace a legally compliant preservation service. See [security](security.md) and [receipts](receipts.md).

## Additional controlled-mailbox procedures

When a case was routed to the wrong team, see [Reject and reassign](assignment-rejection.md). Managers can also calculate a historical rule impact and download its report using [Historical runs and reports](rule-executions.md). These operations have distinct permission and eligibility requirements; a manager role is not needed to return an eligible sole own assignment.
