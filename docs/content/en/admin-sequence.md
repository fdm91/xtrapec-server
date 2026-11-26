# Initial administrator configuration

## First session

Open private HTTPS, use bootstrap on new database only, enroll TOTP or passkey. Verify second factor or authorized recovery path and separate session before closing first. Choose Private/Enterprise (permanent). Do not enable LDAP before local owner works. Remove bootstrap env after verification without changing key/DB; plan recreation only after saving YAML and verifying account.

## Configuration order (Administration)

| Order | Section | Recommended initial value | Verify |
|---|---|---|---|
| 1 | [Password policy](password-policy.md) | Adequate minimum (e.g. 16), compatible complexity | Create/reset test account and required change |
| 2 | [Session duration](session-policy.md) | 480 min or organizational policy, Remember off | Login and revoke session |
| 3 | [Strong auth](auth.md) | Enroll factors before enforcement | Owner/operator separate sessions |
| 4 | [Client IP](proxy-trust.md) | peer until proxy chain verified | Real IP and spoof test |
| 5 | [Logs and syslog](logging-settings.md) | retention 0 until approved, TLS | Synthetic event at collector |
| 6 | [SMTP and notifications](system-mail.md) | Disabled until provider tested | Single system email |
| 7 | [LDAP](ldap.md) | Enterprise only, test scope, cache and disable missing off | Manual sync and login |
| 8 | [Users and groups](identity.md) | Non-admin accounts, mailbox roles | Allow/deny tests |
| 9 | [Mailboxes](mailboxes.md) | One test mailbox, worker off | IMAP/SMTP TLS and history |
| 10 | [Composition rights](composition.md) | Bcc policy, signatures as needed | Preview and test send |
| 11 | [Rules and labels](workflow.md) | Inactive/test scope before application | Results and audit |
| 12 | [Bulk sends](bulk-settings.md) | Disabled initially | Synthetic campaign and quota |
| 13 | [Web Push](push-settings.md) | Off until policy and HTTPS approved | Browser consent and revoke |
| 14 | [Sender reputation](reputation.md) | Disabled until lists validated | Allow/block dry run |
| 15 | [Backup](backup.md) | Separate key, verified remote, restore off | Clone restore |
| 16 | [Theme/logo](branding.md) | xtrapec preset, system theme | Contrast and separate session |
| 17 | [Monitoring and quota](monitoring.md) | Worker only after smoke | Heartbeat, queues and space |

Available sections depend on mode, role and feature. Functional switches do not replace infrastructure prerequisites. Save at end of section and read effective value; tests do not save and saves do not certify provider. If policy locks out owner, never disable MFA via SQL; use approved recovery and audit.

## Acceptance with separate profiles

Create synthetic Admin, Manager, Operator and reader; grant group and controlled mailbox, one unassigned and one assigned message. Verify ungranted reader cannot read/download even with known ID. Test send, reply-only, claim and manage rights. Check session/right revocation after group change. Private: test one user per mailbox and global owner. Record results without secrets or real PEC data. Then [production acceptance](production-checklist.md).

## Local configuration worksheet

For each section record owner, current non-secret value, rationale, proposed change, verification and rollback criterion. Example: LDAP restricted to test OU, manual sync, cache 0 and disable-missing off; test bind, import two identities, membership, login and access to one mailbox, then schedule. If import returns unexpected population, stop and fix filter rather than enable automatic disabling. For MFA retain at least one owner session and working factor. Use separate system-mail and PEC provider accounts and individual tests; do not enable campaigns just to test SMTP. On error restore only the verified setting and record result: committed operations such as sends or assignment changes are not undone by toggles.

## Minimum-role acceptance

Define test admin, manager, send operator, reply-only operator, reader without download and outsider. Use two mailboxes/two groups, one total and one controlled. First verify allowed access, then denial on ID, exports and mutations, then revoke group/session and repeat. In Personal use owner and accounts associated according to mode limits, not Business groups. Verify notifications do not override ACL and enforced signatures cannot be bypassed by personal defaults.
