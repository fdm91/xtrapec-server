# Notification center and alerts

## Receive and read alerts

The bell shows authorized unread notification count; above 99 it can display 99+. The panel refreshes periodically (60 seconds in frontend) and on opening, with 25-item pages. An alert is not a new PEC itself; it can relate to assignment, synchronization error, quota or administrative event according to role. Controlled-mailbox visibility follows rights and assignments. Receiving an alert does not grant permanent message access: ACL is revalidated on opening.

1. Open the bell and read title, type and time. Select a notification to open the message or relevant section (mailboxes/administrative monitoring depending on event).
2. If you read the alert but the case remains open, leave the correct workflow status. Read notification does not mark PEC handled. Mark all as read changes authorized personal alerts, not PEC.
3. The row X deletes that notification; Delete all removes your currently authorized notifications, not just the current page. It does not delete PEC, audit, already sent emails or jobs. Check whether you still need a reminder before deleting.
4. If a message does not open from a notification, ask whether its assignment changed. Do not attempt access via a URL copied from another user.

## Configure channels

In **Preferences > Notifications**, enable receive portal notifications and Web Push and relevant categories (new PEC and assignments, synchronization errors; no assignments in Personal). Save notifications. In Email choose available categories and save email preferences. If platform email is inactive or globally disabled, personal settings cannot activate an administrator-disabled service.

In mailbox notification preferences inspect each mailbox's Event/Email/Notifications matrix. Rows depend on mode, role and global settings. Choose desired categories and save that specific mailbox. Error/quota email is limited to authorized profiles, global settings prevail and Web Push/in-app share settings. Disabling a parent can clear child settings: when reenabled review individual mailboxes and save. Browser consent remains separate.

## Web Push on a trusted device

Open the portal over HTTPS. In available Web Push preferences follow enrollment and allow site notifications in browser/OS. An enabled XtraPEC preference does not equal browser permission. If you chose not to be reminded, reopen configuration in preferences. On shared devices leave push off: alerts may appear on lock screens. To stop receiving them disable relevant settings and revoke site permission if no alerts are desired on that device. None of these actions stops PEC synchronization.

## Diagnose missing alerts

First check that a new PEC or assignment is actually visible to your account. Then check bell, global preferences, event, mailbox, channel and saves; for push check HTTPS, browser consent, OS and subscription; for email ask whether system mail is configured and errors are present. System email provider is separate from PEC mailbox SMTP. An unauthorized event correctly generates no alert for you. If PEC exists but only the alert is missing, the problem is in notification delivery, not necessarily IMAP. Do not use notifications as your sole work queue or create additional PEC transmissions merely to test the bell. See [preferences](preferences-reference.md) for parameters.
