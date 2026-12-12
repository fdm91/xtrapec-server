# API and tokens

**XtraPEC 1.0.0:** native Android push is unavailable. Do not install or configure a gateway; the central relay is not contacted. Optional self-hosted configuration is planned for 1.1.0. Browser Web Push, in-app notifications, email and passkeys do not depend on this channel. References to contract 2 and the 0.8.3 candidates below are historical, not activation instructions for 1.0.0.

## Integrate with least privilege

From admin token management create dedicated credentials, restrict scope/mailboxes, set expiry if supported, store in secret manager. Never put token in URLs, logs or public scripts. See [endpoint reference](endpoints.md) and instance OpenAPI if exposed/authorized. Do not infer that a UI route accepts tokens. Current bearer scope is restricted by backend policy; do not use historical write scopes. Test successful access and denial on unrelated mailbox. Handle 401/403/404 and pagination; for 429/5xx back off without blindly retrying non-idempotent requests. Revoke token when integration ends.


## Version-specific reference
Instance exposes `GET /api/health`, OpenAPI UI `/api/docs` and schema `/api/openapi.json`; consult the selected installed version. Routes are under `/api/v1`. The source [endpoint inventory](endpoints.md) does not replace runtime OpenAPI or imply anonymous access. Never log real tokens or cookies. Session APIs require authentication, CSRF for mutations and ACL; do not reuse browser cookies as integration credentials.

## External tokens (Enterprise)
In Administration > Integrations create token limited to mailbox and scope, store the one-time value in a secret manager and revoke when unused. `Authorization: Bearer <TOKEN>` on HTTPS only. Since 0.6.0 tokens **cannot read or download PEC content** even though historical detail/EML/attachment routes exist. Test supported external operations with minimal token and test mailbox; mutations return minimal outcomes/metadata and never elevate ACL. Scopes `read` and `download` are denied (403), including label and rule lists requiring `read`. Authorized active mailbox metadata can be listed. Scope `send`: new PEC only, not reply or forward; scope `manage`: management operations supported by the backend. Creator must remain an active, non-disabled admin with no pending password change. Default expiry 90 days, configurable from 1 to 365. Private mode disables token integrations.

```bash
# Replace with a lab host and token; never store real token in command history
curl -fsS -H "Authorization: Bearer $XTRAPEC_TOKEN"   https://pec.example.invalid/api/v1/external/mailboxes
```

Handle 401/403, validation 422, conflicts 409, pagination and limits. Never blindly retry sends or non-idempotent actions. Resolve access errors with least privilege, not unrestricted admin tokens. Update clients and test contracts before schema upgrades.

## Parameters — TokenIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `label` | `str` | `Required` | `min_length=1, max_length=120` | Recognizable token/factor label, not secret value. |
| `mailbox_ids` | `list[str]` | `Required` | `min_length=1, max_length=100` | Authorized/associated mailbox list, verify scope. |
| `scopes` | `list[Literal['read', 'download', 'send', 'manage']]` | `Required` | `min_length=1, max_length=4` | Requested token scopes; check actual supported endpoint limits. |
| `expires_in_days` | `int` | `90` | `ge=1, le=365` | Token lifetime in days; prefer shortest necessary and revoke when unused. |

## Operational references

[API request models](api-models.md) · [Administrative controls and field index](parameter-index.md)

## Integrate incrementally and verify contract

Define use case, Business mode and actually required mailboxes. Check [endpoint reference](endpoints.md) for routes supporting intended authentication. Do not confuse GUI APIs with external token APIs: administrative token is not browser session and does not automatically enable PEC read/download. Create least-scope test token, store secret once in vault and never put it in logs/URL. First test permitted read request with authorized client and inspect status/response; then out-of-scope mailbox and unsupported route, both must be denied. If desired function is unavailable in external contract, do not automate with admin credentials/cookies. Record version, endpoint, minimal payload, error/timeout handling and revocation. Never repeat mutating send request on timeout; reconcile outcome. Revoke test token afterward and verify denial; rotate compromised tokens and review audit.

## Response fields and reports in 0.8.2 REV2

`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` return `can_reject_assignment` for the effective identity and may include `assignment_rejection` with `actor` (string/null) and `reason` (string, 1–1000 characters). The second field is omitted for ineligible messages or unauthorized readers. Absence does not prove no historical rejection exists. Existing `POST /api/v1/messages/{message_id}/reject-assignment` requires session, CSRF and ACL; it is not an external token capability.

`GET /api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=en` (or `it`, default) returns XLSX to an authorized owner of a confirmed terminal job. 409 if unavailable; do not fabricate a report; revoked rights deny access. New status fields: `total` (integer/null legacy), `confirmed_at` (timestamp/null), `failed_count` (integer), `error_code` (string/null), `report_available` (boolean). See [historical runs](rule-executions.md) and [rejection](assignment-rejection.md).


## Android push in 1.0.0

`GET /api/v1/mobile/capabilities` retains `push: false` and compatibility field `push_contract: 2`; authenticated `GET /api/v1/mobile/push-status` returns `{"contract":2,"push":false}`. Valid registrations are rejected with HTTP 503; authentication, CSRF and validation remain mandatory. Authorized push previews return `{"items":[]}` and no new Android jobs are queued. The worker suppresses existing unexpired pending jobs without decrypting grants or contacting a gateway. Local unregistration remains available. No change to schema, browser Web Push, email, passkeys or in-app notifications.

