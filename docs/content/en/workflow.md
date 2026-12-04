# Rules and assignment

## Design a rule

Choose a mailbox, define conditions (sender, subject, body, words/patterns as supported), logical combination and actions. Assign only authorized users/groups, set a clear priority, enable and save. Test using new synthetic mail. Verify assignee, state, labels and audit. Overbroad rules can misroute confidential mail: narrow scope and use a test mailbox. Disable obsolete rules without deleting PEC. Rules run in the worker, not the browser. Historical rerun is available only when covered in the version-specific section below.


## Enterprise workflow
In a controlled mailbox PEC Managers review unassigned operational messages and distribute them to users/groups with effective read access. Operators see only ACL- and assignment-authorized mail. If enabled, explicitly claim unassigned PEC; this does not grant access to others' messages. In total-access mailboxes authorized users see all mail, actions depend on role. Unassigned, unread, handled and spam are distinct; do not alter assignments to conceal an error. Technical receipts excluded.

## Rules and labels
In Rules and labels select mailbox, create labels as manager/admin, configure combined conditions on sender, subject, body and available fields; check grouping and negation. Select authorized assignee, label or state change, priority and active status. Save and test synthetic PEC. Private mode disallows user/group assignment. Authorized users can flag spam; that does not modify the label catalog.

## Historical runs and rejections

Follow [Historical runs and reports](rule-executions.md) to calculate, confirm or cancel a run and download outcomes. For rejection eligibility, including after a completed reply, see [Reject and reassign](assignment-rejection.md).

## Parameters — RuleIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `active` | `bool` | `True` | — | Active record state; deactivation is not deletion. |
| `priority` | `int` | `100` | `ge=0, le=10000` | Rule evaluation order, lower first; ties by ID. |
| `stop_processing` | `bool` | `False` | — | Stop rule evaluation after matching rule when true; does not stop worker. |
| `match_field` | `Literal['subject', 'sender', 'body', 'all']` | `'subject'` | — | Legacy matched field; prefer builder for composed expression. |
| `match_text` | `str` | `''` | `max_length=250` | Legacy condition text; verify matches. |
| `expression` | `dict \| None` | `None` | — | Rule expression tree; preserve grouping and operators. |
| `assign_user_id` | `str \| None` | `None` | — | Authorized individual automatic assignee. |
| `assign_group_id` | `str \| None` | `None` | — | Authorized automatic assignment group. |
| `state` | `Literal['managed', 'unmanaged', 'spam'] \| None` | `None` | — | Workflow state unmanaged/managed/spam or model-specific action; not delivery status. |
| `label_id` | `str \| None` | `None` | — | Authorized mailbox label ID. |

## Parameters — RulePreviewIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `include_processed` | `bool` | `False` | — | Historical opt-in to include processed items subject to guards; conservative default. |

## Parameters — RuleConfirmIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `expected_count` | `int` | `Required` | `ge=1` | Exact server-preview effect count, not local estimate. |

## Build and test a rule

For one mailbox define one positive and two negative cases: e.g. subject contains «contract» AND sender contains authorized domain, NOT subject contains «cancellation». Choose field/operator in RuleBuilder, AND/OR/NOT groups only as needed, use actual terms and check logical parentheses. Set descriptive name, numeric priority (lower first), active flag, authorized assignee, state and label as intended. No change preserves corresponding field. Assignment does not replace read grant. Do not auto-mark managed merely due to a word, as it may close unfinished work. Initially save inactive, review conditions/actions then enable in lab with synthetic messages. Verify actions, visibility, audit and negative cases; check multiple matching rules. Never simulate historical processing by deleting and resynchronizing archive.

## Run a rule on history

Follow the [full procedure](rule-executions.md), separate from normal inbound processing. Explicit inclusion of processed items can change assignments and state. Cancellation does not undo committed changes.

## Personal mode — simplification in development for 1.0.0

In Personal, mark received PEC handled/unhandled from the list, multi-selection or reader without operator confirmation or mandatory note. SMTP reply does not change the handled state automatically or show a handling prompt; messages can still be marked manually. Drafts are personal, without group sharing; assignment, claim and the corresponding filter do not apply. Audit, ACLs, receipt protection, workflow permissions and reply locks preventing concurrent sends are retained. Enterprise still requires confirmation and an operator note for ordinary managed actions; its existing post-reply workflow is unchanged. No schema change.
