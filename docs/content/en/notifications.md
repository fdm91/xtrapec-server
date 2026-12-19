# Notifications, SMTP and Graph

**XtraPEC 1.0.0:** native Android push is unavailable. Do not install or configure a gateway; the central relay is not contacted. Optional self-hosted configuration is planned for 1.1.0. Browser Web Push, in-app notifications, email and passkeys do not depend on this channel. References to contract 2 and the 0.8.3 candidates below are historical, not activation instructions for 1.0.0.

## Configure system notifications

In Administration enable the intended channel, distinct from the mailbox PEC SMTP. Set authorized sender, provider, TLS, host/port and credentials or tenant/client/secret according to supported integration. For Microsoft 365 use a dedicated app, least privilege and sender authorization; avoid tenant-wide mailbox access. Check secret/certificate expiry and rotate with approved procedure. Send a test to a controlled recipient and check queue, logs and delivery. Save after verification. Do not use PEC SMTP for ordinary alerts.

## Preferences and push

Users enable/disable allowed categories and per-mailbox notifications. Global settings take precedence. Web Push requires HTTPS, browser support and device consent; enable in profile and test with browser open/closed according to platform. Controlled mail notifications go only to authorized assignees; mailbox errors must remain restricted. Removing notifications does not delete PEC, audit or queued work. For failures check preferences, worker, channel, authorization, browser and queue before retrying.


## System email
In Administration set SMTP with TLS/STARTTLS, authorized Exchange SMTP relay or Microsoft Graph with tenant/client ID, secret and sender mailbox. Graph uses client credentials/application sending: restrict the application to the sender with Exchange Application RBAC, verify no unnecessary tenant-wide grant. HTTP 202 does not prove delivery. Test with a test address. System email is not PEC SMTP. Account recovery uses an independent security channel.

## Push and in-app
Enable Web Push with administrative contact; protect VAPID key. On HTTPS browser grant consent and register device in Preferences. Support depends on browser/OS; session expiration or revocation may require registration again. Per-mailbox matrix: Email and Notifications for new PEC, assignments, sync errors, quota. Notifications joins in-app/push with separate browser consent. Global disable can reset child preferences. Quota/sync email restricted to authorized admins/managers. Generic technical alerts, no subject/sender on lock screen. Monitor queue and provider; delivery is not guaranteed.

## External logs and updates
Optional syslog with TLS transport and read-only CA where required. Restrict access to logs and configure explicit retention; external logs are not PEC archive backup. Optional host storage collector with limited snapshot, never mount Docker socket into the app; validate permissions. Update checks are not installation: see [upgrade](upgrade.md).


## Further reference


## System email: SMTP, Exchange and Graph
SMTP retains its behavior. Exchange uses an authorized SMTP TLS/STARTTLS relay, not EWS or deprecated Exchange Online Basic authentication. For Microsoft 365 select Graph, enter Entra tenant ID, client ID, secret and sender mailbox. Use a dedicated app with narrowly scoped application send permission; coordinate Exchange Application RBAC and avoid unnecessary tenant-wide grants. Secret encrypted and not returned. Fixed HTTPS client-credentials token endpoint and `POST /v1.0/users/{sender}/sendMail`; HTTP 202 is request acceptance, not delivery. Use the admin test button before enabling notifications. PEC SMTP is unchanged. Microsoft references: https://learn.microsoft.com/graph/api/user-sendmail and https://learn.microsoft.com/exchange/permissions-exo/application-rbac. Real tenant/provider validation pending.

## Web Push
Admin enables and supplies an email contact; VAPID key generated and encrypted. Operators explicitly consent in Preferences > Notifications and register a browser/device. Requires HTTPS, active service worker, supported browser/OS. Subscription tied to session; renew after expiration/logout when necessary. Five devices per user; disabling centrally revokes subscriptions. Exact allowlisted FCM/Mozilla/Apple HTTPS endpoints, no redirects. Generic push payloads carry only locale, not sender, subject, mailbox or identifiers. Eligible categories include new mail, assignments, synchronization errors and quota; authorized administrators may also receive platform alerts. Durable queue rechecks session, MFA policy, ACL and assignment; five-minute queue expiration, provider TTL 60 seconds, no automatic replay. No offline mail caching/queue. Actual device/provider testing pending.

