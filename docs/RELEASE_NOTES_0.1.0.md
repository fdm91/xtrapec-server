# MegaPEC v0.1.0 — Initial technical preview

**Status: source prepared, official public release pending QA and publication.**

### Added

- Brand and responsive React/TypeScript workspace, admin and operator views.
- FastAPI and PostgreSQL with Alembic baseline migration.
- Multi-mailbox TLS IMAP/SMTP settings from UI, credential encryption and session/CSRF protections.
- Single-worker read-only IMAP ingestion, local message states, per-message read/audit, original EML and attachment downloads.
- Shared/controlled mailbox access, basic roles/grants and manual assignment.
- Outbound plain-text SMTP sending with To/Cc/Bcc and explicit limitation of `submitted` status.
- **One-time initial synchronization policy**: all existing messages managed, through an inclusive Italy-local date, or none. Server UIDNEXT/UIDVALIDITY snapshot prevents misclassifying new mail. Resume-safe cursor, audit events and progress counters.
- Docker Compose configurations (source build and public-image deployment) and MkDocs documentation source.

### Security and operations

- TLS-only mail connections; server-side access checks; Argon2id credentials; Fernet encryption key outside database; audit trail; Nginx security headers and login rate limit.
- The worker never marks mail as read, moves it or deletes it from the provider.
- Oversized PECs stop ingestion instead of being skipped. UIDVALIDITY changes during initial import stop safely for administrator investigation.

### Known gaps

- No receipt matching, advanced LDAP/RBAC, automatic rules, bulk mailing, push, API tokens, complete English i18n, or compliant legal preservation.
- Not yet validated against real PEC providers, PostgreSQL/Docker production deployments or a completed frontend npm build in this environment.
- No GitHub tag, Docker Hub image, or hosted docs publication is claimed until separately verified.
