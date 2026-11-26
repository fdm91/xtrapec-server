# Web Push and browser permissions

Path: Administration → Web Push notifications. Prerequisites: stable HTTPS, browser supporting Service Worker/Push API, authorized worker egress, user consent and ACL. VAPID contact is operational email, not PEC recipient.

1. Set valid contact and enable. Server generates VAPID keys when absent. Never export private key/subscription. Save; server config does not grant browser permission.
2. From test account open Preferences → Notifications, enable permitted events/channels, then allow browser notifications. If denied, user must correct site permission in browser settings; do not force it.
3. Sync synthetic PEC and verify notification only for authorized account. Revoke permission/subscription and verify no push. Global disable removes server subscriptions; users must re-register after re-enable. Distinct from email and read state.

Notifications depend on worker, browser, push service and OS; not guaranteed PEC delivery channel. Check queues and logs without exporting endpoints/tokens. On different HTTPS origin check new registration and permissions. See [preferences](preferences-reference.md).

## Parameters — SettingsIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `contact` | `EmailStr` | `Required` | — | VAPID contact email for Web Push; not PEC recipient. |

## Subscription and revocation test

With final HTTPS origin and saved Web Push configuration use authorized test browser. Enable portal preferences, category and mailbox, allow site permission and verify subscription. Generate one already authorized synthetic new PEC/assignment and check in-app and push. Revoke browser permission and verify no device push without losing PEC access; review residual subscription through supported controls. Missing alert for unauthorized mailbox is correct. Do not send complete PEC payloads through push or share private VAPID keys. On error check origin/HTTPS, OS permission, actual key and worker queues. Browser test does not prove system SMTP.
