# Interface, audit and access rights — beta.11

This guide covers the **source-level** UI overhaul of beta.11. It is not a claim of browser or production validation.

## Navigation

**Workspace:** Overview, Inbox, Sent, Drafts, Contacts, PEC mailboxes, Bulk sends (only when explicitly authorized), Audit log. The daily workflows stay here.

**Administration:** Users and groups, system SMTP and notifications, global bulk campaigns settings, strong-auth policies, mailbox quota monitoring. Admin strong-auth is non-optional and shown as a read-only status for administrator rows; global/user/group policies for non-admin accounts remain configurable.

## Local accounts

Search users in Users and groups. **Actions → Edit** changes local first name, surname, username, email and global role. **Actions → Disable/Enable** changes active state. LDAP identity fields are read-only. The bootstrap owner and current administrator cannot be disabled from the actions menu, and backend last-admin safeguards remain mandatory. New accounts do not gain implicit mailbox access.

## Audit log

The most common filters (date range/event type) are immediately visible. Open **Advanced filters** for sender, recipient, subject, message ID, operator (admin) and authorized mailboxes. Click **Search** to apply changes, **Clear filters** to reset, **Export CSV** to export authorized results, and **Details** to inspect per-event technical metadata. ACL is enforced by the API.

## Sender display and IMAP storage quota

A mailbox card has a quota progress bar only where a previous successful IMAP QUOTA snapshot is available; otherwise no percentage is shown. For PEC transport envelopes, the `posta-certificata@...` technical address is removed from presentation only; names saved in the user's private contact book take priority. Original EML data remains unchanged.

## Explicit bulk send privilege

A mailbox grant for a user or security group now includes a separate **Bulk sends** bit, in addition to ordinary send. Existing grants default to **denied**. Admin enables the global campaign module under Administration, but authorization to operate a given mailbox remains scoped to user/group grants. A server-side check guards preview/create/list/read/start/pause/export and the worker rechecks permission before delivery. Revocation stops further sends. The Workspace editor separates campaign details, recipients and message content for clarity.

## Visual rules

Plain card titles, shared spacing and control heights, one prominent primary action, secondary navigation actions, dangerous actions only when warranted, advanced search behind a disclosure and responsive data tables. Reuse `UiPanel`, `UiField`, `UiActionBar`, the central tokens and CSS components, and the mandatory design contract. Legacy CSS is not fully eliminated; browser responsive review remains pending.
