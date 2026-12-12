# LDAP and LDAPS directory

## Configure the directory

In Administration → LDAP configuration prepare host/port, TLS/LDAPS with trusted CA, least-privileged bind account, user/group BaseDNs, filters, attribute mapping and schedule. Verify unique login and email. In Active Directory typical attributes are `sAMAccountName`, `givenName`, `sn`, `mail`, if populated. Example BaseDN `OU=People,DC=example,DC=invalid`; example filter `(&(objectCategory=person)(objectClass=user))`, narrow and adapt. Escape DN/filter values appropriately.

Never use Domain Admin. Test connectivity and certificate, save, run a manual sync on a test scope and compare users, groups and memberships. Test login, disabled identities, nested groups and membership removal in your environment. Bind success does not prove mapping. Configure failover only for equivalent servers with valid certificates. Credential cache is optional, does not replace strong authentication and must not hide explicit rejection. Never disable certificate verification.

## New in 0.8.0: LDAP test

Save configuration first. Test LDAP connection binds using saved settings without synchronizing. The result is generic and audited; validate BaseDNs, filters, attributes and memberships with a test sync and actual login.

## Further reference


## Primary and secondary LDAP
In Administration → LDAP configuration, enter the primary DNS hostname or IP, e.g. `dc01.example.org`, and optionally `dc02.example.org` as secondary. Do not include `ldap://`, `ldaps://`, port or path in the host field; separate transport/port fields select LDAPS 636 or StartTLS 389. Both endpoints must serve the same directory with shared credentials, search scope and transport, with valid certificates for their names. Keep DNS names where required by TLS validation. Fallback is restricted to initial TCP unreachability; rejected binds and TLS failures do not trigger fallback. Login and synchronization use the same selector. Offline cache is considered only if already enabled/permitted and every configured endpoint is unreachable. It is not enabled automatically. Test login, sync, certificates and failover on a test directory.


## Parameter reference

| Field | Default / meaning |
|---|---|
| Host / secondary host | distinct hostnames without scheme/port |
| Transport / port | LDAPS / 636; STARTTLS if configured |
| Bind DN | service account with limited search access |
| Users BaseDN / Groups BaseDN | distinct required scopes |
| User/group scope | `base`, `level`, `subtree` (default subtree) |
| User filter | `(objectClass=user)`; narrow for actual directory |
| Group filter | `(objectClass=group)` |
| Username / first / last / email | `sAMAccountName`, `givenName`, `sn`, `mail` |
| Group name / membership | `cn`, `member` |
| Sync interval | 0 manual, up to 10080 minutes |
| Nested groups | false; verify expansion on real directory |
| Disable missing users | false; enable after scope/count checks |
| Minimum sync users | 1, up to 20000 |
| Maximum deletion percent | default 20%, 0–100; protects wrong scope |
| Cache hours | 0, max 24, subject to security restrictions |
| Profile mapping | max 25 entries; custom/profile fields; sensitive attributes rejected |

Do not change BaseDN, filters and disable-missing simultaneously: first compare counts with directory. Set sensible thresholds and retain test evidence. Bind password is not returned by APIs.

