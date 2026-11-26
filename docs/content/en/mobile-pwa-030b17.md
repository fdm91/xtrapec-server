# Mobile and PWA — beta.17

At up to 768 CSS px every data list uses responsive record cards. Sender, subject, status, date, labels and actions stay together; administrative, audit, contacts, draft and campaign tables use the same structure. Desktop retains tables. Search, refresh and New PEC stay visible; open **Filters** for mailbox, state, dates, labels, receipts and **Advanced filters**. Standard and advanced filters are separated by 16 px. Filter state and server pagination are preserved. Other multi-filter pages and long creation forms share the responsive disclosure. No data or permission changes.

## Install as an app

Open the HTTPS site in a compatible browser. Android Chrome: browser menu > Install app / Add to home screen; iOS Safari: Share > Add to Home Screen. Menu names vary. Official XtraPEC icon is independent of custom sidebar branding. This is an online-only PWA: its worker fetches root navigation from the network and shows a synthetic offline page; API, attachments and SMTP operations are not cached or queued.

From beta.19, touch viewport requests fixed scaling with no in-app zoom option; browser/OS may override. Desktop remains zoomable.

Design Policy v2.2 and AGENTS.md are mandatory. Source and synthetic fixture checks do not replace compiled SPA and real-device verification. See QA report. No new migration.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).
