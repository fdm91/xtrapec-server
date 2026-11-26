> **RC6 (development):** [Rules, search, notifications and account recovery](account-recovery-040rc6.md). Schema 029, guarded recovery, public release not approved. Older conflicting instructions are historical.

> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

> **Current 0.4.0-rc.1:** [development source, collaboration and PST](collaboration-040rc1.md). Do not deploy. RC2 publication paused; older instructions historical. Synthetic demo before stable.

> **Current status — 0.3.0-rc.2 release candidate, not stable:** beta.30 agreed checks passed 11/11; fresh RC1 QA, security review and approval required. See [updates and compatibility](upgrades-rc1.md). Prior version instructions are historical.

## Beta.25 — Notifications and log policy

GET `/api/v1/notifications?offset=0&limit=25` returns `items,total,unread`, page size 1–100. DELETE `/api/v1/notifications/{id}` (404 if not owned/visible), DELETE `/api/v1/notifications` (count), POST `/api/v1/notifications/read-all` (count). DB ACL before paging, logical in-app dismissal, CSRF; no queue deletion. Admin GET/PUT `/api/v1/log-policy`, POST `/api/v1/log-policy/test` (CSRF for writes): `retention_days` 0 or 184..36500, `enabled`, `host`, `port`, `transport` tls/tcp. Destination change with backlog 409; transport probe only. `/operations/health` adds `log_delivery`, keeps legacy database API field without GUI tile.

> **0.3.0-beta.24 — Development preview.** PATCH /mailboxes/{id} with active only for dedicated action; before/after audit. GET/PUT /platform-extras do not expose or accept donation_url (422 if supplied). Admin POST /platform-extras/reputation-test accepts reputation_enabled, reputation_allow, reputation_block, sender and returns decision/match without mutation. Receipt check revalidates stored EML hash; ACL unchanged.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: personal acknowledgement endpoint removed, historic rows retained. Admin GET/PUT `/client-ip/settings`, POST `/client-ip/test`, GET/PUT `/platform-extras`; GET `/bulk-campaigns/availability`; POST `/browser-push/dismiss-prompt`; PATCH `/access-groups/{id}`, GET members and paginated summary. Disabled mailboxes denied by API; receipt verification returns historical/evidence_time, not exact signing time.

---

> **Beta.22 (development preview)** — Personal Security, sessions and sign-in email, unified route titles, hover help and shared spacing. Schema 020. Full acceptance and RC1 gates remain open. Older sections are historical.

GET /api/v1/auth/login-options (public, no-store) returns remember_enabled and remember_default. POST /auth/login accepts boolean remember_me; challenge preserves choice and server checks policy again. Admin GET/PUT /auth/session-policy: duration_minutes integer 1–43200, remember_enabled, remember_default (requires enabled). GET /auth/sessions?offset=0&limit=20 (max 100) returns items/total of own unexpired sessions with no secrets. DELETE /auth/sessions/{id} revokes another owned session only (404 foreign, 409 current); POST /auth/sessions/revoke-others revokes others and login challenges. Authenticated writes require CSRF. Use logout for current. Audit auth.session_policy_changed/auth.session_revoked/auth.sessions_revoked.

---

> **Beta.19 update:** [theme, integrations, campaigns and test limits](integrations-030b19.md). Conflicting descriptions of previous betas are historical.

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


> **Beta.16 — current update:** Mailbox-role endpoints, grant role_id/download/workflow, cache revocation and external manage scope. PEC read_filter returns 422; use state. [Full guide](identity-roles-030b16.md).

### Beta.13 folder/archive endpoints

## Beta.14 endpoints — labels and filtering

`PATCH /workflow/mailboxes/{box_id}/labels/{label_id}` changes color (`#RRGGBB`) with manager privileges. `POST /mailboxes/{box_id}/folders/{folder_id}/labels/reconcile` returns `renamed`, `linked` and `collision` for bounded label reconciliation. `GET /messages` adds `label_id`, `label_state=with|without`, `sender`, `recipient`, `subject`, `source=xtrapec|provider`. `GET /drafts` adds `mailbox_id`, `q`, `attachments=with|without`; `GET /bulk-campaigns` adds `q`, `status` and `mailbox_id`. Authorization is evaluated before SQL pagination.

Admin folder discovery: `POST /mailboxes/imap/discover`, `GET /mailboxes/{id}/discover`; independent archive configuration: `GET/PUT/PATCH /mailboxes/{id}/archive`, `GET /mailboxes/{id}/archive/discover`, `POST /mailboxes/{id}/archive/folders`. Archives are IMAP only and scoped one-to-one.

### API 0.3.0-beta.12 — quota and email preferences

