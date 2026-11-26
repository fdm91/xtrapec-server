# History, audit and operator support

## Reconstruct actions on a PEC

Multiple people may work on a case. Open the authorized PEC, use action history and compare timestamps, user and event type. Read any handling note and verify current assignees. History describes application operations; technical delivery is checked in receipts. Do not assume the person who read a message was the person who sent a reply.

Export PEC audit exports the authorized log filtered to that message. If the Audit log page is available, narrow interval, mailbox, operator, event type and message reference using available controls. Admins have administrative visibility, managers their managed mailbox visibility and others according to mode and authorization; filters do not grant privileges. Interpret readable description, code and available details. A download event does not prove the file was read or delivered outside the portal. Impersonation operations are distinguishable and must not be used to mutate data.

## Hand over a case

Collect internal reference, mailbox, PEC ID, state, any reply and recipients still requiring outcome checks. Write a relevant note in the management workflow when requested; a note is not a new assignment or proof of sending. In controlled mode verify the colleague/group is authorized and the manager saved assignments. Close composer after saving; for a shared draft check visibility and state. The colleague uses their own account and rechecks for an already sent reply. Never transmit passwords or tokens.

## Diagnose without modifying data

| Symptom | First check | When to escalate |
|---|---|---|
| PEC missing | Mailbox, filters, dates, technical receipts, assignments and synchronization | Missing with correct search or sync error |
| Button unavailable | Role, rights, message state, mode, active mailbox | Expected right but denied action |
| Draft lost | Search subject/mailbox and check autosave state | Missing after confirmed save |
| Send error | Sent, ID, recipient, state and receipts | Uncertain or partial: do not retry |
| Cannot download EML or attachment | Download right, limit, browser response | Missing file, integrity error or unexpected 403 |
| Missing alerts | Preferences, consent and actual PEC presence | Configured channel but authorized event not received |
| Another operator replying | Name, lease, contact responsible person | In-flight/uncertain send or unresolved lock |

## Request effective support

Provide internal support with XtraPEC version, timestamp and time zone, browser/device, mode, mailbox if permitted, screen/function, message or campaign ID, active filters, action taken once, exact error and expected result. State whether other authorized users see the same issue without using another account. Redact content, recipients, tokens, QR codes and unnecessary personal data from screenshots. Never include cookies, Authorization, passphrases, `.env`, entire EML or complete logs in public tickets. Share originals only through approved organizational channels when essential and authorized.

## Support closure criteria

Verify the requested outcome using an authorized test case, check no duplicate transmissions were created and confirm correct visibility. If support changed rights, verify prior access is no longer present where unnecessary. Do not declare a delivery incident resolved when only a display problem was corrected. For server-side diagnosis see [administrative troubleshooting](troubleshooting.md).

## Report an assignment or report issue

Record mailbox, message ID, operational state, Reply badge, direct/group assignment, action and timestamp. Do not attach confidential reasons to unauthorized tickets. For historical reports record run ID, counters and state; distinguish skipped, failed and unprocessed. Do not rerun the entire rule without checking already committed changes.
