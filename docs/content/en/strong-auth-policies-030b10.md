> **Beta.11 change:** administrators always require at least one strong factor and now have a read-only indicator rather than an editable selector. Policies for others are still configurable.

# MFA and passkey enforcement policies — beta.10

**Implemented in development source, not yet validated against real HTTPS browser/WebAuthn and LDAP systems.** Administrators can configure global, per-user, and per-group policies in **Strong authentication policies**.

Modes are `optional` (optional for non-admins, but at least one strong factor remains mandatory for admins), `any` (TOTP **or** passkey), `totp`, `passkey`, and `both` (two independent authentications in the same login). The global, user and active group requirements are cumulative: a weaker policy never overrides a stronger one. The backend enforces them for each authenticated request.

If required credentials have not been enrolled, users get a **restricted factor-enrolment** session and cannot access PEC data until setup is complete. TOTP setup requires the current password, including verified LDAP bind for LDAP users. When both methods are required, completing one challenge triggers a new, separate one. Existing sessions may be forced to log in again after policy changes. Removing the last required factor is blocked.

Safety: a policy change that would leave all administrators unable to satisfy strong authentication is rejected. Enrol and verify the required methods on a second administrator first. WebAuthn requires a correctly configured HTTPS origin and relying-party ID; insecure remote HTTP is not supported. Changes are audited.

Admin API: `GET/PUT /api/v1/auth/policies`; `PUT /api/v1/auth/policies/users/{id}`; `PUT /api/v1/auth/policies/groups/{id}`. Send one mode in `{"policy":"both"}` etc. Session/CSRF and admin authorization are mandatory. Live provider and browser E2E verification remains outstanding.