## Android 0.8.3

New /api/v1/mobile/capabilities, /push-status and PUT/DELETE /devices/current routes. Local legacy discovery false with push_contract 2; authenticated session, CSRF for mutations, gateway-verified opaque grant and binding. No raw FCM token, impersonation or arbitrary send API. Full contract, shapes and errors in [0.8.3 notes](release-notes.md).

## Android passkey discovery (0.8.3 candidate)

Public no-store `GET /api/v1/mobile/capabilities`: contract 1, push=false, push_contract=2 unchanged. Passkey=false without valid association; when enabled, passkey=true and additional passkey_package and passkey_fingerprint fields (colon-separated public SHA-256 fingerprint). `GET /.well-known/assetlinks.json` returns a DAL JSON array with get_login_creds relation and one identity, or 404. Discovery Host must match configured RP; no client header authorizes a signature. Existing register/login options and verify endpoints accept the web origin or the exact Android origin derived from the configured certificate; all other WebAuthn checks and policies remain unchanged. Discovery issues no session or grant. See [Mobile](mobile.md).

## Personal PEC handling (1.0.0 development)

`PATCH /api/v1/messages/{id}/state` with `{"state":"managed"}` and `POST /api/v1/messages/batch/actions` with `{"message_ids":["id"],"action":"managed"}` are valid in `private` mode without `note` or `confirmed`. In Enterprise and unknown modes the server still requires `confirmed:true` and a nonblank `note` for `managed` (422). Persisted installation mode is enforced server-side, not supplied by the client. All ACLs, CSRF, batch atomicity, receipt and outbound exclusions remain. In Personal, `state=unassigned` and assignment rejection are denied; available draft-sharing groups are empty and group sharing is forbidden. `manage-after-reply` remains compatible but is not called automatically by the Personal frontend.

### IMAP and SMTP reliability

- Incomplete or ambiguous FETCH responses and EML size mismatches against RFC822.SIZE do not advance the IMAP cursor; import resumes at the same UID. A missing UID is skipped only after an exact search confirms its absence. This also applies to additional and archive folders.
- The send response includes `smtp_refused_count`, the number of recipients refused by the SMTP server; this is not a PEC delivery receipt. The UI distinguishes partial from complete SMTP submissions and advises checking outcomes before retrying, with no automatic resends.

### Draft concurrency

Editing, deletion, attachments and sending serialize operations on the draft row after reply-lock checks. A revision changed during the request returns HTTP 409 without SMTP submission; reload the draft. Adding or removing attachments updates its revision. An error after claiming a send retains the conservative `uncertain` outcome, without automatic retries.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.


New PEC notifications: localized sender/subject email and authenticated Android previews `GET /api/v1/mobile/notification-previews` (no PEC metadata in gateway). See [Notifications](notifications.md) and [Mobile](mobile.md); Android client and runtime QA remain pending.


### Card artwork

Aurora is the default artwork for summary and mailbox cards: five static curves derived from Android geometry. Under Personalization → Personal theme choose Aurora, Bubbles, No theme (previous appearance), or Eclipse, then Save artwork. This personal choice is independent of colors and light/dark/system appearance; an enforced administrator theme uses Aurora. Preview is isolated. The preference does not change PEC data, schema or permissions. Authenticated `GET/PUT /api/v1/branding/card-motif` (PUT with `motif`: `aurora`, `bubbles`, `none`, `eclipse`; response `motif`, `forced`). CSRF-protected write, 403 when enforced, 422 for invalid values. The previous palette contract is unchanged.


### Deep pagination optimization

For PostgreSQL offsets of 10,000 or more without a cursor, the exact count and page reuse a materialized CTE of authorized keys only (ID and timestamp). ACL, filters, ordering, exact total beyond the last page and limit remain unchanged. First pages, cursors and SQLite retain the previous path. Latency must be re-qualified on the candidate with the canonical 500,000-message benchmark; no budget is relaxed.

## Administrative provider retention API (private 0.8.3 candidate)

Base `/api/v1/mailboxes/{box_id}/provider-retention`. All routes require a strongly authenticated administrator; POST requires CSRF. GET returns policy/generation, recovery blockers, potential candidates and journal; optional `message_id`, `offset`, `limit`. POST `/preview` with `action` (`provider-policy`, `provider-delete`, `provider-restore`) and current `generation`; policy requires boolean `enabled`, integer `days` 0–36500; delete requires `message_id`, `source_key`, `validity`, `uid`; restore requires `entry_id`. Preview returns opaque `target_id` valid five minutes and sample/location. POST `/begin` with `action,target_id`; `/verify` with same fields plus `challenge_token,method,code` (TOTP) or `credential` (passkey); `/confirm` with `action,target_id` and one-use `X-XtraPEC-Admin-Proof` header. Never log or persist these tokens. 409 on stale revision, identity, lock or recovery, 403 on authorization/proof. Confirmation records policy or queues work, not remote success; read GET. HTTP routes never mutate IMAP; see [IMAP](imap.md) for runtime checks.
