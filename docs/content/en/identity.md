# Users, groups and permissions

## Create accounts and grant access

In Users and groups create a local identity with profile and temporary password, or synchronize LDAP identity. A local user must choose a new password at first login after required MFA. Do not create global administrators merely to grant mailbox access: mailbox roles are separate. Create a departmental group, add members, open Permissions, choose a mailbox and effective rights (read, write, send, download, workflow, campaigns according to matrix). Use reusable role templates and verify operator visibility.

## Example organization

Accounting: controlled access to invoice PEC, grant read/download/workflow as needed. An authorized PEC Manager assigns messages. Users cannot see messages not assigned to their identity/group. A shared office with full access sees the authorized mailbox set. Test an account outside the group: known URLs or IDs must not bypass access.

Before retiring an identity, check assignments, drafts, rules, tokens and sessions. Use protected administrative operations and reassign as needed. Never edit ACLs or passwords directly in SQL.


## Users and groups (Enterprise)
Create local users with first/last name, username and valid email; optionally enter phone, mobile, tax code, birth date, address and custom fields. Set a temporary password: after required MFA, the user must replace it before accessing PEC. Admin resets behave the same. Configurable minimum policy; never reuse temporary passwords. Groups and membership allow reusable grants. Built-in and custom roles must be assigned to mailboxes; inspect effective read/write/manage/send or reply-only/download/claim rights. A role must not implicitly expand rights to other mailboxes.

## LDAP/LDAPS
In Administration > LDAP configuration, set primary/optional secondary host, validated TLS, least-privilege service bind, BaseDN, user/group filters and mappings (`sAMAccountName`, `cn`, `mail`, actual directory fields). Optional protected credential cache needs expiry and revocation. Start with a test OU, verify duplicates, disabled accounts, groups and ACL, then schedule sync. A successful bind does not prove filter correctness or user sign-in. Never downgrade TLS or grant excessive directory rights.

## MFA, passkeys and recovery
In personal Security enroll TOTP and/or passkey; admins require at least one strong factor, other users follow global/group/user policy. User > groups > global precedence, conflicting group requirements combine; admin obligations remain. Email code for eligible ordinary users does not satisfy mandatory strong factors. Configure system email before recovery; never share OTP/codes. LDAP passwords follow directory policy.

## Sensitive actions
Impersonate (read-only), password/MFA reset, disable and delete immediately request admin TOTP/passkey before presenting forms. Single-use proof bound to actor/session/action/target, max 90 s. Reopen the action if expired. Owner and self protected; admin retirement owner-only. Retirement retains UUID, audit and history, revokes sessions/tokens and removes active grants; new identities do not inherit history. Private binding remains reserved. Review reassignment and distinguish retirement from PEC deletion.

**0.8.0:** after saving LDAP configuration use Test LDAP connection; validates saved TLS and bind without sync or secret disclosure. It does not validate BaseDN, filters or mappings.


## Further reference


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

## Parameters — IdentityProfile

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `phone` | `str` | `''` | `max_length=64` | Optional telephone; minimize personal data. |
| `mobile` | `str` | `''` | `max_length=64` | Optional mobile number. |
| `fiscal_code` | `str` | `''` | `max_length=64` | Optional tax identifier, not a fiscal validation service. |
| `birth_date` | `date \| None` | `None` | — | Date of birth in ISO YYYY-MM-DD if available. |
| `address` | `str` | `''` | `max_length=500` | Optional profile address. |
| `custom` | `dict[str, str]` | `factory: dict` | `max_length=20` | Custom attributes dictionary; no secrets; keys and values constrained by validator. |

## Parameters — UserIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `private_mailbox_id` | `str \| None` | `None` | `max_length=36` | Unbound mailbox for private-mode user; do not share bindings. |
| `username` | `str` | `Required` | `min_length=2, max_length=120` | Account/login identifier; not necessarily email. |
| `email` | `EmailStr` | `Required` | — | Valid identity/contact email. |
| `first_name` | `str` | `Required` | `min_length=1, max_length=120` | Given name. |
| `last_name` | `str` | `Required` | `min_length=1, max_length=120` | Family name. |
| `password` | `str` | `Required` | `min_length=10, max_length=200` | Secret credential; new configuration requires valid value. Never log or export it. |
| `profile` | `IdentityProfile` | `factory: IdentityProfile` | — | Optional profile data, see IdentityProfile. |

