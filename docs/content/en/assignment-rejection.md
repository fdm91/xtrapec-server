# Reject and reassign a PEC

Application version 0.8.2, revision REV2. This procedure applies only to controlled-access mailboxes in enterprise mode. Rejection returns work to the routing queue; it does not delete a PEC, retract a reply or modify provider receipts.

## Who can reject an assignment

| Condition | Outcome |
|---|---|
| Active sole direct assignee with effective read access | Allowed if the PEC is eligible |
| Active member of the sole assigned group with valid group grant and effective access | Allowed on behalf of the entire group |
| Operator without general workflow-write permission but with an eligible own assignment | Allowed; no additional rights granted |
| Multiple independent assigned users or groups | Manager intervention; do not unilaterally withdraw other assignments |
| Read Only, disabled, retired or no read access | Denied |
| Disabled mailbox, total-access shared mailbox or Personal mode | Not applicable |
| Technical receipt, sent mail, handled or spam | Denied |
| Reply in progress, active lease or sending state even with expired lease | Denied until resolved |
| Still-unhandled PEC with a completed reply | Allowed if all other conditions hold |

An expired idle lease is not in itself a blocker; uncertain sending state requires reconciliation. Do not force a send or manipulate database leases. Administrative impersonation is read-only and cannot reject on behalf of another account.

## Return an incoming case

1. Open **Inbox** and select the controlled mailbox. Locate the PEC using sender, subject and dates; open details if needed.
2. Check state, assignees, any Reply badge and history. If a colleague is composing a reply, wait or report the conflict to the manager.
3. Open **Actions → Reject assignment** in the row or reader. If missing, review eligibility: visibility alone does not authorize the action.
4. Enter a nonblank reason of at most 1,000 characters. Synthetic example: “This concerns a supply contract: Contracts team responsibility. Interim reply already sent.” Do not include credentials, unnecessary data or full PEC contents.
5. For a group assignment, read the warning: the whole group assignment is removed, not just your membership. Coordinate with colleagues if work is in progress.
6. Confirm and wait for the result. The PEC returns to unhandled and unassigned. If your visibility depended on the assignment, it may disappear from your list; it has not been deleted. Do not repeat the rejection request just to obtain confirmation.

## A reply has already been sent: what happens?

If a reply was sent and the PEC is still unhandled, REV2 allows rejection. The archived reply and timestamp remain unchanged; Reply and Rejected badges can coexist. No additional PEC is sent, the previous reply cannot be retracted from the recipient and acceptance or delivery is not altered. Before replying again, the manager and new assignee must review the conversation and decide if another send is necessary. Do not mark a rejected case Handled merely to hide it.

## Routing after rejection: manager procedure

1. Sign in as an administrator or PEC Manager with effective mailbox manage rights, including group-derived rights. Open Inbox and the Unassigned filter.
2. An eligible unassigned PEC may display a red **Rejected** badge instead of Unassigned. Hover, Tab to the control or tap it to read the actor and reason. If the current name is unavailable the historical username is used; action history remains the reference for longer reasons.
3. Review the reason, related receipts and previous replies. For a Contracts case, use Assign to choose an authorized Contracts user or group. Do not assign to a principal without read access.
4. Confirm; check that assignment state changes and Rejected disappears. Verify that the new recipient can access and work on the PEC. Do not test with real data using synthetic identities outside the approved environment.

## Badge lifetime and confidentiality

Rejected is not a new operational state, counter or filter. Use Unassigned. Actor and reason come from encrypted audit details: at most 32 relevant events per message on the page are inspected in reverse chronological order. Reassignment, claim or explicit assignee changes, including assignment rules, invalidate the badge; state- or label-only rules do not invalidate the rejection event. When the PEC becomes Handled the badge is not shown; returning it to Unhandled without another assignment can show it again. A later rejection takes precedence. If retention has removed the event or history is indeterminate, the badge is absent: do not manually reconstruct a reason. Operators without manage rights do not receive the field through list or detail APIs. Treat reasons and exports as confidential.

## Verify or troubleshoot

| Symptom | Action |
|---|---|
| Reject assignment missing | Check version/revision, mode, state, grant, group and lease; contact manager for multiple principals |
| Reply already sent, still unhandled | Check that no reply is in progress; REV2 does not exclude completed replies |
| PEC disappears after confirmation | Ask manager to check Unassigned; do not circumvent ACLs to reacquire it |
| Manager does not see badge | Check effective manage rights, reassignment, state, retention and history; compare list and detail |
| Ordinary reader cannot see reason | Expected; do not broaden rights merely for consultation |

For support provide PEC ID, mailbox, state, time, assignment type and outcome without disclosing confidential text. See [collaboration](collaboration.md), [audit](audit.md) and [API](api.md).
