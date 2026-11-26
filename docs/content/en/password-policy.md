# Password policy

Path: Administration → Password policy. Admin only. Applies to local account creation, change and reset, not LDAP passwords or existing passwords. Schema minima are not security recommendations.

1. Verify owner access and factors before changes. Set minimum length and uppercase, lowercase, digit, special character counts. Conservative example: 16,1,1,1,1; use unique random passwords and password manager. Max total length 200, required count sum cannot exceed it.
2. Save. Create test user with valid temporary password; transfer through secure channel, not plaintext email. Verify weak password rejection and mandatory change after login/MFA before PEC access.
3. Reset password: admin completes fresh strong verification before form; single-use proof expires in 90 s. Temporary password revokes sessions and requires change. Never restore hashes via SQL. LDAP changes in directory under domain policy.
4. If save fails, correct impossible constraints; if account cannot access, use authorized recovery. Do not weaken policy merely to avoid errors. Check change audit and test user.

## Parameters — Policy

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `min_length` | `int` | `10` | `ge=10, le=200, strict=True` | Minimum new local-password length; does not change existing passwords or LDAP. |
| `uppercase` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum uppercase characters in new passwords. |
| `lowercase` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum lowercase characters in new passwords. |
| `digits` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum digits in new passwords. |
| `special` | `int` | `1` | `ge=1, le=50, strict=True` | Minimum printable non-space special characters in new passwords. |

## Test policy before general rollout

Use a synthetic local account to verify creation, reset and change. Try a value below minimum and one missing a required class; both should fail according to policy. Then use a compliant value and verify forced temporary-password replacement, reuse rejection and PEC access only afterward. Do not log test passwords. Check LDAP accounts remain directory-controlled. Longer password does not replace MFA; do not reduce requirements to bypass bootstrap issues. Retain owner access, record previous setting and minimal change; correct via authorized GUI and retest, never edit DB hashes.