## Parameters — DirectorySettings

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `host` | `str` | `Required` | `min_length=1, max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `secondary_host` | `str \| None` | `None` | `max_length=253` | Alternate LDAP host of same directory; failover only on initial TCP unavailability. |
| `port` | `int` | `636` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `transport` | `str` | `'ldaps'` | `pattern='^(ldaps\|starttls)$'` | ldaps implicit TLS or starttls; no cleartext LDAP. |
| `bind_dn` | `str` | `Required` | `min_length=1, max_length=1000` | LDAP service account DN, read-only; no admin privileges. |
| `bind_password` | `str \| None` | `None` | `max_length=1000` | Bind secret; omission on update preserves stored value; do not use empty string. |
| `users_base_dn` | `str` | `Required` | `min_length=1, max_length=1000` | User-search base DN; restrict to authorized OU. |
| `groups_base_dn` | `str` | `Required` | `min_length=1, max_length=1000` | Group-search base DN; separate from user scope. |
| `users_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | base=object only, level=direct children, subtree=entire user subtree. |
| `groups_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | Group search scope base/level/subtree; do not broaden without review. |
| `user_filter` | `str` | `'(objectClass=user)'` | `max_length=1500` | RFC4515 LDAP user filter; restrict to authorized people. |
| `group_filter` | `str` | `'(objectClass=group)'` | `max_length=1500` | LDAP group filter; restrict to relevant groups. |
| `username_attribute` | `str` | `'sAMAccountName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Unique login attribute, default sAMAccountName; plan changes after import. |
| `first_name_attribute` | `str` | `'givenName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | LDAP given-name attribute, default givenName. |
| `last_name_attribute` | `str` | `'sn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | LDAP family-name attribute, default sn. |
| `email_attribute` | `str` | `'mail'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Email attribute, default mail; ensure valid unique value. |
| `group_name_attribute` | `str` | `'cn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Group name attribute, default cn. |
| `group_member_attribute` | `str` | `'member'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Group membership attribute, default member; verify DNs and structure. |
| `sync_interval_minutes` | `int` | `0` | `ge=0, le=10080` | Minutes between syncs, 0 manual; enable after bounded-scope test. |
| `nested_groups_enabled` | `bool` | `False` | — | Expand nested memberships; check cycles and effective scope. |
| `disable_missing_users` | `bool` | `False` | — | Disable missing users if safeguards allow; keep false for first test. |
| `min_sync_users` | `int` | `1` | `ge=1, le=20000` | Minimum acceptable user count for sync safeguards; calibrate to scope. |
| `max_deletion_percent` | `int` | `20` | `ge=0, le=100` | Missing-user percentage safeguard before blocking, not direct deletion. |
| `cache_hours` | `int` | `0` | `ge=0, le=24` | Offline LDAP cache lifetime 0–24 h; 0 off, eligible strong-auth users only. |
| `profile_attribute_mapping` | `dict[str, str]` | `factory: dict` | `max_length=25` | Map profile/custom fields to non-sensitive LDAP attributes, max 25. |

## Scoped Active Directory example

Synthetic values to replace with directory-approved ones: host `dc1.example.invalid`, optional secondary `dc2.example.invalid`, LDAPS 636, Bind DN `CN=svc-xtrapec,OU=Service Accounts,DC=example,DC=invalid`, users BaseDN `OU=PEC-Test,DC=example,DC=invalid`, groups BaseDN `OU=PEC-Groups,DC=example,DC=invalid`, subtree scope. Bind account needs limited read, not Domain Admin. Example user filter `(&(objectClass=user)(objectCategory=person))`, group `(objectClass=group)`. Validate filters with authorized directory tools before import and restrict OUs; do not indiscriminately import service/admin accounts.

Map `sAMAccountName`, `givenName`, `sn`, `mail`, group `cn` and membership `member`; choose others only when present and unique. Optional profile: `telephoneNumber` for phone, `mobile` for mobile, address if needed; never map passwords, keys, LAPS attributes or secrets. Configure manual sync (0), cache 0, nested groups off unless needed, disable missing false. Set min_sync_users and max_deletion_percent based on real population: these protect against anomalous imports, not authorize deletion. Save, verify bind and manual sync; inspect users, groups, login and actual grants with two identities. Importing a user does not automatically grant PEC access. After stable baseline configure interval and only after verification consider disable missing. Test primary connectivity loss in lab for failover; do not assume invalid credentials or application errors trigger it. Configuration change can invalidate LDAP cache: retain working local owner.

## LDAP connection test in 0.8.0

Save configuration and credentials first. The LDAP connection test uses saved settings, performs verified-TLS bind and returns a generic result. It does not synchronize, test BaseDN/filters or user passwords, or expose bind secret. Then separately verify synchronization and test-identity login. If test fails do not blindly change filters: first check DNS, port, TLS, CA and bind.


## Synchronization completeness

Synchronization requires a complete successful LDAP paged search with a paging control on every page. Referrals, incomplete results, duplicate DNs and missing paging controls block reconciliation without applying changes. Automatic referrals are disabled for bind and search: credentials are never forwarded to unconfigured hosts. If the directory returns references to other naming contexts, narrow the BaseDNs and filters to a scope served by the configured primary/secondary. Verify paging and large groups against a test directory.


## Pre-stable concurrency review

Further pre-stable concurrency review: Web Push registration is serialized against central configuration and competing registrations; replacement of a session/key binding discards pending/attempting old work. LDAP reconciles only a current configuration and sync snapshot under a row lock; a newer sync or configuration change invalidates older remote results. A post-commit SMTP or database failure returns the durable attempt identifier and uncertainty, never automatic retry; confirmed evidence is preserved, and status persistence is best effort if the database is unavailable.
