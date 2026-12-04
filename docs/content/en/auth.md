# MFA, passkeys and recovery

## Enrollment and policy

Administrators require at least one strong factor. For TOTP, use profile Security to enroll the QR/secret in an authenticator and confirm a valid code; never share it. For passkeys use WebAuthn over HTTPS and register a device while retaining recovery access. Do not change RP ID/origin without a plan.

In Administration define global/group/user requirements. Verify effective policy, not merely saved rule (user, group, global precedence; admin requirement always applies). Test a dedicated account before enforcing policy and retain administrative access. LDAP password login does not replace MFA.

Factor changes are serialized per user. After first enrollment, an older session without a verified strong factor must sign in again before changing MFA or passkeys. Enrollment of a genuinely missing required factor remains possible; TOTP confirmation invalidates other pending TOTP setup requests. Removal invalidates outstanding enrollment requests and rechecks the effective policy. No schema migration.

## Recovery and revocation

Local users may use configured, verified email recovery with a valid code and new password. For lost factors or admin reset, verify identity first. Never send passwords or OTPs in shared channels. Inspect and revoke compromised sessions, then reauthenticate. Do not disable MFA globally or edit hashes in the DB to recover access. See [troubleshooting](troubleshooting.md).

## Administrative actions and temporary passwords

Impersonation, password reset, MFA reset, disable and delete require immediate TOTP/passkey before the form. Proof is single-use and valid at most 90 seconds; reopen the action if expired. Local creation/reset requires applicable MFA then password replacement; restricted sessions cannot access PEC or use Remember me. Existing sessions and tokens are revoked on reset, and password change revokes other sessions. LDAP and bootstrap owner are unchanged by this policy.

## Parameters — PolicyIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `policy` | `PolicyName \| None` | `Required` | — | Strong-auth requirement optional/any/totp/passkey/both or inheritance where allowed; respect admin floor. |

## Operational references

[Password policy](password-policy.md) · [Session duration and Remember me](session-policy.md)

## Administrative-action acceptance matrix

Use a synthetic local non-admin account. From Users and groups start password reset, verify TOTP/passkey proof before form; cancel and ensure no mutation. Repeat with valid proof, complete reset and verify session revocation, new login, MFA if required and forced change. For MFA reset, disable, delete and impersonate similarly verify order and rejection of expired proof; for deletion use only test identity with no required data or stop before confirmation. Proof is specific to actor, session, action and target, not reusable for another user. Owner and actions against admins have additional restrictions. Never share codes/proofs or create server exceptions. Before global requirement change test user/group policies including conflicts and admin minimum. If factor lost, verify person's identity through organizational procedure and use authorized reset, not disable MFA for everyone.