- `POST /api/v1/mailboxes/quota/refresh` (admin + CSRF) enqueues bounded IMAP checks; `GET /api/v1/mailboxes/quota/summary` is admin-only and `/quota/visible` returns permitted mailbox snapshots.
- `GET /api/v1/notifications/email-preferences` reads user/email channel flags and mailbox overrides; `PUT /api/v1/notifications/email-preferences` sets independent personal flags for new mail, assignments, sync errors and quota warnings. `PUT /api/v1/notifications/email-preferences/mailboxes/{box_id}` sets `new_mail` and `assigned` only for authorized mailboxes. Effective admin-side SMTP availability always overrides user flags.
- `POST /api/v1/notifications/read-all` marks currently visible authorized notifications as read.
- `GET /api/v1/auth/policies/users/{user_id}/effective` (admin-only) reveals the computed global/user/group strong-auth requirement and admin floor.
- Additive schema `012_email_preferences_quota_jobs`: per-user and per-mailbox email prefs, scoped outbox IDs, notification visibility and quota refresh states. No PEC EML/IMAP cursor rewrites.


---

> **Beta.11 endpoints:** `can_bulk_send` in mailbox user/group grant payloads; independent `send` plus `bulk_send` authorization on `/bulk-campaigns`, POST `/contacts/resolve` private user contacts (max 250), GET `/mailboxes/quota/visible` limited to readable mailboxes.

## Beta.10 API — bulk campaigns and strong-auth policies

Bulk campaigns expose `/api/v1/bulk-campaigns` with `settings`, `preview`, `start`, `pause`, `cancel` and per-campaign `export.csv`. Admin policy routes: `GET/PUT /api/v1/auth/policies`, `PUT /api/v1/auth/policies/users/{id}`, `PUT /api/v1/auth/policies/groups/{id}`. Backend enforces mailbox permissions, admin role and CSRF. See [Campaigns](bulk-campaigns-030b10.md) and [Policies](strong-auth-policies-030b10.md).

> **0.3.0-beta.9 development update (24 November 2026):** opt-in read-only IMAP Sent/archives, multiple user/group assignments, independent system SMTP alerts, quotas and LDAP safeguards are implemented in source. See [Enterprise operations](enterprise-operations-030b9.md) for API, safety and limitations. **Not deployed; live integration tests pending.** Previous sections document earlier releases.

# API reference

**0.3.0-beta.3 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

The live OpenAPI definition is at `/api/openapi.json`; interactive API docs at `/api/docs`. Session authentication requires CSRF for mutative actions. Administrative API tokens under `/api/v1/external/*` use Bearer authentication and per-mailbox scopes.

Message listing (`GET /api/v1/messages`) accepts `direction`, `mailbox_id`, `q` (subject/sender/recipients/indexed body), `state` (workflow), `delivery_status` when direction is outbound, `from_date` and `to_date` (YYYY-MM-DD, inclusive in Europe/Rome), `read_filter` (`read`/`unread`), and `include_receipts` (defaults to false for inbound). All filters operate server-side before count/pagination and respect mailbox-level access.

`GET /api/v1/messages/{id}` includes `is_pec_transport`, `original_subject`, `original_sender`, `original_recipients`, `original_cc` and the display `body_text`. Original transport EML and attachments can be downloaded from the existing audited endpoints. No schema changes are required for 0.3.0-beta.1. See the Italian API reference for the full list of previously available operations.


## Beta.4 — identity API

New admin resources `/api/v1/access-groups`, `/api/v1/access-groups/{id}/members/{user_id}`, `/api/v1/access-groups/{id}/mailboxes`, `/api/v1/ldap/settings` and `/api/v1/ldap/sync`. CSRF and completed MFA are required for admin writes.

## Beta.5 API

`PATCH /api/v1/messages/{id}/state` requires confirmation and a note for managed status; `POST /api/v1/messages/batch/actions` validates all selected messages; `GET /api/v1/messages/{id}/history` returns authorized event history. Shared labels use mailbox mappings.

## Beta.6 - new APIs

`GET /api/v1/messages/{id}/conversation` returns accessible normalized-subject matches across Inbox/Sent. `POST /api/v1/messages/batch/actions` accepts 1-250 records subject to permissions and required notes. `GET /api/v1/audit/export.csv` supports `user_id`, `message_id` and repeated `mailbox_ids` (up to 100). Grant list endpoints support search/pagination and explicit revocation. Sanitized `body_html` may appear in message details.

## Beta.7 — selected EML ZIP export

`POST /api/v1/messages/export/eml.zip` uses an authenticated session and CSRF header with JSON `{"message_ids":["<UUID>","<UUID>"]}` (1–50 unique IDs). All messages are read-authorized before any ZIP is assembled; 403 for any unauthorized message, 404 for missing originals, 413 above 100 MiB uncompressed, 422 for invalid input. Returns a ZIP of original EMLs, `Cache-Control: no-store`, with per-file and aggregate download audit; does not modify IMAP flags or original files.


## Beta.15 — Personalization and Design Policy

