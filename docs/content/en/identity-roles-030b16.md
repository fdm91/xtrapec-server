# Identity, PEC roles and security — beta.16

## Roles and permissions

Under **Users and groups → PEC roles**, three immutable templates are available:

| Template | Read | Send | Download | Workflow/labels | Manage | Bulk send |
|---|---|---|---|---|---|---|
| Read Only | Yes | No | Yes | No | No | No |
| Read/Write | Yes | Yes | Yes | Yes | No | No |
| PEC Manager | Yes | Yes | Yes | Yes | Yes | No |

Admin is a separate global role with mandatory strong authentication; custom mailbox roles cannot elevate users to admin. Bulk sending is always explicit. Manage includes assignment and rule/label administration and implies read/send; download and workflow remain configurable. Controlled-mode visibility still requires assignment unless Manage is granted. The legacy global read-only ceiling remains; the legacy manager role alone grants no mailbox rights. Create/update roles using the shared permissions matrix and assign them to users/groups in individual mailbox grants, or select manual permissions. Changes propagate to all linked grants in one transaction; assigned roles cannot be deleted. Existing grants retain their bits (NULL Download/Workflow = legacy inheritance). Direct and active-group grants are additive, not explicit deny overrides.

## Profiles and LDAP

Required identity fields remain first name, last name, username and email. Optional phone, mobile, tax ID, date of birth, address and up to 20 custom fields are editable for local accounts. These fields are private to the user and administrators, not assignee pickers. Configure user/group BaseDN, custom filters, base/one-level/subtree scope, standard and optional LDAP attribute mappings including custom.*; birth dates use ISO YYYY-MM-DD, unsupported formats remain empty. Directory-managed profiles are read-only locally. Do not map secrets; typical sensitive attribute names are rejected, but administrators must choose appropriate fields. Manual account disable survives LDAP reconciliation; explicit reactivation is required. Disable/role changes revoke sessions and tokens. Existing sync safety thresholds remain enforced.

**LDAP cache:** off by default, 0–24 hours. Only active non-admin users with enrolled strong authentication and an online-validated password (12–200 characters) receive an irreversible Argon2id verifier, never recoverable LDAP passwords. Offline fallback only when initial TCP connection is unavailable, never after reachable bind denial or TLS failure. TOTP/passkey still required. Absolute verifier expiry does not slide on offline use; ordinary session policy still applies. Remote password/account revocation while a directory is genuinely unreachable cannot be detected instantly: keep lifetime short, use local disable, and revoke LDAP cache/session/challenges explicitly. LDAP settings changes and removal of strong factors invalidate the cache. Leave disabled until the risk is accepted and the real directory tested.

## Inbox and mailbox health

Ordinary Inbox entry defaults to To manage; select Managed or All states for history. Spam remains a separate classification; Sent retains delivery states. PEC read/unread indicators are removed; opening a message does not mutate workflow, but `message.read` audit remains. Legacy `message_reads` data is preserved and no longer written. Notification read states remain independent. Overview shows Mailboxes, Incoming, To manage, Managed; the Offline mailboxes KPI appears only when an active readable mailbox has at least three consecutive primary IMAP access failures. Click to filter Mailboxes. Connection/login/read-only SELECT are the access check; a successful SELECT resets the streak even if later import/archive fails. SMTP, quota, LDAP, parsing and additional-folder errors do not establish primary mailbox offline status. The worker persists the count; visible UI polls summary every 30 seconds. This is not an SMTP health probe or live check when worker is stopped.

## External API

Tokens have independent `read`, `download`, `send`, `manage` scopes and mailbox lists. New manage scope covers message state, multiple assignments, label links and label/rule administration in authorized mailboxes only; shared label mutation requires all affected mailboxes. Every bearer request rechecks expiry/revocation and active admin creator. Audit includes token ID, not the secret. No global administrative privilege, user/LDAP/settings or campaign API is granted. Existing tokens do not gain manage automatically. UI API: `GET/POST /api/v1/mailbox-roles`, `PUT/DELETE /api/v1/mailbox-roles/{id}`; grants with `role_id`, `can_download`, `can_workflow`; `POST /api/v1/users/{id}/revoke-ldap-cache`. Explicit `role_id: null` detaches a template; omission retains it. PEC `read_filter` is removed (422); use `state=unmanaged|managed|spam`. See local OpenAPI for payloads.

## Release

Additive migration `015_identity_roles_health` preserves UID, EML, existing permissions and history. Development preview: SQLite tests and CSS fixtures do not replace full Vite build, PostgreSQL, LDAP/IMAP/SMTP and real browser validation. Review upgrade/restore procedure on a clone before deployment.
