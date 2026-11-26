# XtraPEC v0.3.0-beta.10 — Release notes

**Development source, not deployed.** See `docs/RELEASE_NOTES_0.3.0-beta.10.md` for full Italian and English documentation.

- Personalised PEC campaigns: CSV/XLSX/multiline input; strict placeholders; preview; drafts; one message per recipient; rate-limited worker; at-most-once SMTP, no automatic retry of uncertain outcomes; pause/resume/cancel and CSV reports. Disabled by default.
- Granular strong authentication policies: global/user/group optional, any, TOTP, passkey or both. Backend enforcement, login challenge progression, restricted factor-enrolment session, admin survivability safeguards.
- Alembic **`010_campaigns_auth`** additive; no legacy IMAP cursor or EML rewrite. New Python dependency `openpyxl==3.1.5`.
- SQLite unit tests and migrations validated in isolation. **Not verified:** complete Vite/npm build, PostgreSQL/EML restore, real LDAP/WebAuthn/SMTP provider tests, Docker deploy, GitHub/Docker Hub publication.