Authenticated `GET /api/v1/branding` returns `{revision: string|null}`; `GET /api/v1/branding/logo` returns PNG or 404. Admin+CSRF `PUT /api/v1/branding` accepts JSON `image_base64`; `DELETE /api/v1/branding` restores original. Static raster only; 1 MiB, 1600×600. Audit actions `branding.logo_updated` and `branding.logo_reset`.


> **Beta.17 — Mobile/PWA:** responsive record cards at <=768 CSS px, shared collapsible filters with 16 px separation, HTTPS online-only PWA, official icon, default touch zoom restriction with local accessibility preference. No API/ACL/schema changes. See [mobile guide](mobile-pwa-030b17.md) and QA; full build and device verification pending.


- [Advanced PEC and theme API](advanced-pec-030b18.md)

## Beta.26 update — Selective backup and recovery

Integrated Administration backup/restore with 12 categories, local/remote destinations, scheduling, retention and monitoring; disabled by default. Restore only to isolated clone with recent MFA/passkey and compatibility checks, no replay. Separate encryption/recovery key; preserve app key, independent external copies and native backups. Actual provider, PostgreSQL and DR tests remain required. [Full guide](backup-restore-030b26.md).


**Beta.29:** see [Hardening, acceptance and disaster recovery](security-hardening-030b29.md). No PEC workflow change; QA candidate not approved for deployment.

## Beta.30 update

[External PostgreSQL, version information and host storage monitoring](features-030b30.md). QA candidate, do not distribute; additive schema 024, security gate remains blocked.
`GET /api/v1/release` reads metadata/cache; `POST /api/v1/release/check` requires completed session and CSRF. Admin `GET /api/v1/operations/health` includes host_storage with state, checked_at, filesystems, unavailable_roles and database_mode. No configuration mutation.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.

[Impersonation endpoints](impersonation-040rc3.md) require a valid admin session, CSRF, fresh strong proof, explicit context and a read-only allowlist.


> RC5 (development): permanent first-run mode, private mailbox ACLs, migration 028, contact conversations and All default. See [RC5](installation-modes-040rc5.md).


> 0.6.0: see [Changes 0.6.0](changes-060.md) for new policies, encryption, API compatibility and mandatory migration.


## 0.7.0 update

See [0.7.0 changes](changes-070.md) for compact lists, mailbox signature distribution, fresh administrative proof and encrypted backup compatibility.


### 0.7.1: restricted sessions and signatures

Authentication responses expose `password_change_required`. When true, workspace APIs return 403; `POST /api/v1/auth/password` requires CSRF, completed MFA and a different `new_password`. Signature selection GET returns null default_id when forced_id exists; PUT returns 403. Administrative mutations still require fresh bound proof.


## 0.8.0 update

See [rules, LDAP, assignments and compatibility](changes-080.md) for new behavior and acceptance limits.

`POST /api/v1/ldap/test` (admin), `POST /api/v1/messages/{id}/reject-assignment` (`{"reason":"..."}`), `POST /api/v1/workflow/mailboxes/{box}/rules/{rule}/preview` (`{"include_processed":false}`), `GET /api/v1/workflow/mailboxes/{box}/rule-runs/latest`, `POST /api/v1/workflow/mailboxes/{box}/rule-runs/{id}/confirm` (`{"expected_count":123}`), `POST /api/v1/workflow/mailboxes/{box}/rule-runs/{id}/cancel`. Existing UI session/CSRF/ACL, mailbox and owner scoped; preview/confirm HTTP 202, stale plan/count 409, unauthorized 403/404. Rule `stop_processing` bool default false and message `can_reject_assignment` bool. No new external token capability.


## 0.8.1 update


Existing `/api/v1/workflow/mailboxes/{box_id}/rules/{rule_id}/preview`, `/rule-runs/latest`, `/rule-runs/{run_id}/confirm` and `/cancel` (relative to mailbox) retain their contract. Additional fields: `total` (integer or null for legacy), `confirmed_at` (timestamp/null), `failed_count` (integer), `error_code` (code/null), `report_available` (boolean). New GET `/api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it|en` (default it), session and run authorization; 409 if unavailable. `completed` with failures means completed with errors; `failed` indicates job stopped. No automatic replay. Additive `036_rule_run_reports` from `035_rule_runs`: four columns and `rule_run_results` table; no PEC rewrite. App backups accept compatible schema 035 and exclude transient jobs/reports, which are cleared on restore. Coherent physical backups include jobs. Finish/cancel active runs before freezing. No automatic downgrade; restore coherent data/images/config/keys and reconcile subsequent writes/sends.



## 0.8.2 update

`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.



### 0.8.2 REV2 — rejection eligibility

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded. `can_reject_assignment` and the existing POST reject-assignment endpoint share the same eligibility; HTTP 409 for an active lease, 403 for forbidden rejection. No database or ACL expansion.
