# Mobile, PWA and preferences

**XtraPEC 1.0.0:** native Android push is unavailable. Do not install or configure a gateway; the central relay is not contacted. Optional self-hosted configuration is planned for 1.1.0. Browser Web Push, in-app notifications, email and passkeys do not depend on this channel. References to contract 2 and the 0.8.3 candidates below are historical, not activation instructions for 1.0.0.

## Use on phones and tablets

Open HTTPS origin in the browser and sign in normally. If PWA installation is offered, install/add to Home; do not download third-party APKs. PWA does not mean the complete PEC archive is offline. After updates reopen if frontend appears stale; do not clear local data before checking drafts. In Preferences choose language, theme, notifications and allowed personal options. Enable push only on trusted devices, check disabled/revoked notifications and lock screen. Avoid Remember me on shared devices and log out.

## Further reference


At up to 768 CSS px every data list uses responsive record cards. Sender, subject, status, date, labels and actions stay together; administrative, audit, contacts, draft and campaign tables use the same structure. Desktop retains tables. Search, refresh and New PEC stay visible; open **Filters** for mailbox, state, dates, labels, receipts and **Advanced filters**. Standard and advanced filters are separated by 16 px. Filter state and server pagination are preserved. Other multi-filter pages and long creation forms share the responsive disclosure. No data or permission changes.

## Install as an app

Open the HTTPS site in a compatible browser. Android Chrome: browser menu > Install app / Add to home screen; iOS Safari: Share > Add to Home Screen. Menu names vary. Official XtraPEC icon is independent of custom sidebar branding. This is an online-only PWA: its worker fetches root navigation from the network and shows a synthetic offline page; API, attachments and SMTP operations are not cached or queued.

The touch viewport requests fixed scaling with no in-app zoom option; browser/OS may override. Desktop remains zoomable.

## Mobile workflow: practical check

1. Sign in at the official HTTPS URL with your account. Open navigation and reach Inbox. Choose a mailbox and short filter; open a message from its card rather than checkbox. Responsive tables retain record information and Actions menu.
2. In long lists use Filters and pagination instead of assuming all pages are already downloaded. Before batch actions recheck selection count and page. Reply, send and download follow the same rights as desktop.
3. When composing with attachments, check files selected by device file manager; on unstable networks save draft and verify the saved file count in Drafts. Do not leave the composer open for hours when a colleague needs to reply: mobile browsers may suspend lease-renewal timers.
4. Install the PWA only from the official origin and use the browser/OS-created shortcut. Without network, the service worker does not queue PEC or sends offline. Do not resend after reconnection before checking Sent.
5. On a managed phone lock screen, use authorized factor and choose notification visibility according to confidentiality. On shared phones sign out, avoid Remember me and handle residual downloads under policy. Revoke a lost device through another authorized session or administrator.

## Separate browser, network and application issues

If a page appears stale after update, check version and reopen portal after saving drafts. A service worker is not a local archive: do not attempt to recover PEC from its cache. Missing installation options may reflect browser/OS support; the normal browser remains usable. For missing push check site permission and [notifications](operator-notifications.md). For missing downloads check download manager and limits; do not disable browser protection. Send timeouts require the same [reconciliation](receipts.md) as desktop.

## Push notification privacy

System notifications show only XtraPEC and a generic notice in Italian or English. They never include sender, subject, mailbox or message identifier; a missing or invalid payload falls back to Italian. Open XtraPEC and sign in to view details according to your permissions.


## Android 0.8.3

Backend 0.8.3 introduces contract 2: new APK with official gateway enrollment via App Check and token possession proof, explicit consent, opaque grant and binding. Android 0.9.1 contract 1 is incompatible. No installer Firebase configuration; maintainer holds the private key. Delivery is not operational yet. See [0.8.3 notes](release-notes.md).


## Push gateway 0.1.0