## Operational references

[SMTP, Exchange and Microsoft Graph](system-mail.md) · [Web Push and browser permissions](push-settings.md) · [User and mailbox notification preferences](preferences-reference.md)

## Separate event, authorization and channel

First prove event is generated for an authorized recipient: controlled PEC requires assignments/grants; sync/quota error requires effective rights. Then inspect global channel, user settings, individual mailbox and browser consent. If in-app exists but email does not, problem lies in email path (provider, queue, settings), not necessarily PEC sync; for missing push check subscription/origin. Use test account and one event per test; do not disable security or repeatedly send PEC. Record outcome and saved preferences. Operator panel and devices are covered in [notification manual](operator-notifications.md).


## Android 0.8.3

Native 0.8.3 push is separate from Web Push/VAPID with no installation-wide Android admin toggle; user preferences, ACL and Android consent apply. New PEC, assignments, sync errors and quotas use a PG per-device/session outbox, recheck and TTL; no PEC data leaves for the gateway. Delivery requires verified gateway and contract-2 APK. See [0.8.3 notes](release-notes.md).


## Pre-stable review: push delivery

Pre-stable push hardening: Web Push and Android share the current workspace session policy (including password change, remembered-session policy, impersonation and retirement). Web Push claims one bounded job at a time with PostgreSQL row locking and rechecks authorization, visibility and expiry after the committed claim, releasing the transaction before delivery. A generic signal already in flight cannot be recalled. Malformed or interrupted gateway responses are treated as unavailable/unknown, without replay. Real provider tests remain required.


## Pre-stable concurrency review

Further pre-stable concurrency review: Web Push registration is serialized against central configuration and competing registrations; replacement of a session/key binding discards pending/attempting old work. LDAP reconciles only a current configuration and sync snapshot under a row lock; a newer sync or configuration change invalidates older remote results. A post-commit SMTP or database failure returns the durable attempt identifier and uncertainty, never automatic retry; confirmed evidence is preserved, and status persistence is best effort if the database is unavailable.


### New PEC notification text

New PEC emails include the sender address and subject (preferring the embedded original PEC headers when available): **Xtrapec - New PEC from sender@pec.it** and **Hello, you received a new PEC from sender@pec.it with the subject "PEC subject"**. The recipient's current locale is used. When the original is unavailable, stored transport headers are used; missing values have explicit fallback copy, control characters are removed and lengths bounded. Text is rendered at delivery after current ACL, recipient and email preference checks. No PEC message body or attachment is included. Disable new-mail email notifications in preferences to prevent sending these metadata. Delivered email cannot be recalled.

Firebase contract 2 remains a generic wakeup. Authenticated `GET /api/v1/mobile/notification-previews` returns `{"items":[{"id":"…","title":"…","body":"…"}]}` (up to 10 recent unread new-mail events for the current session's registered device, still authorized, within five minutes, attempting/accepted jobs). Response `Cache-Control: private, no-store`; no gateway call, delivery or read-state change. Unauthorized sessions/devices receive no metadata; an absent/expired device or no eligible event returns an empty list. The client must deduplicate by id, retain secret lock-screen visibility and fall back to generic copy when secure retrieval is unavailable. Beta.12 does not yet consume this endpoint: Android/FCM integration and real-device acceptance are pending. Gateway contract, schema 037 and existing preferences are unchanged. Restore previous candidate code via the rollback procedure to revert email rendering; no data migration is required.

When platform email is disabled, new email notifications are not queued. On disabling or re-enabling a disabled service, pending obsolete emails are suppressed without replay. In-app and browser push notifications are independent.
