# SMTP, Exchange and Microsoft Graph

Path: Administration → SMTP and notifications. Admin only. This channel sends system email (notifications/recovery), not mailbox PEC. Do not reuse PEC sender credentials unless explicitly authorized.

## Select transport

| Provider | Required fields | Check before saving |
|---|---|---|
| SMTP | host, port, security, username/password if authenticated, from | Valid TLS, authorized sender |
| Exchange | host, port, security, relay credentials | No open relay, ACL and sender |
| Graph | tenant ID, client ID, client secret, from | Entra app Mail.Send application permission, admin consent and tenant mailbox restriction |
| EXO OAuth | tenant ID, client ID, client secret, from; SMTP parameters per implementation | Verify app SMTP OAuth and authorized mailbox |

Microsoft requirements depend on tenant configuration; see [Graph sendMail](https://learn.microsoft.com/graph/api/user-sendmail) and [OAuth SMTP](https://learn.microsoft.com/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth). Never grant all-mailbox access without review. App credentials are not user passwords. Backend distinguishes `smtp`, `exchange`, `graph`, `exo_oauth`; selector presence does not prove tenant availability.

## Authorized SMTP example

- Host `smtp.example.invalid`, port `587`, STARTTLS; use real provider settings.
- Username `notifications@example.invalid`, service-generated password (not here); from `notifications@example.invalid`.
- Enable service and required event classes only (new PEC, sync errors, quotas). Example quota 90%. Save, then Test email to controlled administrative address. Do not repeat uncertain tests; inspect provider, queue and audit.

## Microsoft 365 example

1. Register dedicated Entra app, record tenant/client UUID, credential and expiry, grant only necessary permission and restrict to system mailbox with appropriate tenant control. Verify sender mailbox exists and is authorized. Never disclose secret/token.
2. Select Graph if tenant authorizes Graph sendMail; for SMTP OAuth use specific provider only after checking permissions, service principal and mailbox. Enter tenant/client/secret and sender. Do not add arbitrary user credentials to Graph flow.
3. Save and Test email once; verify provider event and received message. For 401/403 check tenant, expiry, consent/permission and restriction; do not blindly broaden permissions. Graph HTTP 202 does not prove delivery.

## Preferences, errors and rotation

Global switches enable event classes, user/mailbox preferences and ACL narrow recipients. Quota/sync errors must not reach unauthorized users. Worker processes queue, not browser. Unknown is uncertain outcome: never reset to pending; reconcile with provider. For rotation prepare new credential, save and verify single test, then revoke old when safe. Omitted password/secret on update preserves stored value according to API; blank is not reset. System email does not prove PEC delivery or replace mandatory MFA.

## Parameters — MailSettingsIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `provider` | `Literal['smtp', 'exchange', 'graph', 'exo_oauth']` | `'smtp'` | — | System mail provider type: smtp/exchange/graph/exo_oauth. |
| `graph_tenant` | `str` | `''` | `max_length=36` | Authorized Entra tenant UUID for Graph/EXO OAuth. |
| `graph_client` | `str` | `''` | `max_length=36` | Registered tenant application UUID. |
| `graph_secret` | `str \| None` | `None` | `max_length=500` | Application client secret; store and rotate securely; never expose. |
| `host` | `str` | `''` | `max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `port` | `int` | `465` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `security` | `str` | `'ssl'` | `pattern='^(ssl\|starttls)$'` | Implicit ssl TLS or STARTTLS; use actual port. |
| `username` | `str` | `''` | `max_length=254` | Account/login identifier; not necessarily email. |
| `password` | `str \| None` | `None` | `max_length=500` | Secret credential; new configuration requires valid value. Never log or export it. |
| `from_address` | `str` | `''` | `max_length=254` | Provider-authorized system sender; not operator PEC sender. |
| `send_new_mail` | `bool` | `False` | — | Enable email for new PEC event subject to preferences/ACL. |
| `send_sync_errors` | `bool` | `False` | — | Enable sync-error email to authorized recipients. |
| `send_quota_alerts` | `bool` | `False` | — | Enable quota emails at configured threshold for authorized users. |
| `quota_threshold_percent` | `int` | `90` | `ge=50, le=99` | Quota threshold percent 50–99; not host storage usage. |

## Choose and verify system-mail transport

System mail serves notifications, recovery and alerts: it is not certified transmission from a PEC mailbox. For SMTP use dedicated account, service host/port, proper TLS mode, username/password or intended credential; for Exchange/Graph use authentication configuration of actual available variant. For Graph prepare tenant, application and send permissions scoped to authorized sender, verify consent and token flow; do not grant unnecessary global access. Keep credentials only in protected system. Configure From matching provider rights, controlled test address and initially limited notification categories. Save and send one test email; check actual delivery and sanitized logs. Positive test response does not prove password recovery, notification policy and ACL: test separate scenarios with synthetic users. For system-mail outbox unknown do not relabel as delivered or return to pending; investigate error class and provider. Provider changes may require review of already prepared queues and sender permissions.
