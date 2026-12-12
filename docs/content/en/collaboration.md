# Assignments, drafts and collaboration

## Work models

In Personal mode the owner manages their mailboxes directly. In Business a mailbox can have total access (message visibility within grants) or controlled access (message visibility also depends on assignments, claim rights, send authorship and management). A manager must distinguish three properties: who can access the mailbox, who is assigned to the PEC, and its workflow state. None automatically implies the others. Send capability is not management; reply-only capability restricts the workflow to the authorized PEC.

## Manager: route new mail

1. Open Inbox, choose a controlled mailbox you manage and select the unassigned filter. It shows only unhandled, unassigned operational inbound messages; technical receipts, handled mail and already assigned mail are excluded.
2. Open the message, inspect the content and identify the responsible department. Use assignment from Actions or the reader when permitted.
3. In the assignee panel review the current list. Search users and groups and select one or more principals with mailbox read rights. A global administrator already has visibility; new direct assignment to an administrator is not supported. Do not grant whole-mailbox access just to resolve one case.
4. Review the final users/groups. Saving submits the entire set, not just the latest addition: removing an assignee can remove controlled-message visibility. Save assignments and wait for success. If another manager changes assignees meanwhile, recheck before saving again.
5. Verify removal from the unassigned list and assignee visibility through an authorized account or administrative check. Another reader who is not assigned and has no other visibility basis should not see the controlled message. Global admin view is not a test of operator ACL.

Assignments are also available to managers of total-access mailboxes and, where supported, controlled sent messages. A label classifies mail without granting access. To correct the department, reopen the panel, preserve other relevant assignees, remove only those being replaced, add the correct ones, save and verify.

## Operator: claim and close

Claim capability is explicit and initially disabled. If granted, an unhandled inbound message without assignees, technical receipt status or reply lock can be eligible for claiming. Claim from the message, refresh and verify assignment to you; never attempt to claim mail assigned to someone else. If two operators claim the same PEC, the server result is authoritative; after conflict refresh and choose another case.

### Handle without losing accountability

Opening a PEC is neither claiming nor closing it. After completing work, mark it managed: the reader requires a nonempty operator note up to 2,000 characters and confirmation. Example notes: «Documents verified; transferred to processing» or «Reply sent; delivery check assigned to responsible person». Do not invent an outcome. Marking does not move or delete EML. Reopen with mark unhandled; if assigned, reopening does not remove assignees. Spam is operational state, not an IMAP deletion command. Check filter and history after each mutation.

## Concurrent replies and leases

On controlled mailboxes, starting a reply acquires an exclusive lease tied to user, session and message. Composer renewal occurs every 30 seconds; ordinary duration without renewal is 120 seconds, bounded by session. The lock and name indicate who is working and do not grant extra rights. Never create a new PEC or another draft to bypass a blocked reply.

1. If a lock appears, check name and status. Contact the responsible operator. If writing, allow them to complete or save the work.
2. Normal composer close releases a non-sending lock; logout, revocation or expiry invalidates it. If disconnected, save content only through permitted flows and reacquire the lease before replying. Do not repeatedly reload a draft while SMTP may be active.
3. In-flight sending differs from an idle lease: the technical grace period is 900 seconds. An authorized manager may have an audited force-release action, but must first establish no transmission is in progress. Elapsed time alone does not prove SMTP non-acceptance. For uncertainty follow [reconciliation](receipts.md).
4. Shared drafts still require the lease. Sharing is explicit and limited to an authorized group; other members may read or resume only within effective access. Only the owner may change sharing/delete in permitted cases. See [drafts](operator-drafts.md).

## Handover example

A manager assigns «P-104» to Processing. Operator A acquires the reply, prepares text, explicitly saves a shared draft with Processing if available, and closes the composer. B checks that A is not sending, opens the draft using their own account and can access only when authorized. B updates documents and sends once, records a note and checks receipts. If rights changed and the app denies resuming, the manager reviews assignments. Do not share passwords, duplicate the send or use administrative impersonation to mutate work.

## Disabling and retiring people or groups

Administrative retirement is logical and retains historical identity and audit. Review open PEC and drafts before retiring a principal. The administrative procedure requires an authorized replacement or Ignore, with summary, confirmation and protection against concurrent changes. Ignore removes only the retired principal from unhandled messages and preserves other assignees. Above 10,000 PEC the atomic flow requires an assisted procedure. Drafts are not automatically reassigned. Operators must report cases left without responsibility. See [identity](identity.md).

## Reject an assignment

The sole direct assignee or an authorized member of the sole assigned group may return a still-unhandled PEC even after a completed reply. General workflow-write permission is not required. This returns work to the queue, not a cancellation of a send. See [Reject and reassign a PEC](assignment-rejection.md) for eligibility, procedure and denial cases.
