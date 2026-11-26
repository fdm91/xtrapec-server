> **0.3.0-beta.24 — Development preview.** Local sender preview uses the ingestion classifier, allow overrides block, no external queries. Exchange OAuth2 token type/characters and TLS enforced, no Basic fallback; system notifications only, real tenant test required. Campaign EML binding/CAS and historical receipt evidence recover uncertain bookkeeping without sending.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 Exchange Online app OAuth2 SMTP (SMTP.SendAsApp, registered Exchange service principal, authorized sender, fixed STARTTLS 587); existing Graph/relay unchanged. Push reminder with account opt-out and Preferences route. Disabled mailbox token ACL and global bulk hidden, bounded reconciliation without replay.

---

# Beta.19 — Full theme, integrations and campaigns

Development source preview, not deployed or published. Build and test on a clone first.

## Personalization and administration

Choose XtraPEC, Ocean, Forest, Plum, Slate or Custom. Primary/accent colors derive the main page background, surfaces, navigation, header, text, borders and controls in both light and dark modes; semantic status colors remain distinct. A sandboxed synthetic portal/sign-in preview sits beside the editor (below on narrow screens), with system/light/dark selection and no effect until Save. Login follows the administrator's mode, signed-in users retain their personal mode. Footer uses the shared secondary text color. Administration and Preferences use initially collapsed sections. Touch viewport requests fixed scaling without any in-app zoom option; browsers and OS may override. Desktop zoom remains available.

## Campaigns

Import up to 2,000 distinct recipients (CSV/XLSX/text), use `{{column}}` templates. Attach a common file by leaving recipient empty or specify the exact imported PEC address for an individual attachment. Up to 100 files, 20 MB per campaign, five attachments per recipient. Server validates associations before saving; attachments persist in the database and backup. Preview, save draft, optionally select a local date/time, explicitly confirm. API accepts timezone-aware ISO 8601, stores UTC. No starts before the due time; pause/cancel stop new attempts, not already started submissions. One worker, separate PEC per recipient, isolated attachments, no automatic retry for uncertain outcomes. Review individual statuses and receipts. Advanced ambiguous-outcome reconciliation remains open.

## Shared company contacts

Disabled by default. Admin maintains the directory and enables read access to authenticated users. All shared fields including notes and telephone become visible, so do not store confidential notes. Non-admins read only. Private contacts are never shared; they take precedence when the address matches an entry in the shared directory.

## System email: SMTP, Exchange and Graph

SMTP retains its behavior. Exchange uses an authorized SMTP TLS/STARTTLS relay, not EWS or deprecated Exchange Online Basic authentication. For Microsoft 365 select Graph, enter Entra tenant ID, client ID, secret and sender mailbox. Use a dedicated app with narrowly scoped application send permission; coordinate Exchange Application RBAC and avoid unnecessary tenant-wide grants. Secret encrypted and not returned. Fixed HTTPS client-credentials token endpoint and `POST /v1.0/users/{sender}/sendMail`; HTTP 202 is request acceptance, not delivery. Use the admin test button before enabling notifications. PEC SMTP is unchanged. Microsoft references: https://learn.microsoft.com/graph/api/user-sendmail and https://learn.microsoft.com/exchange/permissions-exo/application-rbac. Real tenant/provider validation pending.

## Web Push

Admin enables and supplies an email contact; VAPID key generated and encrypted. Operators explicitly consent in Preferences > Notifications and register a browser/device. Requires HTTPS, active service worker, supported browser/OS. Subscription tied to session; renew after expiration/logout when necessary. Five devices per user; disabling centrally revokes subscriptions. Exact allowlisted FCM/Mozilla/Apple HTTPS endpoints, no redirects. New-mail generic notifications only, no sender, subject, mailbox or identifiers. Durable queue rechecks session, MFA policy, ACL and assignment; five-minute queue expiration, provider TTL 60 seconds, no automatic replay. No offline mail caching/queue. Actual device/provider testing pending.

## Session-authenticated API (CSRF for writes)

- `GET /api/v1/contacts?scope=personal|shared|all` (`all` bounded autocomplete); `GET/PUT /api/v1/contacts/shared-settings`, `POST /api/v1/contacts/shared`, `PATCH/DELETE /api/v1/contacts/shared/{id}`; admin writes for shared resources.
- `POST /api/v1/bulk-campaigns/preview` and `POST /api/v1/bulk-campaigns`: optional `attachments` with `filename`, `content_type`, `content_base64`, nullable `recipient_email`; start at `POST /api/v1/bulk-campaigns/{id}/start` with `confirmed: true` and optional timezone-aware `scheduled_at`. Mailbox bulk permissions retained; no new external-token scopes.
- `GET/PUT /api/v1/system-mail/settings`: `provider`, `graph_tenant`, `graph_client`, write-only `graph_secret`, backward-compatible SMTP. Admin `/test`.
- `/api/v1/browser-push/settings` GET/PUT admin, `/status` GET and `/subscribe`/`/unsubscribe` POST for authenticated session. Public VAPID key/status only.

## Upgrade and remaining work

Additive `017_integrations_campaigns`; new `pywebpush` dependency. Keep coherent DB+EML backups, Fernet key and prior images. Test restore, PostgreSQL clone migration, full Docker/SPA and real providers. Remaining: PEC trust/revocation/signing time, exact nested MIME and original forwarding, historical and uncertain reconciliation, advanced spam, scaling and public release. See [roadmap](roadmap.md).
