# Account access and security

Audience: all users. Prerequisites: the HTTPS URL provided by your administrator, an active account, a second factor if required and a trusted device. You do not need the PEC mailbox password.

## First sign-in

1. Open the installation domain in your browser. Check the hostname and certificate; do not proceed through a certificate warning.
2. Enter your account username and password, not the PEC provider credentials. For LDAP, use the identifier configured by your organization. LDAP passwords belong to the directory and cannot be changed as local account passwords.
3. If a second factor is required, verify using your current TOTP code or passkey. If enrollment is required, follow the setup screen. Never send QR codes, secrets, screenshots or one-time codes to someone offering support.
4. If the administrator set a temporary password, the password-change screen is mandatory after MFA. Choose a different password meeting the displayed requirements. PEC workspace and API access are blocked until the change is complete. If the policy cannot be satisfied, contact the administrator without disclosing your chosen password.
5. Select your language and theme in Preferences and open Overview. If a mailbox is missing, request a grant review instead of trying another account.

## Account protection

In **Security**, review account protection, multifactor authentication and active sessions. For a local password, use the password-change feature when available and provide the current value as requested. A password manager can generate a unique value satisfying the policy. If a specific factor is required, do not remove the last required factor; the server makes the final decision. Owners/administrators must always use at least one strong factor; other identities can be subject to global, individual and group policies.

### Enroll TOTP

Open the factors section, begin enrollment and scan the QR code with your device's authenticator. Enter a code from the app to complete enrollment. Scanning a QR without confirmation does not activate a factor. Check device time if codes are rejected; do not try repeated codes. Store any recovery material only in a secure personal store, if the actual flow provides it.

### Enroll and use a passkey

Use the real HTTPS origin for which WebAuthn is configured. Start creation in Security and follow the browser/OS prompt for your device or security key. Local identification (PIN or biometrics, where provided) is handled by the browser, not the XtraPEC password field. Verify that the factor appears registered. A simulated passkey in a demo is not a real WebAuthn credential. Changing domains or devices may require another authorized factor; never bypass browser checks.

## Sessions and devices

In Security > Active sessions, identify the reported browser, observed IP address, sign-in time, expiry and current session. An IP address can belong to a proxy; the same IP alone does not establish the same device. Terminate an unrecognized session or all other sessions when available; the server revokes access at the next request. Alert the administrator if compromise is suspected and change a local password according to policy. Do not select Remember me on public PCs: it extends the session according to policy without storing the password or removing MFA. Sign out rather than merely closing the tab.

## Sign-in problems

| Symptom | Operational check |
|---|---|
| Credentials rejected | Account name, domain, keyboard, identity status; for LDAP contact the directory administrator. |
| Incorrect TOTP | Automatic device time, correct account and unexpired code; stop repeated attempts. |
| Passkey unavailable | Original HTTPS origin, supported browser/device, another permitted factor. |
| Password change required | Complete it before opening PEC; the temporary value cannot be reused as the new password. |
| Password recovery | Use the official flow if configured or contact the administrator; a generic response does not prove recovery email was delivered. |
| Session expires while working | Sign in again; check the draft and Sent before repeating any action. |

For administrative constraints see [MFA and recovery](auth.md), [password policy](password-policy.md) and [sessions](session-policy.md).
