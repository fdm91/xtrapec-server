# Administration

## Recommended configuration order

1. Verify mode, version, schema and service status. Never configure real users/mailboxes on a non-anonymized test copy.
2. Define global security, strong authentication and session duration; prepare a second administrative recovery method.
3. Create mailboxes, test IMAP/SMTP and choose historical state. Configure groups and mailbox roles before assignment.
4. Set directory, notifications, quotas, signatures, branding and rules as needed. Infrastructure parameters remain in Compose.
5. Enable a test mailbox, verify non-admin profiles, audit and backups.

## Where to configure settings

| Area | Tasks |
|---|---|
| PEC mailboxes | Credentials, tests, status, folders, archive |
| Users and groups | Local/directory identity, grants, mailbox roles |
| Administration | LDAP, system SMTP, sessions, security, campaigns, backup, monitoring, audit |
| Labels and rules | Mailbox automation and assignment |
| Preferences | Personal options, language, theme, notifications, allowed signatures |

Save within each section; a test need not save and a save need not test the provider. After sensitive changes check audit and a test account. See [mailboxes](mailboxes.md), [identity](identity.md), [authentication](auth.md) and [monitoring](monitoring.md).


## Mode and onboarding
Enterprise: local or LDAP users, groups, roles, per-mailbox grants and shared/controlled workflow. Private: local identities only, global owner and operators each bound to one free mailbox; LDAP, groups, custom roles, assignment, impersonation, tokens and campaigns are unavailable. The owner can administer all mailboxes: not privacy from the administrator or server. The decision is permanent; never delete volumes to change it.

## PEC mailboxes
1. Open **Mailboxes**, add one and configure name, address, provider IMAP/SMTP hosts and ports, TLS and credentials. Require valid certificates. Provider ports and app-password requirements differ.
2. Configure primary and additional/Sent folders, optional separate archive, historical import policy: all handled, through an inclusive date, or none. Review quota and first sync before enabling more accounts. History boundary uses UIDVALIDITY/UIDNEXT and INTERNALDATE, not the displayed body date.
3. In Enterprise choose total access (all authorized users) or controlled access (assignments subject to ACL), then configure individual/group grants. Use least privilege and test accounts.
4. Edit/rename without deleting history. Suspend sync for maintenance; hide from personal overview is a preference, not access revocation or IMAP stop. Deactivation and permanent deletion differ: review dependencies, retention, backups and obligations first. Never delete archives through SQL.

## Administrative settings
Review appearance/theme/logo, composition rights, MFA/password/session policies, notifications, syslog, audit, integrations, updates and backups. Save explicitly at section bottom. Verify effective settings as non-admin users. Enabling a feature does not prove live provider acceptance.

## Monitoring
Inspect service health, quota, sync errors, heartbeat, storage space and last backup. Presence reflects sessions/heartbeat rather than real-time connection tracking. Errors and quota are permission scoped. First-sync report covers the primary folder only, not every archive. See [troubleshooting](troubleshooting.md).

## Operational references

[Initial administrator configuration](admin-sequence.md) · [Administrative controls and field index](parameter-index.md)

## Manage changes without interrupting service

Classify change first. Personal preference (theme/language) needs no redeploy. Persistent setting (LDAP, alerts, roles) needs save, readback and separate-account test; do not change multiple authentication policies simultaneously. Infrastructure change (DB, volume, key, image) requires window, preflight, backup and rollback plan. Do not hide a mailbox that should be disabled: hiding does not revoke access; pausing sync retains history. Permanent deletion is distinct and requires preservation, backup and authorization review.

Before controlled-mailbox change record relevant assignment/grant summary privately without PEC bodies. Define allowed and denied accounts and verify both after saving. For LDAP check BaseDN, membership and login without disabling missing during first test. For backup test restore before schedule. For system mail and alerts test channel/event without repeated real sends. On errors inspect [monitoring](monitoring.md) and [troubleshooting](troubleshooting.md); do not reset or delete broadly to remove one anomaly.
