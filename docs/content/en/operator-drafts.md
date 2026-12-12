# Drafts and saving work

## How a draft is created

The composer automatically saves modified personal draft content after about 900 ms of inactivity when save conditions are satisfied. Opening a new composer, receiving prefilled reply text, switching format alone or viewing a signature does not automatically create an empty draft. Selected attachments are acquired during explicit save or close/send: do not assume that a text autosave confirmation includes the latest selected files. A private draft is not a sent PEC.

### Interrupt and resume work

1. Write subject, recipients and body in the authorized mailbox; work may remain incomplete. When interrupted, check autosave status, then explicitly save the draft to include selected attachments.
2. Close the composer. If saving failed, do not confirm closing when you still need unsaved content; keep it open while checking connection and authorization. Confirming close despite the error can lose the latest edits.
3. Open **Drafts**. Filter by subject/recipient, mailbox and attachment presence (any, with, without). Check saved attachment count, mailbox and visibility. Open the correct draft.
4. If authorized to edit, the composer reopens your work. Read-only access may display a non-editable preview. Recheck recipients and signature before sending: policy is revalidated at send time, and a grant or signature may have changed.
5. Check already saved attachments: they are included in sending. Selecting new files does not imply deletion of old ones. If exact composition cannot be verified, do not send; recreate a draft only after confirming the previous one is neither in progress nor uncertain.

## Personal or shared draft

Personal drafts belong to your own workflow. In Business mode, replies with an authorized group can display draft visibility. Explicitly choose the group and save; autosave never publishes a draft to a group. Check visibility in the list. A shared draft does not automatically grant read, send or edit rights to every member: permissions and collaboration conditions must still hold. If a draft is read-only, ask the responsible person to coordinate editing rather than copying and sending it in parallel.

## States, deletion and uncertain outcomes

The service distinguishes an editable draft from sending, sent and uncertain states. Sending acquires a persistent state to prevent simultaneous attempts. An already sent or pending-verification draft cannot be treated as an ordinary new send. After a timeout, check Sent and available originals before recreating the body. The Drafts delete action is restricted to authorized users and requires confirmation; it cannot recall sent PEC or delete receipts. Before deleting, check subject, mailbox, recipients and visibility. For reply drafts respect the original's reply lock and state.

## Scenario: start today, complete tomorrow

Write a reply to `requester@example.invalid` for case P-104, add an authorized file and save. In Drafts verify subject and file count. The next day reopen the draft, check whether the request remains open and whether a colleague already replied. Saved text does not prove the lease or send permission remains available. Recheck signature and attachments, edit and send once. Verify in Sent. If a colleague completed the case or it is no longer assigned to you, contact the manager before any new communication.

See [collaboration](collaboration.md) for leases and [composition](send.md) for attachment limits and checks.
