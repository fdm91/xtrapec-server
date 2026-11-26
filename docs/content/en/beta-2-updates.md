# XtraPEC 0.3.0-beta.3 — Update and admin guide

**Beta preview — do not promote to a public stable release without integration tests.** The UI presents operational help, not marketing slogans or generic risk notices.

## Recipients and attachments

To/Cc/Bcc fields tokenize email addresses into removable chips when users press Enter, Space, comma or semicolon, or paste multiple addresses from a clipboard. Invalid entries are flagged. The application accepts **up to 5 files, 20 MB each, and 100 MB total**, in decimal units. Nginx allows 145 MB request bodies for base64 encoding. This approach can consume considerable memory on a small 2 GB host; load-test large sends first.

## Overview, sidebar, pagination

The **Accessible mailboxes**, **Incoming messages**, **To handle** and **Unread by me** KPI cards are interactive and route to their respective sections with matching filters. The header mailbox count opens a connection-status popover. Pending messages appear as red counters beside the mailbox menu and on each mailbox card. Clicking a card opens the Inbox filtered to that mailbox. Navigation scrolls on small screens and list pages expose totals and page navigation.

## Mailbox settings and advanced rules

Administrators can edit mailbox labels/descriptions, security protocol, endpoints, poll interval, and credentials. Blank password fields mean **retain existing secret**. Once a first-import UID snapshot exists, changing IMAP server, user or folder in place is disallowed to prevent UID-cursor corruption; use a controlled migration or a new mailbox.

The rule builder supports nested **AND/OR/NOT** groups with subject, sender and body predicates, as well as contains, excludes, equals, starts-with and ends-with. Expression trees are server-validated and bounded to 40 nodes / 7 levels. Rules affect new incoming messages only.

## MFA and passkeys

Administrators must enroll at least one strong factor after the upgrade before accessing PEC records. TOTP enrollment requires the current password and a one-time code from an authenticator app. Secrets are Fernet-encrypted; TOTP replay is rejected. Per-user mandatory MFA flags are supported, while group/global policies are still pending.

WebAuthn passkeys require HTTPS and exact RP/origin configuration: `APP_WEBAUTHN_RP_ID=pec.example.com` and `APP_WEBAUTHN_ORIGIN=https://pec.example.com`. The browser must use the same hostname. Localhost is a development exception. If these values are unset, TOTP remains available and passkeys are disabled. **A real browser/authenticator end-to-end test is required before public availability**; source checks alone are insufficient.

## Upgrade and recovery

Stop only the XtraPEC worker and pause outgoing sends for a consistent database + EML backup. Protect the original Fernet key. Build the `0.3.0-beta.3` API/Web images in `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/` and verify the frontend TypeScript/Vite build. Update the **existing** `xtrapec` Portainer stack with the preflight Compose first; verify Alembic `005_auth_factors`, login/onboarding, current records, search, rule builder and mail viewing. Reenable only one worker using the sync Compose after checks.

Never delete volumes, rotate Fernet casually, blindly downgrade Alembic, or auto-retry uncertain SMTP sends. Test backup recovery in isolation. LDAP/groups/custom RBAC, bulk campaigns, push/Graph/Exchange notifications, cryptographic receipt verification and donation workflows remain roadmap items. GitHub/Docker Hub publication is **not** confirmed.


## Verification status

49 backend Python/SQLite tests passed, plus five clipboard-recipient cases and a simulated 003→005 schema upgrade preserving stored users, mailbox UID cursors and messages. The production Vite/TypeScript bundle, PostgreSQL upgrade, real HTTPS/WebAuthn browser ceremonies, and restoration of backup archives still require independent testing before a public beta.

### Python dependency build fix — 23 November 2026

`webauthn==3.0.1` requires `cryptography>=49.0.0`. The original `cryptography==46.0.4` pin was incompatible; FIX1 sets `cryptography==49.0.0`. Current source location: `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`. No schema, volume, Compose project or Fernet key changes are needed. Docker build and real HTTPS passkey tests remain pending.

CI: corrected the GitHub Actions Fernet test key to 32 decoded bytes; 49 local backend tests pass.

### FIX2 — Contacts pagination and WebAuthn frontend build

The private address book now shows **25 contacts per page**, using the server-provided total and the existing translated pagination controls. The browser WebAuthn adapter now models incoming JSON descriptor IDs as Base64URL strings and converts them into the binary `BufferSource` values required by `navigator.credentials`. Browser response encoding also preserves the offsets of typed-array views. No new visible labels were introduced: both the Italian and English localization catalogs were reviewed.

**Verification:** strict TypeScript compilation of the WebAuthn module and the mocked registration/authentication test (`node scripts/test_webauthn_encoding.mjs`) passed. The full Vite production bundle and real HTTPS passkeys remain unverified until the maintainer builds and tests the host images. No schema, API, Docker volumes or secrets change.