Central candidate service implemented separately from instances. Contract 2 uses one-time App Check, FCM challenge, scoped grants, rate limits and maintainer-only secrets. Not operational yet; see [Push gateway](push-gateway.md) for configuration, security and tests.

## Native Android passkeys (0.8.3 candidate)

For the instance administrator: optional association, disabled by default, no new GUI permission. In an isolated lab with valid HTTPS, set these Compose/Portainer environment values:

```dotenv
COOKIE_SECURE=true
APP_WEBAUTHN_RP_ID=pec.example.invalid
APP_WEBAUTHN_ORIGIN=https://pec.example.invalid
APP_ANDROID_PASSKEY_PACKAGE=it.xtrapec.android.test
APP_ANDROID_PASSKEY_CERT_SHA256=
```

Replace the example DNS name and fill the last value with the public SHA-256 fingerprint of the actual APK signing certificate (verify with `apksigner verify --print-certs`). For the official app use `it.xtrapec.android` and the distribution signing certificate, including Play App Signing where applicable; not the upload or TLS certificate. One package/certificate pair per instance. Do not share the signing key with other products: the Android WebAuthn origin identifies the certificate, not an independently attested package. Do not use the test package in production.

The origin must be exactly `https://<RP ID>`, implicit standard port 443, DNS name, no path or different subdomain. Empty or invalid values, non-Secure cookies or incompatible origin disable Android only; browser configuration is unchanged. After normal preflight, backup and release approval, recreate the API with the updated values; do not change the RP ID of existing passkeys. The proxy must forward `/.well-known/assetlinks.json` without redirect, login or HTML fallback, preserving the original Host. Verify HTTPS, 200 JSON, `Cache-Control: no-store`, relation `delegate_permission/common.get_login_creds`, package and fingerprint; `GET /api/v1/mobile/capabilities` must return `passkey:true` and matching identity. When disabled, DAL returns 404 and capability false. Discovery never calls Firebase.

Register or use a passkey in the compatible app; password, MFA policy, user verification, CSRF, one-use challenges and counters remain mandatory as in the existing flow. Also test browser, wrong signer, revocation and both-factor policy. If it fails, check actual signer, DNS/TLS and DAL path; do not disable MFA or TLS. To disable Android, clear both variables and recreate the API after normal preflight. Credentials are not deleted; prepare a permitted alternative factor or compatible browser first. Already-issued sessions follow normal revocation. This is not passwordless login or local biometric unlock. Push contract 2 is separate: legacy token-only clients remain incompatible and discovery push=false. Candidate is not approved; physical Android, HTTPS proxy and independent review remain required.


### New PEC notification text

New PEC emails include the sender address and subject (preferring the embedded original PEC headers when available): **Xtrapec - New PEC from sender@pec.it** and **Hello, you received a new PEC from sender@pec.it with the subject "PEC subject"**. The recipient's current locale is used. When the original is unavailable, stored transport headers are used; missing values have explicit fallback copy, control characters are removed and lengths bounded. Text is rendered at delivery after current ACL, recipient and email preference checks. No PEC message body or attachment is included. Disable new-mail email notifications in preferences to prevent sending these metadata. Delivered email cannot be recalled.

Firebase contract 2 remains a generic wakeup. Authenticated `GET /api/v1/mobile/notification-previews` returns `{"items":[{"id":"…","title":"…","body":"…"}]}` (up to 10 recent unread new-mail events for the current session's registered device, still authorized, within five minutes, attempting/accepted jobs). Response `Cache-Control: private, no-store`; no gateway call, delivery or read-state change. Unauthorized sessions/devices receive no metadata; an absent/expired device or no eligible event returns an empty list. The client must deduplicate by id, retain secret lock-screen visibility and fall back to generic copy when secure retrieval is unavailable. Beta.12 does not yet consume this endpoint: Android/FCM integration and real-device acceptance are pending. Gateway contract, schema 037 and existing preferences are unchanged. Restore previous candidate code via the rollback procedure to revert email rendering; no data migration is required.
