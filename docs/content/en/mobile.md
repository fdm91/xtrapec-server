# Mobile, PWA and preferences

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
