# Session duration and Remember me

Path: Administration → Session duration. Admin only. Absolute ordinary-session lifetime in minutes, not idle timeout. Backend default before saved policy 8 hours (480 minutes). Remembered session can last 30 days: assess shared-device risk.

1. Set Session duration according to policy (e.g. 480). Disable Remember me on shared workstations; if enabled, do not preselect without review.
2. Save. New ordinary TTL is prospective, not immediate revocation of every open session. Disabling Remember me revokes existing remembered sessions. Under Security → Active sessions, users review devices and revoke unrecognized sessions.
3. Open separate new session, verify option, expiry and revocation with test account. Do not edit DB timestamps. MFA still applies and sensitive admin actions need fresh proof regardless of TTL.

## Parameters — SessionPolicyIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `duration_minutes` | `int` | `Required` | `ge=1, le=MAX_MINUTES, strict=True` | Absolute ordinary-session expiry in minutes (1–43200); default from SESSION_HOURS before save. |
| `remember_enabled` | `bool` | `False` | — | Allow remembered session up to 30 days; disabling revokes existing remembered sessions. |
| `remember_default` | `bool` | `False` | — | Preselect Remember me only if enabled; consider shared devices. |

## Verify with two browsers

With test user open two separate sessions. Record displayed creation/expiry times in Security, enable Remember me only when intended and verify actual duration through a new login. Do not assume policy changes rewrite all existing sessions: inspect real expiries and use explicit revocation when needed. Terminate other session and verify an authenticated request from second browser is denied, while current session remains usable. Do not copy cookies/tokens between browsers. After password reset or retirement check revocation and new MFA flow. For incidents retain authorized IDs, timestamps and IP only, not cookies.
