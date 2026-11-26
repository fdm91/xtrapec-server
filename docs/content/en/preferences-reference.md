# User and mailbox notification preferences

Path: Preferences → Your profile / Notifications / Email. Preferences change personal experience, not permissions. In private mode Mailboxes → Personal mailbox preferences is available according to role; hiding from overview does not stop IMAP.

1. Choose language and theme (system/light/dark); respect administrator-enforced theme where applicable. Save and reopen page.
2. For each event (new PEC, assignment, sync error, quota) select permitted channel: in-app/Web Push or email subject to global settings. Mailbox preferences apply to selected context; unset values inherit applicable preference. Not every API field is a separate UI control.
3. Verify synthetic event in authorized and unauthorized mailboxes. Do not grant rights merely to receive notification. Browser consent separate; current version shares constraints between push and in-app. For failures check global switches, mailbox ACL, worker, provider and site permission first. Never replay uncertain sends.

## Parameters — PreferencesIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `locale` | `Literal['it', 'en']` | `Required` | — | Personal IT/EN language. |
| `theme` | `Literal['system', 'light', 'dark']` | `Required` | — | Personal system/light/dark theme unless enforced by admin. |

## Parameters — NotificationPrefsIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `notify_new_mail` | `bool` | `Required` | — | New PEC notification preference; subject to policy/ACL. |
| `notify_errors` | `bool` | `Required` | — | Error notification preference; subject to mailbox visibility. |

## Parameters — EmailPrefsIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `new_mail` | `bool` | `Required` | — | New PEC event notification on applicable channel. |
| `assigned` | `bool` | `Required` | — | Assignment event notification on applicable channel. |
| `sync_errors` | `bool` | `Required` | — | Sync-error notification on applicable channel. |
| `quota_alerts` | `bool` | `Required` | — | Quota-threshold notification on applicable channel. |

## Parameters — MailboxEmailPrefsIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `new_mail` | `bool \| None` | `None` | — | New PEC event notification on applicable channel. |
| `assigned` | `bool \| None` | `None` | — | Assignment event notification on applicable channel. |
| `push_enabled` | `bool \| None` | `None` | — | Web Push preference, requires browser permission and policy. |
| `in_app_enabled` | `bool \| None` | `None` | — | Mailbox in-app preference; check coupling with push. |
| `sync_errors` | `bool \| None` | `None` | — | Sync-error notification on applicable channel. |
| `quota_alerts` | `bool \| None` | `None` | — | Quota-threshold notification on applicable channel. |
| `notify_new_mail` | `bool \| None` | `None` | — | New PEC notification preference; subject to policy/ACL. |
| `notify_assigned` | `bool \| None` | `None` | — | Mailbox assignment event preference in-app/push. |
| `notify_sync_errors` | `bool \| None` | `None` | — | Mailbox sync-error preference in-app/push. |
| `notify_quota_alerts` | `bool \| None` | `None` | — | Mailbox quota preference in-app/push. |

## Parameters — PrefIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `push_enabled` | `bool` | `Required` | — | Web Push preference, requires browser permission and policy. |

## Parameters — BoxPrefIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `dashboard_visible` | `bool \| None` | `None` | — | Show mailbox in personal overview; no ACL/sync change. |
| `push_enabled` | `bool \| None` | `None` | — | Web Push preference, requires browser permission and policy. |

## Personal configuration example

Goal: portal alerts for assigned PEC, email only for Office mailbox and no push on a shared PC. Open Preferences, save language and theme (respect enforced theme). Keep combined portal/Web Push setting and new mail/assignment category enabled. Do not grant browser notification consent on the shared PC. In Email enable assignment category if available and save; in mailbox settings enable it for Office and disable it for others. Save each card. Verify a genuinely authorized test assignment. If toggling a global setting off and on later, review individual mailbox preferences: previous child values may not survive. Personal mode has no assignment flow. Preferences do not change role, encryption or synchronization.

For daily notification panel use see [notification center](operator-notifications.md). For account recovery and devices see [access](operator-access.md).
