# Users, groups, LDAP and passkeys — beta.4

## Identities and permissions
New local accounts have no implicit mailbox access. An administrator creates an account and later grants read/send/manage permissions from **Users and roles**, for a specific mailbox or access group. Direct user and group grants are combined. Global platform admins retain administrative access; the original bootstrap owner cannot be demoted or disabled via ordinary API/UI actions.

## LDAP/LDAPS directory
Configure LDAP server, port, verified LDAPS (636) or StartTLS (389), bind DN and password, user/group BaseDN, filters and attribute mappings (`sAMAccountName`, `givenName`, `sn`, `mail`, `cn`, `member`). Use a least-privilege read-only service account. The server CA must be trusted by the container. Domain user passwords are never cached. Imported users authenticate through LDAP bind. Sync is manual in this beta; scheduled sync is still pending. Existing local identities are never silently converted on username/email collision.

## Passkeys
WebAuthn requires a secure origin and matching relying-party ID. Configure `APP_WEBAUTHN_RP_ID=<hostname>` and `APP_WEBAUTHN_ORIGIN=https://<hostname>`, place XtraPEC behind valid HTTPS and set `COOKIE_SECURE=true`. Open the exact HTTPS origin in the browser, not a remote IP/Tailscale URL over plain HTTP. The UI displays actionable information when the configured origin differs. Real authenticator E2E testing has not yet been completed.

## Upgrade, data integrity, and rollback
Keep existing volumes and encryption key. Back up PostgreSQL + EML with the worker stopped and sends paused; prove restore before migration. Alembic 006 adds group/LDAP/owner tables without touching mail data or IMAP cursors. No automatic destructive schema downgrade. Keep Italian and English content and documentation in sync for every change.


### FIX1 - LDAP frontend build (23 Nov 2026)

Corrected the React state typing of `ldap.transport` in `IdentityAdmin.tsx`, allowing both `ldaps` and `starttls` instead of only the initial literal. No changes to stored values, API, UI translations, database or Docker volumes. Full `tsc -b && vite build` must be verified on the host.
