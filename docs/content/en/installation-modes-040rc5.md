# Enterprise and private installation — 0.4.0-rc.5

**Development only; do not deploy.** Cumulative RC4; additive migration `028_installation_mode`.

## First installation

After the initial owner login and MFA/passkey, explicitly select Enterprise or Private and confirm. The database persists the choice; the locked singleton rejects updates/deletion and no UI/API switch is available. Existing databases with accounts/mailboxes/history stay Enterprise, including personal existing installations. No converter; never delete volumes to switch. Workspace and worker are gated while pending.

Enterprise retains LDAP, ACLs, roles and message assignment. Private has local identities only, one global administrative owner and additional operators each bound to a single active mailbox. Configure a mailbox first; create a user with a free mailbox atomically. The owner may bind one personal mailbox and administer all others. Unbound mailboxes are admin-only; deactivation and retirement retain the binding. No automatic transfer of history. The owner and server/backup administrators have technical access; do not promise privacy from them.

Private mode disables LDAP, groups, configurable roles, assignment, group drafts, impersonation, shared contacts, integration tokens and bulk campaigns (conservative initial scope). Seeded role rows are inert. Labels, workflow states, ordinary sending, personal/mailbox signatures, MFA, backups, audit, syslog and monitoring remain. The backend enforces the restrictions independently of UI. In Mailboxes, the owner can hide a mailbox in Overview and/or disable their push for it, independently of other users and synchronization. Preferences can disable all account push. Email and in-app notifications remain separate.

## Contacts, Inbox and mobile

Actions > Conversations with contact lists authorized incoming/sent PEC, paginated, using exact case-insensitive stored sender/recipient addresses, not body substring search. Receipts are excluded; addresses only in unindexed MIME parts are not searchable yet. Personal contacts remain owner-managed. Enterprise admins and effective active-mailbox managers edit/delete enabled shared contacts. Add contact prepopulates a known unmatched address from the message action; for multiple recipients choose explicitly, no fabricated contact name. Inbox defaults to All; Spam remains separate and persisted workflow is unchanged. Mobile corrects shared KPI, record-card, filter and table spacing.

## API, storage and recovery

`GET /api/v1/installation`, `POST /api/v1/installation` with `{mode,confirmed}` requires owner, strong session and pending singleton; replay 409. `POST /api/v1/installation/bind-owner` with `mailbox_id`; private `POST /api/v1/users` requires `private_mailbox_id`. `GET/PUT /api/v1/installation/preferences` (`push_enabled`), owner `PUT /api/v1/installation/mailboxes/{box_id}/preferences` (`dashboard_visible`, `push_enabled`). `GET /api/v1/messages?contact_email=...` applies ACL before counts/paging; `dashboard=true` filters preferences. `GET /api/v1/contacts/shared-settings` includes `can_manage`. Preserve authentication/CSRF. One-to-one `mailbox_grants.private_binding` partial unique indexes and check; singleton lock serializes binding. New preference columns; no mandatory environment setting.

Authenticated portable backup schema 028 records mode. A fresh isolated pending target can adopt archive mode; private restore requires identities, mailboxes and permissions together. A mismatched locked target rejects restore; schemas 023–027 are treated as Enterprise. Preserve actual stack, credentials and verified coherent DB/EML backup; rehearse 027→028 on an isolated clone before deployment. No blind downgrade or hot restore. No deployment/publication approval. Real PostgreSQL, concurrency, compiled SPA and security remain pending.
