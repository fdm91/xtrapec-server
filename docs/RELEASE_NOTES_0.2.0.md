# MegaPEC 0.2.0 — Technical release notes (development preview)

**Date:** 2026-11-23. **Classification:** DEVELOPMENT PREVIEW / candidate for isolated integration testing; not stable or approved for production. **Schema target:** `003_inapp_notifications`.

## Improvements

- New address-book and private draft workflow; attachments and text-based reply/forward.
- New manager-editable labels and deterministic mailbox rules for incoming mail; list of eligible assignment operators now available to the GUI.
- Outbound SMTP attempts persisted before send, no silent retry of uncertain outcomes, optional file attachments.
- PEC receipt autodetection and correlation, download of original receipt EML, recipient-aware status (without signature verification).
- Per-mailbox/permission-restricted API tokens, expiry/revocation; separate external integration endpoints.
- Server-side filtered audit CSV export, zip downloads of all attachments, audited downloads.
- In-app notification center with user preferences and read-time mailbox authorization; distinct errors per mailbox, controlled access.
- Fix `ShieldUser` icon TypeScript compatibility issue and session datetime comparison portability.

## Schema changes

- Migration `002_operational_workflow`: adds contacts, drafts and attachments, labels and message labels, assignment rules, detected PEC receipts and API token tables.
- Migration `003_inapp_notifications`: adds user notification preferences (default enabled) and notification inbox table.
- Existing users, messages, mailboxes, IMAP UIDs, initial import policies/counters, access grants and EML volumes are not modified by these migrations.
- **Do not run Alembic downgrade in production.** It removes the new tables. Use coherent DB/EML preupgrade backups for recovery.

## Security and limitations

- Received `daticert.xml` plus correlation headers are indicators only; certificate signature, issuer trust and proof-value are **not** verified. PEC validity requires provider receipts and appropriate independent validation.
- Real IMAP provider, real SMTP acceptance/delivery, full browser UI, PostgreSQL migration, Docker images and frontend TypeScript/Vite builds remain **unverified for 0.2.0**. Existing v0.1 can remain running.
- Attachments are limited to 5 / 5 MiB each / 12 MiB total; uploaded base64 JSON may peak above raw file size.
- CSV formula injection escaped, API token hashes stored instead of secrets, scoped reads and downloads enforce mailbox access.
- Not yet implemented: LDAP/LDAPS + groups/mapping, custom RBAC, mass personalized PEC campaigns, Web Push, Exchange/Microsoft Graph/SMTP notifications, full bilingual GUI, signed receipt validation, legal preservation, web documentation deployment, GitHub/DockerHub distribution.

## Local verification (2026-11-23)

- 27 passed pytest with SQLite simulation; original initial-sync cases retained.
- Python compileall passes; Alembic 001->002->003 fresh migration and synthetic preservation of existing 0.1.0 user/mailbox/UID values passes on SQLite.
- Frontend TSX parser clean; no observed unused imports from static AST scan. **Full tsc/Vite build unavailable** due inaccessible npm registry in authoring environment (`EAI_AGAIN`).
- No test involving live PostgreSQL, real PEC provider, deployment, docs web host or browser.

## Controlled upgrade protocol

1. Keep the current `megapec` Portainer stack running; don't deploy this package blindly.
2. Stop worker if running, back up PostgreSQL and EML archive together and preserve Fernet key separately; test restore.
3. Build `megapec-api:0.2.0` and `megapec-web:0.2.0` **locally** on the user's Ubuntu using the release source ZIP. Run `npm run build` inside the Docker web build.
4. Update the **existing** Portainer stack using `config/compose.portainer-0.2.0-preflight.yaml` with identical environment/volume names and no worker. Verify migrate `Exited 0`, API/web healthy, HTTP 200 `/api/health`, login/CSRF and visible data.
5. Test new modules on a PEC account dedicated to tests before switching to `config/compose.portainer-0.2.0-sync.yaml` (single worker).
6. If migration or app fails, diagnose without deleting volumes; if necessary restore the matching backup, then revert to pinned 0.1 images. PostgreSQL schema downgrade is **not** a supported rollback.
