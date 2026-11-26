> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> **Beta.11 change:** Bulk sends is a Workspace function with a distinct per-mailbox user/group `can_bulk_send` right (in addition to regular send). Global enablement belongs to Administration.

# Personalised PEC campaigns — beta.10

**Development preview only.** The feature is implemented in source, not tested with a live PostgreSQL deployment or a real PEC provider. Do not enable it for production until the frontend build, database migration, isolated restore, and provider integration tests pass.

## Administration and permission checks

Bulk PEC delivery is **disabled by default**. An administrator enables it in the **Bulk PEC** page and configures a minimum interval of 10–3600 seconds (default 30). Creation, viewing, and starting campaigns require **manage** permission on the source mailbox; that permission is rechecked by the worker before each attempt. Disabling the global switch prevents new attempts without deleting campaign records.

## Source files and templates

Accepted sources are UTF-8/Windows-1252 CSV, XLSX (formulas are rejected), and multiline text (one address per line). CSV/XLSX needs a header named `email`, `pec`, or `destinatario`. Limits: 2 MiB input, 40 columns, 2,000 recipients per campaign and 20 MiB of expanded message text. Email addresses must be valid and unique within a campaign.

Example:

```csv
email;Name;Case
mario@example.com;Mario;ABC-123
anna@example.com;Anna;ABC-124
```

Subject: `Case update {{Case}}`; body: `Hello {{Name}}, ...`. Every placeholder must refer to a column and must have a nonblank value in **every** row. Use **Validate & preview** to view the first five personalized messages. **Save draft** never sends mail. Starting a draft requires a separate confirmation. Pause, resume and cancel affect only pending recipients.

## Queue and safe delivery

A single worker processes at most one recipient per pass and stores the unique outbound message and RFC 5322 EML before SMTP. Each row is a separate PEC with its own `Message-ID`, not one collective send. Recipient states include `pending`, `sending`, `submitted`, `partial`, `unknown`, `error`, `cancelled`. Acceptance and delivery receipts may be correlated later by the existing PEC receipt workflow. A per-recipient CSV report includes message ID and current delivery state.

**Never automatically retry ambiguous sends:** after an SMTP uncertainty or a worker crash, mark the row `unknown` instead of replaying it. The operator must verify the provider's status before deciding whether to send again.

## Privacy, limitations and APIs

Recipient columns and personalized message bodies are stored in the database and are visible only to mailbox managers. Do not upload credentials or unnecessary personal data. XLSX formulas are rejected and exported CSV cells receive formula-injection protection. This does not perform cryptographic verification of PEC signatures or compliant preservation. Campaign attachments, timed scheduling, distributed HA queues and automatic retries are **not** included.

Endpoints: `GET/PUT /api/v1/bulk-campaigns/settings` (admin); `POST /api/v1/bulk-campaigns/preview`; `POST/GET /api/v1/bulk-campaigns`; `GET /api/v1/bulk-campaigns/{id}`; `POST /api/v1/bulk-campaigns/{id}/{start|pause|cancel}`; `GET /api/v1/bulk-campaigns/{id}/export.csv`. Browser mutating calls require CSRF, and backend mailbox permissions apply throughout.
