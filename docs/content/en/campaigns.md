# Personalized bulk campaigns

## Prepare a campaign

Administrator enables campaigns and grants mailbox-specific rights. Operator chooses sending mailbox, uploads CSV/Excel or pastes recipients using supported format; each row must identify a valid recipient. Use columns for placeholders in the UI-supported format, preview and check missing variables. Test a few consenting recipients first. Each gets an individual PEC, not one CC/BCC message. Verify counts, duplicates, subject, body and attachments before confirmation. Monitor queue and per-recipient outcomes; stopping a queue does not recall already delivered messages. Do not resend uncertain outcomes without reconciliation.


## Campaigns (Enterprise only)
With bulk-send rights open campaigns and select an authorized mailbox. Import CSV, Excel or multiline list; validate email addresses, duplicates, columns and placeholders. Each recipient gets **a separate PEC**, never a collective TO/CC/BCC list. Prepare subject/body and common or per-recipient attachments. Preview and fix missing fields before confirmation. Scheduling requires date/time/timezone; do not start until a sample is validated. Monitor queue, per-recipient status, receipts and failures. Uncertain SMTP outcomes require reconciliation, not automatic replay.

## Signatures and composition
Admin: Composition permissions; manager: Mailbox signatures. Create a signature and distribute to all or selected users/groups. Enforce if needed: user > group > all; group conflicts block. Forced signature is revalidated at send and overrides personal defaults. Fields `${first_name}`, `${last_name}`, `${username}`, `${email}`, `${phone}`, `${mobile}`, `${fiscal_code}`, `${birth_date}`, `${address}`, `${custom.<name>}` and Italian aliases: missing values empty, unknown syntax rejected, HTML escaped. Never put secrets in custom fields: rendered text is sent. Manage BCC independently; applicable denial overrides. Test rendering and MIME with authorized accounts.


## Further reference


## Administration and permission checks
Bulk PEC delivery is **disabled by default**. An administrator enables it in the **Bulk PEC** page and configures a minimum interval of 10–3600 seconds (default 30). Campaign operations require the dedicated bulk-send permission and send rights on the source mailbox for non-admin users; manage alone is insufficient. The worker rechecks authorization before sending. Disabling the global switch prevents new attempts without deleting campaign records.

## Source files and templates
Accepted sources are UTF-8/Windows-1252 CSV, XLSX (formulas are rejected), and multiline text (one address per line). CSV/XLSX needs a header named `email`, `pec`, or `destinatario`. Limits: 2 MiB input, 40 columns, 2,000 recipients per campaign and 20 MiB of expanded message text. Email addresses must be valid and unique within a campaign.

Example:

```csv
email;Name;Case
mario@example.invalid;Mario;ABC-123
anna@example.invalid;Anna;ABC-124
```

Subject: `Case update {{Case}}`; body: `Hello {{Name}}, ...`. Every placeholder must refer to a column and must have a nonblank value in **every** row. Use **Validate & preview** to view the first five personalized messages. **Save draft** never sends mail. Starting a draft requires a separate confirmation. Pause, resume and cancel affect only pending recipients.

## Queue and safe delivery
A single worker processes at most one recipient per pass and stores the unique outbound message and RFC 5322 EML before SMTP. Each row is a separate PEC with its own `Message-ID`, not one collective send. Recipient states include `pending`, `sending`, `submitted`, `partial`, `unknown`, `error`, `cancelled`. Acceptance and delivery receipts may be correlated later by the existing PEC receipt workflow. A per-recipient CSV report includes message ID and current delivery state.

**Never automatically retry ambiguous sends:** after an SMTP uncertainty or a worker crash, mark the row `unknown` instead of replaying it. The operator must verify the provider's status before deciding whether to send again.


## Attachments, scheduling and actual limits

Current payload supports up to 100 attachments, common or associated with specific `recipient_email`. Check application/proxy limits, not merely file count. Source file remains limited to 2 MiB, 40 columns and 2000 recipients; expanded text maximum 20 MiB. Scheduling requires a future timestamp with timezone. Draft never sends; confirmed start may be immediate or scheduled. Pause does not interrupt SMTP already in progress; check row report. Manage alone does not grant bulk sending: non-admin operators need `can_bulk_send` and send rights even as PEC Manager. Unavailable in Private mode.

## Parameters — PrepareIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | — | Authorized mailbox ID; use value returned by UI/API. |
| `name` | `str` | `'Campagna PEC'` | `min_length=1, max_length=140` | Display name in the relevant list. |
| `source_format` | `Literal['csv', 'xlsx', 'text']` | `Required` | — | Campaign input format csv/xlsx/text; use parser and preview. |
| `content` | `str` | `''` | `max_length=2500000` | Recipient text/csv; no real lists in demos. |
| `source_base64` | `str` | `''` | `max_length=3000000` | Encoded source file, bounded size; validate rows. |
| `subject_template` | `str` | `Required` | `min_length=1, max_length=998` | Campaign subject with placeholders defined by columns. |
| `body_template` | `str` | `Required` | `min_length=1, max_length=200000` | Campaign body with placeholders; check all required values. |
| `attachments` | `list[CampaignAttachmentIn]` | `factory: list` | `max_length=100` | Attachments; check size, MIME, authorization and recipients. |

