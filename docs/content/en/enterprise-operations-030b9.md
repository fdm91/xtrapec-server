> **Beta.13 clarification:** the older "Archive" folder option described below refers to a **subfolder of the main IMAP account**, not a separately purchased archive account. Current configuration separates incoming subfolders, Sent and the [external IMAP archive with distinct credentials](imap-folders-external-archive-030b13.md). Historical notes are retained for migration compatibility.

# Enterprise operations — XtraPEC 0.3.0-beta.9

> **Development beta only. Not deployed or approved for production.** Real PostgreSQL recovery, browser/TypeScript/Vite builds, provider IMAP/SMTP and Active Directory integration are still unverified.

## Additional IMAP folders: Sent and archives

From **PEC mailboxes → Settings → Additional IMAP folders**, administrators can opt in remote folders such as `Sent` or `Archive/2026`, choose either **Sent (provider)** or **Archive**, select an independent historical classification policy (`all`, `until_date`, `none`) and enable polling. All additional folders **default to disabled**. Names must match the provider's IMAP folder names exactly; automatic discovery is not yet implemented.

Each folder has its own UIDVALIDITY, next UID and persisted initial import snapshot. The existing INBOX cursor is **never overwritten** by extra-folder ingestion. Messages are fetched read-only with `BODY.PEEK[]`, original EMLs are retained, and byte-identical EMLs in newly indexed folders are linked using SHA-256. Provider Sent messages appear as **“Imported from IMAP”**, not as confirmed deliveries. Older EMLs from previous versions may lack SHA-256 until a future optional reindexing. Receipt signatures are **not** cryptographically verified.

On errors or UIDVALIDITY change, the folder cursor remains unchanged and an error is recorded. Disable the folder and use **Revalidate folder read-only** after checking the provider. Revalidation only clears the error when the saved UID generation still matches. Never reset UIDVALIDITY or delete existing data as a shortcut.

## Multiple users and group assignments

Controlled mailboxes now allow a PEC manager to choose **multiple users and groups** for a received message. The picker searches authorized principals server-side. The API validates the complete new set before committing; any unauthorized target aborts the whole change. Visibility is recalculated for message lists, details, attachments, downloads and notifications. Legacy single-user assignment remains supported. Message automation rules can target one authorized group instead of a user, with the existing AND/OR/NOT conditions.

## Independent platform SMTP and notifications

Configure the **system SMTP** separately from mailbox SMTP: server, port, SSL/TLS or STARTTLS, sender and credentials. The feature is disabled by default. You can send a test email to the signed-in administrator and opt in mail for new PEC/assignments, sync failures and storage quotas. User notification preferences and mailbox ACL still apply.

Queue records are persisted and deduplicated. A record is committed as `attempting` *before* contacting SMTP; results become `sent` or `unknown`. **Uncertain outcomes are never automatically retried**, preventing duplicate email alerts. Use one worker only. The outbox is visible to admins. Password reset by email, Exchange/Microsoft Graph and browser Web Push are **not** included in this beta.

## Quotas in the dashboard

The administrator's mailbox page shows the last saved IMAP QUOTA snapshot and threshold warnings. A mailbox settings panel provides on-demand refresh. With system SMTP and quota alerts enabled, the worker checks approximately every 30 minutes and rate-limits threshold email alerts to one per active opted-in administrator per day. An unsupported IMAP QUOTA extension is displayed as unsupported, never interpreted as zero usage.

## LDAP safeguards

Optional nested group resolution is cycle-safe and depth-limited. Admins can configure a minimum expected user count, maximum allowed destructive change percentage, and optional deactivation of LDAP identities missing from a successful scoped sync. No audit or user records are deleted. Review expected BaseDN scope carefully before enabling scheduled changes. Real AD testing is still required; LDAP user passwords are never cached.

## New API endpoints

All routes are under `/api/v1`. Additional folders: `GET/POST /mailboxes/{id}/folders`, `PATCH /mailboxes/{id}/folders/{folder_id}`, `POST /mailboxes/{id}/folders/{folder_id}/revalidate`. Quotas: `GET /mailboxes/{id}/quota` and `GET /mailboxes/quota/summary`. Assignments: `GET /mailboxes/{id}/assignable-principals`, `GET/PUT /messages/{id}/assignments`; legacy `PATCH /messages/{id}/assign` is retained. System SMTP: `GET/PUT /system-mail/settings`, `POST /system-mail/test`, `GET /system-mail/outbox`. Every endpoint requires authorization; settings/outbox and extra folder management are admin-only.

## Migration, backup and rollback

The additive Alembic migration `009_enterprise_ops` follows `008_ldap_schedule`, introducing folders, message locations, assignees, SMTP outbox and quota snapshots. No existing INBOX UID, EML or Fernet key is reset. Before changing the single existing `xtrapec` Portainer stack: stop only the PEC worker, pause sends, verify volume mounts, back up PostgreSQL plus EML and prove recovery in an isolated environment. Do **not** use `down -v`, volume pruning or an automatic Alembic downgrade. Rollback needs a matching DB+EML+image restore and the same Fernet key.