## Parameters — UserUpdate

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `first_name` | `str \| None` | `None` | `max_length=120` | Given name. |
| `last_name` | `str \| None` | `None` | `max_length=120` | Family name. |
| `username` | `str \| None` | `None` | `min_length=2, max_length=120` | Account/login identifier; not necessarily email. |
| `email` | `EmailStr \| None` | `None` | — | Valid identity/contact email. |
| `role` | `Literal['admin', 'manager', 'operator', 'readonly'] \| None` | `None` | — | Global role, not mailbox role. Admin requires strong factor. |
| `active` | `bool \| None` | `None` | — | Active record state; deactivation is not deletion. |
| `mfa_required` | `bool \| None` | `None` | — | Legacy individual MFA requirement; respect effective strong-auth policy. |
| `profile` | `IdentityProfile \| None` | `None` | — | Optional profile data, see IdentityProfile. |

## Parameters — GrantIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_id` | `str` | `Required` | — | Stable target user ID, not username. |
| `can_read` | `bool` | `True` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool \| None` | `None` | — | Explicit bulk send right; requires send, not implied by presets. |
| `role_id` | `str \| None` | `None` | — | Mailbox-role template ID; changes propagate linked grants. |
| `can_download` | `bool \| None` | `None` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool \| None` | `None` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## Parameters — GroupCreate

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=160` | Display name in the relevant list. |

## Parameters — GroupUpdate

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=160` | Display name in the relevant list. |

## Parameters — MemberChange

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `user_id` | `str` | `Required` | — | Stable target user ID, not username. |

## Parameters — GroupGrant

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `can_read` | `bool` | `False` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool \| None` | `None` | — | Explicit bulk send right; requires send, not implied by presets. |
| `role_id` | `str \| None` | `None` | — | Mailbox-role template ID; changes propagate linked grants. |
| `can_download` | `bool \| None` | `None` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool \| None` | `None` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## Parameters — RoleIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `can_read` | `bool` | `False` | — | Mailbox read within assignment and global-role restrictions. |
| `can_send` | `bool` | `False` | — | Full send from mailbox; distinct from reply-only. |
| `can_manage` | `bool` | `False` | — | Mailbox/assignment management; implies read/send in mailbox roles. |
| `can_bulk_send` | `bool` | `False` | — | Explicit bulk send right; requires send, not implied by presets. |
| `can_download` | `bool` | `False` | — | EML/attachment download within ACL, requires read. |
| `can_workflow` | `bool` | `False` | — | State/label changes within ACL, requires read. |
| `can_reply_only` | `bool` | `False` | — | Reply only; requires read, incompatible with send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Claim unassigned mail within ACL; requires read. |

## Parameters — Choice

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `kind` | `Literal['ignore', 'user', 'group']` | `Required` | — | Reassignment kind proposed by retirement plan; use dialog values. |
| `target_id` | `str \| None` | `None` | — | Target resource/user ID; verify identity before sensitive action. |

## Parameters — RetireIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `fingerprint` | `str` | `Required` | `min_length=64, max_length=64` | Retirement plan fingerprint protects against concurrent changes; use current preview. |
| `choices` | `list[Choice]` | `Required` | `max_length=1000` | Reassignment choices for each affected mailbox; review consequences. |
| `confirmed` | `bool` | `False` | — | Explicit confirmation after reviewing impact; do not bypass. |

## Example grant design

Controlled `cases@example.invalid`; Processing group with read, download only if needed, reply and workflow; Managers group with management and required operational rights; read-only reviewer without download; outsider without grants. Design least-privilege roles and assign groups when possible, individual grants only for justified exceptions. In Users and groups check membership and source (local/LDAP); do not duplicate LDAP identity locally to bypass login. Create local user with protected temporary password, forced replacement after MFA. Sign in separately as test profiles and verify visibility before/after assignment, denial on direct ID, reply to original recipient, no forwarding for reply-only, state changes only with workflow and separate download. Check controlled Sent visibility too, not only Inbox.

Before removing grant/group inventory assigned cases, sends and drafts; communicate change and verify remaining access. Group removal can remove visibility but does not rewrite historical audit. Retirement differs from temporary disabling: use summary and replacement procedure, review counts/confirmation, preserve historical references. Sensitive admin actions require MFA proof before form; reopen if expired. Never edit user/grant tables directly.