## Parameters — ConfirmIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `confirmed` | `bool` | `Required` | — | Explicit confirmation after reviewing impact; do not bypass. |
| `scheduled_at` | `datetime \| None` | `None` | — | Schedule datetime where flow supports it; check timezone; not proof of delivery. |

## Tutorial: create, validate and send a campaign

Audience: Business operators with send and bulk sending rights on the mailbox, feature enabled globally. This tutorial uses unroutable addresses; for acceptance replace them only with authorized controlled test PEC mailboxes. Stop at draft until the test is approved.

### 1. Prepare the source list

Choose a format according to where data comes from:

| Format | Preparation | Best suited to |
|---|---|---|
| CSV | Header row, one row per recipient, consistent delimiter | Business system exports with personalized fields |
| XLSX | Header row, values not formulas, use the worksheet expected by parser | Controlled spreadsheet list |
| Text | One address per line | Same communication for all, no custom columns |

Synthetic CSV with semicolon delimiter:

```csv
email;Name;Case;Deadline
office-a@example.invalid;Office A;P-104;30/11/2026
office-b@example.invalid;Office B;P-105;02/12/2026
```

Remove unnecessary columns, duplicate addresses and incomplete rows. Do not enter passwords or irrelevant information. Save dates as text when exact displayed format matters. Check source limit 2 MiB, 40 columns and 2,000 recipients, as well as generated text limits. If splitting a list, retain a batch identifier and check that no recipient repeats across batches; do not artificially bypass limits.

### 2. Complete the campaign composer

Open Bulk sending, create a campaign with a recognizable internal name (not the PEC subject), choose sending mailbox and format. Upload file or paste list in the appropriate control. Set subject `Documents for case {{Case}}` and body:

```text
Dear {{Name}},
We are sending the communication for case {{Case}}.
The stated deadline for this case is {{Deadline}}.
Kind regards.
```

Placeholder keys must match accepted headers and contain values for every row. Do not confuse campaign `{{Case}}` with signature `${first_name}`. Use common text for shared information and columns only when needed. Do not include other recipients' addresses in expanded content.

### 3. Common or recipient-specific attachments

In campaign attachments add a common file with blank attachment recipient, or specify the address of the row that should receive it. For example a general form is common; `P-104.pdf` belongs only to row A. Check recipient and contents before adding: an incorrect common attachment would go to everyone. Server limits: 100 attachments per campaign, 20,000,000 bytes total campaign attachment data and at most five common+specific files per individual recipient; also check proxy and provider. File names do not establish correct content.

### 4. Validate and preview

Use validation and preview. Compare recipient count with original file, headers, placeholders and up to five samples. This example should show two recipients and distinct P-104/P-105 subjects. Inspect expanded bodies and file associations. Sample verification does not replace checking every source row. If a placeholder is missing or empty, correct file or template, repeat preview and save draft only when consistent. Preview does not send PEC.

### 5. Start or schedule

Open saved draft details, recheck mailbox, count and preview. For future sending, fill optional schedule (local time): browser converts the value to a timestamp; verify displayed time and time zone before confirmation. A past date is not a valid schedule. Without schedule, start immediately; processing requires an active worker. Start/schedule requires explicit confirmation. A saved draft does not start automatically. Obtain required operational approval before a real campaign.

### 6. Monitor and intervene

Open details and follow overall state (draft, scheduled, running, paused, completed, completed with errors, cancelled, failed) and individual recipient states. Configured minimum interval between attempts is not a guaranteed completion time. Missing worker or slow provider can extend it. Pause prevents new processing but does not undo an in-flight attempt. Resume continues eligible rows and does not replay uncertain outcomes. Cancel stops remaining work and cannot recall mail already sent. Do not directly edit queues or create a duplicate campaign while one is running.

### 7. Final report

Export CSV report from details. Compare counts and individual rows with approved source; verify message IDs and receipts in Sent. A completed campaign does not mean delivery to everyone. Store report securely: it contains addresses and results. For errors or unknown outcomes follow [reconciliation](receipts.md) per recipient before starting again. CSV formula neutralization does not authorize publishing reports. Do not open untrusted attachments.

## Campaign troubleshooting

| Problem | Action |
|---|---|
| Module not visible | Check Business mode, global enablement, send and dedicated mailbox permission. |
| Unresolved placeholder | Check exact header and every row value; validate again. |
| XLSX rejected | Export values without formulas, check rows/columns/size. |
| Duplicates | Remove duplicates in an auditable way; do not rename the same address to bypass the check. |
| Scheduled campaign does not start | Check timestamp/time zone, status, worker and permissions; do not create a duplicate. |
| Slow sends | Inspect interval, provider, errors, resources and status; do not aggressively reduce throttle. |
| Paused but a row changes | An already started attempt can finish; inspect report. |
| Completed with errors | Review per-row outcomes, not only total; no automatic unknown replay. |
