# 1.0.0 — first stable in preparation

## 1.2.0 candidate

Local candidate with optional ClamAV scanning, passive previews, automatic update checks and an administrative backup reminder.

## 1.1.0 candidate — unpublished

Enable filtering and scoring under **Administration → Spam filtering**. The initial threshold is 6. Choose **Sender email address** to match the original address in rules. Set the HTTPS origin and Firebase client under **Administration → Android push gateway**, then check readiness. Provider deletion pauses when disk monitoring is absent, stale or above 95% usage.

Schema `041_admin_controls` (from 038): take a verified backup and test isolated restore before migration. Enterprise incoming-message discussions allow all effective readers, including readonly users, to comment without gaining other permissions. Encrypted plain text, chronological paging; historical rejection markers reference retained audit records and preserve existing reason visibility. Single reply/reply-all/forward have distinct SMTP events and shared operation identifiers without revealing recipients.

Transport states distinguish ordinary mail, anomalous transport, recognized PEC envelopes, and unclassified data. They are not proof of authenticity. Historical rows remain unclassified until detail rendering or controlled local processing; `python -m app.cli.classify_transport --limit 100` is a candidate maintenance command, using `--after` with its returned cursor, without modifying original EML or a provider. Explicit allow rules take precedence; an administrator may add/remove one exact ordinary-mail sender at instance scope, with no automatic deletion or implicit global learning.

In the mail list, the internal discussion counter shows unread comments from other participants and opens the thread at the first unread comment. Use Actions → Add comment to write from the list. The green shield identifies a recognized PEC envelope and the red shield indicates ordinary email. The colour describes the message type and does not attest signature validity. Anomalous or insufficient evidence retains a text label. In Sent, Reply and Reply all start from the original recipients and require send permission. Configure local lists in Administration → Spam filtering. Reading a message keeps it eligible for IMAP correction. Messages with links or operational changes require manual review.

IMAP: changed connection parameters and reactivation require authenticated LIST; remote drafts remain excluded (not local drafts), junk/trash/ambiguous folders initially excluded. Snapshotted namespaces cannot be silently repointed.

Android gateway: deployment-owned opt-in, no central fallback. Variables: `MOBILE_PUSH_GATEWAY_ENABLED=false`, `MOBILE_PUSH_GATEWAY_URL` (verified HTTPS origin), `MOBILE_PUSH_GATEWAY_PROJECT`, `MOBILE_PUSH_GATEWAY_APP_ID`, `MOBILE_PUSH_GATEWAY_CLIENT_API_KEY` (restricted Firebase client configuration, never a service-account credential). Authenticated discovery returns configuration only when ready and provider identity matches. Saving in Administration overrides environment defaults for API and worker. Old grants cannot be sent to different configurations. Keep disabled until signed APK, independent projects, gateway and images are qualified. The gateway is outside the default stack. Provider payloads remain generic; the app must verify session/ACL and consent before private preview.

Candidate Nginx: 1.30.9; verify image with Trivy, SBOM, licensing and affected regressions. To build remote kit alternatives before checksumming: `python release/publisher/remote_portainer.py local-installation.zip --installation-zip candidate-installation.zip`. Do not modify published 1.0.0 archives. Bind only the Web port to a private host IP, restrict Docker forwarding to the trusted reverse proxy and terminate TLS there.

All changes are candidates: no release, deployment or device/provider acceptance implied.


**Status: private candidate, unpublished.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Functional source derives from the 0.8.3 candidate; 1.0.0 requires new qualification bound to its exact commit and images.

Final interface correction: version 1.0.0 in the shared footer in Italian and English, and a Developed by FDM91 link to the official GitHub profile. No change to APIs, permissions, database or dependencies; differential qualification of the new web image and exact commit identity remains mandatory.

Release QA: align the OpenAPI and health version regression with 1.0.0. The assertions still require the exact candidate version across application settings, OpenAPI and health. No runtime, schema, dependency or UI change; full qualification remains pending.

IMAP interoperability fix: after login accept at most eight complete CAPABILITY replies only when byte-for-byte identical; conflicting or malformed replies block the operation. Only the server-owned transient `\Recent` flag is excluded from proof comparison. UID, UIDVALIDITY, date, size, EML bytes, persistent flags, quota, vault and recent complete restore remain mandatory. Diagnostic Aruba and PosteCert tests deleted and restored only one synthetic EML in newly created folders; this is not worker or modified-candidate acceptance. Two new regressions raise the expected backend gate to 582 passes and six PostgreSQL-only skips recovered in the TLS lab. The offline verifier also accepts pytest's hours:minutes:seconds elapsed suffix without changing counts or requirements. No schema, dependency, API or UI change; retention remains disabled by default and publication blocked.

rclone 1.0.0 security update: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) uses Go 1.27.5, x/net 0.64.0 and x/crypto 0.60.0 to address CVE-2026-97044, 97047, 97048, 97049, 97050 and 97053. Private input-only qualification verified the exact module delta, source and binary govulncheck, Trivy and isolated smoke. Providers, backup format, APIs, schema, configuration and Italian/English strings are unchanged. The final build must verify the installed binary and license, Go inventory, SBOM, full scans and affected backup/restore paths. Retain the prior input and evidence; do not distribute private candidates. Reconciliation of licenses and corresponding sources for the new input, including rebuild/relink where required, remains a publication gate.

## Features and compatibility

- Simplified Personal mode and Enterprise users, groups, assignments and mailbox ACLs.
- Aurora, Bubbles, Eclipse and no motif; light, dark and system themes; Italian and English UI.
- Original PEC archive, IMAP synchronization, SMTP sending, receipts, search, drafts, attachments and audit.
- MFA and passkeys, localized email notifications, browser Web Push and in-app notifications. Native Android push is disabled in 1.0.0; an optional self-hosted gateway is planned for 1.1.0. Interoperability with some Bitwarden Android passkeys remains under review.
- Provider retention and restoration are disabled by default. Do not enable them without provider acceptance, an independent recovery vault and a verified complete restore. No automatic deletion of local PEC.

## Installation and upgrades

No public upgrade path is certified for the first public release yet. Use only the approved version's Compose files, manifest and checksums; never use private images or floating deployment tags. Keep coherent database, EML archive, configuration and keys; verify restoration in isolation. External PostgreSQL requires verify-full TLS. Do not downgrade just the container after a migration.

## Limitations and gates

1.0.0 qualification, Enterprise acceptance, benchmark, DR, security and license review, corresponding-source delivery, live HTTPS documentation and registry digests remain outstanding. No claim of release availability or regulatory compliance. Action history and reply/forward audit improvements are scheduled after 1.0.0.

---

# 0.8.3 — Android push foundation (candidate)

**Historical:** the central-service prototype described in the 0.8.3 notes is not supported by 1.0.0.

**Status:** private development branch; no publication or deployment. Additive migration 036 → 037, no PEC content changes. Android delivery is independent from the local Web Push/VAPID administrator toggle; no Firebase Project ID or key needs to be configured by individual installations. User preferences and Android notification consent remain mandatory. Real delivery is not operational yet: official gateway, contract-2 Android client, Firebase project and end-to-end QA are blocking prerequisites.

## Backend
- `GET /api/v1/mobile/capabilities`: local public discovery without network requests; `push:false` for legacy contract 1, `push_contract:2` announces new protocol. Native passkeys are not enabled by this change.
- `GET /api/v1/mobile/push-status`: valid authenticated session, no impersonation, completed MFA and password change. Returns contract 2 and verified HTTPS gateway availability, positive cache 60s/negative 15s, no credential.
- `PUT /api/v1/mobile/devices/current`: session + CSRF; JSON up to 2048 bytes, exactly contract (2), opaque 43–128 character grant and opaque 32–128 character base64url binding. Legacy raw FCM token body rejected. Verify gateway before locks; recheck user and session after verification. One device/session, at most five active grants/user, same grant/binding idempotent, no local reassignment across users/sessions. Grant encrypted with APP_ENCRYPTION_KEY, hash for uniqueness, expiry bounded by session and grant. Returns binding and expires_at. Audit omits grant and binding.
- `DELETE /api/v1/mobile/devices/current`: unregister current session only, CSRF, queue cascade. Session/user revocation removes device/jobs. Client must clear local binding and request gateway grant revocation when possible.
- Events: new PEC, assignment, sync error and mailbox quota using current in-app/push preferences and effective rights, including controlled mailboxes; platform alerts without a mailbox are not included yet. PostgreSQL outbox indexed by status/time, unique device/notification, SKIP LOCKED claim, default one job per worker cycle, at most three on explicit invocation. Recheck ACL, active user/session/MFA, assignment, preferences, unread status and expiry before I/O. Queue TTL five minutes, 24-hour cleanup. Ambiguous results never blindly retried; in-app record retained. In-flight generic wakeup cannot be recalled, client matches binding and consent. Accepted means gateway acceptance, not delivery.
- Selective backup excludes `mobile_push_devices` and `mobile_push_jobs`; delete them during isolated restore. Schema 036 decoding retained. No automatic downgrade; before upgrade take coherent DB/mail/config/key backup and test restoration. Roll back using coherent pre-upgrade backup, never delete production tables or volumes.

## Central gateway: contract to implement and verify
Fixed public container endpoint https://push.xtrapec.it (service to provision; not verified running). No FCM private key in the installation. Service-account key must remain exclusively in the maintainer's trusted gateway runtime, never in the repository, APK, image or public installation build arguments. Only the maintainer provisions the official Firebase project. No open FCM proxy or arbitrary recipient/payload from installations. Before marking status ready:
1. Official app → gateway: opt-in, Firebase App Check with exact app-ID allowlist and limited-use enrollment tokens (production Play Integrity; isolated test project/identity), one-use FCM token possession challenge bound to random binding and local consent. Only an expected valid challenge can issue a grant. No PEC/origin/account sent.
2. Gateway → app: random revocable grant for one device/binding, at most seven days; renew with proof, revoke on token/instance changes and logout. Store grant hash, encrypted FCM token, binding and expiry; enforce per-device/global quotas, enrollment caps, coalescing and replay protection. No arbitrary send API. Do not trust unvalidated IP headers.
3. App → XtraPEC instance: register only grant and binding over HTTPS, never raw FCM token. Grant restricted to one destination, no Google API access. Copying an image cannot authorize unrelated devices. Protect the grant and never log it.
4. Instance → gateway: GET /v1/status → HTTP 200 exact JSON {contract:2,ready:true} only after configuration/credential preflight/readiness; POST /v1/grants/verify with Authorization Bearer grant and {contract:2,binding} → HTTP 200 {contract:2,valid:true,expires_at:epoch_seconds}; POST /v1/deliver same header/body → HTTP 202 {contract:2,accepted:true}; HTTP 410 {contract:2,code:"grant_revoked"} only for definite revocation. 429/5xx/ambiguous results do not authorize blind retries. Verified TLS, no redirect or ambient proxy, fixed endpoint, timeout (2,4), response <=2 KiB. Never log credentials.
5. Gateway → FCM HTTP v1 using Google Auth/Admin SDK and least-privilege credentials: data-only {type:"xtrapec",binding}, TTL 60s, collapse key; generic text generated locally by Android. Distinguish temporary errors from definite token revocation. Gateway availability affects native push only, not PEC, Web Push, email or access. No PEC data, names, senders, subjects, message/mailbox IDs or instance URLs cross this boundary.
6. Mandatory gateway/app gates: real attestation/possession challenge; negative tests for forged/expired/replayed grants, abuse, quotas, unregister and token rotation; gateway/FCM outage; local/remote revocation; background/Doze/OS permission; cross-user/instance isolation; real PG migration/backup and scans/QA. FCM acceptance does not prove delivery.

FCM itself currently costs nothing on Spark or Blaze (technical quotas apply); gateway hosting and other Google products may cost money. Official references: https://firebase.google.com/pricing ; https://firebase.google.com/docs/cloud-messaging/send/v1-api ; https://firebase.google.com/docs/app-check/custom-resource-backend ; https://firebase.google.com/docs/cloud-messaging/throttling-and-quotas . Android 0.9.1 uses contract 1; a new APK is required, Firebase configuration alone cannot enable it. No credential, live relay or actual delivery attested.

---

# 0.8.2 — Rejected assignment visibility

Development candidate; unchanged schema `036_rule_run_reports`. No new settings, dependencies, volumes or message mutations.

## Operator and administrator
In enterprise mode a rejected assignment remains unmanaged and unassigned. In Inbox (including Unassigned) and message details, administrators and users with effective manage permission on the controlled mailbox see a red **Rejected** badge instead of Unassigned. Hover, use Tab or tap the badge to read the operator's name (current display name, falling back to historical username) and reason. Full action history remains available for long reasons. Name and reason are plain text, not HTML. Ordinary operators never receive the field, including via API; read-only impersonation uses the effective identity's permissions. Shared mailboxes, private mode, receipts, sent mail, managed/spam messages and assigned messages do not show the badge. Reassignment, claim or explicit assignee change clears it; state/label-only rules do not invalidate the rejection. A new rejection shows the latest reason. Returning to unmanaged without reassignment may show it again. No additional workflow state; unassigned filters and counts are unchanged. A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.

## API, confidentiality and performance
`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.

## Verification and upgrade
Use synthetic data to check rejection, administrator/direct and group manager access, operator/Read Only denial, reassignment/clear, retention, IT/EN list and detail, hover/focus/tap and inert text. Retain 0.8.1 images and coherent backup; no DB, network, environment or key changes. Build and test from the separate new SOURCE; do not update Portainer or publish until required gates pass. Application rollback to 0.8.1 does not require schema downgrade if configuration/data remain compatible; evaluate backup and subsequent writes on incident. No Personal, website, demo or NPM changes. Publication and production remain blocked until all gates, including reviewed HTTPS documentation bound to exact commit/digests.

## Changes introduced in 0.8.1 and retained in REV2

Rule and reporting improvements are cumulative. For rejection use only the REV2 procedure above and in the [dedicated guide](assignment-rejection.md).

## Rule editor
Open Rules and select an authorized controlled mailbox. Actions → Edit fills the existing creation card, renames it Edit rule and scrolls/focuses it. Add AND/OR, negate conditions, edit groups, priority and actions in the same form; Save changes preserves the rule identity; Cancel leaves edit mode. Existing server validation remains. Localized descriptions preserve Boolean meaning: NOT(AND) means not all conditions are true, not that all are false.

Message size accepts B, KB, MB or GB, converted to integer bytes: 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Operators: equal (`equals`), greater (`gt`), less (`lt`), greater or equal (`gte`), less or equal (`lte`). Existing byte thresholds and operators retain their meaning; units are UI-only. Active authorized Admin accounts are valid historical rule targets; manual assignment policy is unchanged.

## Run now
1. Select Run now from a rule's Actions. Previously assigned, handled, spam or replied-to messages are protected by default; explicitly opt in to include them. Technical receipts and replies in progress remain excluded. The combined worker must be running.
2. Calculate preview only scans existing inbound messages in the selected mailbox. Progress displays scanned/initial total and matching messages. The initial count is a snapshot; concurrent deletions can reduce the scan. No PEC, assignments or states are changed in preview. Zero matching changes automatically completes, shows a notice and releases the mailbox. Nonempty preview waits for confirmation for up to 30 minutes.
3. Confirm application requires the exact count and rechecks current ACL, rule and per-message state. Execution progress uses changed/skipped/failed outcomes over matching messages. Cancelling does not revert committed changes. Expected per-message errors use savepoints; global errors stop the job. Changed/missing messages are skipped. No PEC sending or mass notification fanout.
4. Bottom-right text badges: running (blue), completed (green), warnings/errors (amber), failed (red), awaiting confirmation, queued, cancelled and expired. Preview cancellation has no message effects. The worker repairs legacy zero-result ready previews; existing 035 executions do not receive fabricated historical reports.
5. Download Excel report is available for new confirmed terminal runs. Native XLSX Summary/Results, run/rule/mailbox references, UTC timestamps, counters, message IDs, outcome/reason/code and unprocessed messages after cancellation/fatal stop. No message body, attachments, subject or sender/recipient addresses. Strings are explicitly text cells, never formulas. Download generated on request, only by run owner with current mailbox permissions, audited and not publicly shared. Terminal jobs expire after seven days; no permanent report archive. Download before expiry and handle the file confidentially.


## Acceptance status

The maintainer reports acceptance of 0.8.2 REV2. This is not a stable publication: see [acceptance and limitations](acceptance.md) and [upgrades](upgrade.md). The portal identifies app version 0.8.2 and source revision REV2 separately.

## Release preparation

Updated IT/EN PWA checks and manual CI dispatch; application behavior is unchanged.

CI now resolves TypeScript from the frontend lockfile for checks launched from the repository root; no application changes.

The PostgreSQL CI smoke test also generates a valid ephemeral key for migration 032 without altering the migration chain.

Made the footer regression check independent of browser CSS serialization: desktop/mobile geometry and a negative control. No application layout changes.

PWA testing now uses a disposable non-incognito Chromium profile; installability remains a mandatory check and application protections are unchanged.

Candidate packaging: Python 3.13 Alpine with constrained dependencies; non-root Web on 8080; non-root PostgreSQL 17 without gosu. No functional changes, schema 036 unchanged. Tests separated from final runtime; new exact CI and security scans are mandatory.


## Central gateway 0.1.0 — candidate implementation

The separate maintainer service is in the server repository under `push-gateway/`; it uses FastAPI, SQLite WAL, Firebase Admin Python 7.8.0 (consumable App Check) and HTTPS FCM HTTP v1. It is not exposed or configured in Firebase. Private build and synthetic-provider CI exercise the protocol, not actual FCM delivery. No sender key is included in images or source.

The official client must obtain a fresh limited-use App Check token for each enrollment request. `POST /v1/enroll/start` and `POST /v1/enroll/confirm` require verified, consumed `X-Firebase-AppCheck`, the exact project app ID and FCM token possession proof. The challenge lasts 120 seconds; the nonce travels only through FCM. A random grant lasts at most seven days, is bound to one binding and token, and replaces the previous grant only after successful proof. Instances receive only grant and binding. Revocation works during Firebase outages. Limits survive restart (15-second coalescing, 4/min and 240/day per token, 120/min and 20,000/day globally including challenges); excess signals are refused, in-app notifications remain. The gateway sends only data-only signals without PEC payloads or arbitrary destinations. In-flight signals cannot be recalled.

Maintainer-only configuration and lab instructions: [Push gateway](push-gateway.md). Android contract 1 is not yet compatible. Central provisioning/readiness flags stay false until verification; no installation-wide Android toggle is added. Gateway storage is separate from customer PostgreSQL/PEC. No publication before scans, real App Check/FCM, Android QA and approval.

## rclone remediation 0.8.3 — private candidate

The backup binary retains rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 and all providers. The private lab's verified patch and locks update x/crypto to 0.59.0, x/sys to 0.50.0, x/term to 0.48.0, x/text to 0.44.0 and x/sync to 0.25.0; legacy OpenPGP is prohibited. The integrated build checks hashes, graph, binary and govulncheck without resolving new versions; CI compares the actual API image binary and repeats smoke, raw Trivy and SBOM. No GUI field, API, schema, permission, configuration or backup format changes; Italian and English UI strings remain unchanged. Before upgrading use only approved images and digest manifests, verify coherent backup and isolated restore, and test actual providers. On failure do not promote the candidate; retain previous image and configuration. The lab passed; the new integrated CI remains unverified. Embedded OpenSSL libraries, QA/DR, HTTPS documentation and approvals remain mandatory gates; no release or deployment is authorized.

## Android passkeys — private 0.8.3 integration

Selectively integrate DAL and native WebAuthn from the previous lab without legacy FCM transport. Two optional environment settings, empty defaults; no migration, dependency or GUI change. Android origin derived only from configured signing certificate, exact HTTPS/RP and Secure cookies; signature, UV, challenge, CSRF, MFA and counter checks unchanged. Public no-store discovery and 404 without association; Nginx forwards exact path. Push contract 2 unchanged. Added HTTP tests with synthetic ES256 and attestations, negative cases and both-factor policy; exact CI result pending. Physical device, HTTPS proxy, review and all release gates remain mandatory. To disable, clear both settings after verifying alternative factors; no automatic passkey deletion.


### API native input lock — private 0.8.3 preparation

The AMD64 API recipe uses the pinned Python base and exact closure of 31 signed Alpine APKs and four Python build inputs for psycopg C 3.3.2. Acquire only exact URLs, byte sizes and SHA256 hashes or reuse identical bytes from the verified archive; no dynamic APK upgrade, alternate version resolution or fallback. Separate builder (56 packages) and runtime (33 packages) stages verify vendor signatures and complete inventories offline, build the wheel with networking disabled, retain libpq 18.7 build/runtime checks and pinned base timezone/CA packages. Normal source builds retain rclone source compilation; the focused private CI reuses the exact qualified binary and repeats smoke, API/PG TLS QA, raw scans and SBOM. This is not final OpenSSL qualification: the candidate hold and all release gates remain active. No UI, IT/EN strings, API, schema, configuration or permissions change. If an official input disappears, stop and recover the same verified bytes, never replace versions or hashes silently. Do not distribute this test build; use approved images and verified backup/rollback only.

### Private 0.8.3 candidate — native integration

The private rootless path integrates signed OpenSSL 3.5.9-r9000, Cryptography 50.0.2 with OpenSSL 4.0.3 and gRPC 1.85.4 with the BoringSSL backport, preserving locked libpq 18.7-r0 and the qualified rclone binary. Effective recipes are generated from the exact source, not experimental images; all input hashes, native/TLS/CMS/CRL tests, QA, Compose, raw scans and SBOMs are mandatory. The actual build has not yet been attested. Publisher remains blocked; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` and `fdm91/xtrapec:X.X.X` are the requested API alias contract to qualify, not monolithic images or already published tags. Approved Compose retains separate API/Web/PostgreSQL images and exact digests. Complete documentation: [docs.xtrapec.it](https://docs.xtrapec.it/).

### Startup and PEC archive encryption — schema 037

Version 0.8.3 requires PostgreSQL schema `037_mobile_push` at startup. The archive guard recognises this revision while retaining authenticated marker validation and refusal of unverified archives, obsolete or unknown runtime schemas. The offline `python -m app.cli.encrypt_pec_archive` converter also recognises revision 037 alongside the explicitly supported earlier encrypted schemas. Never edit `alembic_version` manually, create or remove the marker, or bypass these checks. If conversion is required, verify a coherent backup, stop all writers, perform the dry run and only then follow the documented backup-confirmed procedure. Verify migration, startup, health, integrity and rollback on a clone before production.

## Runtime input update

**Security update 3 December 2026 (private candidate):** signed official Alpine 3.24 inputs, OpenSSL 3.5.10-r0 and BusyBox 1.37.0-r32; Cryptography 51.0.0 with OpenSSL 4.1.1 and pyOpenSSL 26.5.1. Offline replay on the four previous runtimes and Python compatibility probes passed. The new private path freezes SHA256, APK signatures and native payloads, reuses qualified gRPC/BoringSSL, libpq and rclone; it does not reuse obsolete custom libraries. Full new candidate build, CMS/CRL/legacy, PostgreSQL tests, raw scans and QA remain mandatory and not yet run. No functional, schema 037, configuration or data changes. No publication or live update. Custom versions cited historically belong to the previous candidate blocked by the December 3 refresh.

## Legal clarification (documentation, 2026-12-03)

Clarified project independence, no affiliation with third-party marks, provision without warranties within applicable legal limits, and the distinction between the MIT license of original code and third-party component licenses. No functional, schema, dependency or license change; redistribution compliance must still be verified before publication.

## License collection (documentation, 2026-12-03)

Prepared upstream texts and preliminary notices in `LICENSES/` and `THIRD_PARTY_NOTICES.md` for the planned 0.8.3 release; original MIT license unchanged. Transitive dependency license texts, redistribution and corresponding-source duties remain to be verified. No runtime change or release approval.

### Collection for 0.8.3 (2026-12-03)

Collected root license texts of 238 Go modules, all six npm runtime package notices, and installed Python/Nginx notices. The versioned collection retains 328 distinct texts and component/version inventories. LGPL-3.0 `cloudsoda/sddl` statically linked into rclone requires corresponding source and rebuild/relink instructions. Other corresponding-source and native/system license obligations remain to be completed; collection is not redistribution approval. No runtime change.

### Source and notice collection update (2026-12-04)

The 0.8.3 private server candidate now has four locally staged source archives covering 82 exact Alpine runtime/inherited recipe revisions, 238 linked Go modules, retained additional Go build inputs and selected Python/native sources. The isolated rclone rebuild with a modified LGPL-3.0 library passed. A versioned supplemental collection preserves 504 original notice files (728 references) byte-for-byte; the exact upstream http_ece 1.2.1 MIT text is included separately, and et_xmlfile/openpyxl notices are in the supplement. No runtime change or public release. The source archives and notices must be reconciled against the exact first stable 1.0.0 artifacts and actually made available to recipients where required; native/embedded notice review and release delivery remain open.

## Personal mode — simplification in development for 1.0.0

In Personal, mark received PEC handled/unhandled from the list, multi-selection or reader without operator confirmation or mandatory note. SMTP reply does not change the handled state automatically or show a handling prompt; messages can still be marked manually. Drafts are personal, without group sharing; assignment, claim and the corresponding filter do not apply. Audit, ACLs, receipt protection, workflow permissions and reply locks preventing concurrent sends are retained. Enterprise still requires confirmation and an operator note for ordinary managed actions; its existing post-reply workflow is unchanged. No schema change.

### IMAP and SMTP reliability

- Incomplete or ambiguous FETCH responses and EML size mismatches against RFC822.SIZE do not advance the IMAP cursor; import resumes at the same UID. A missing UID is skipped only after an exact search confirms its absence. This also applies to additional and archive folders.
- The send response includes `smtp_refused_count`, the number of recipients refused by the SMTP server; this is not a PEC delivery receipt. The UI distinguishes partial from complete SMTP submissions and advises checking outcomes before retrying, with no automatic resends.

### Draft concurrency

Editing, deletion, attachments and sending serialize operations on the draft row after reply-lock checks. A revision changed during the request returns HTTP 409 without SMTP submission; reload the draft. Adding or removing attachments updates its revision. An error after claiming a send retains the conservative `uncertain` outcome, without automatic retries.


### Pre-stable review — strong authentication (2026-12-04)

Factor changes are serialized per user. After first enrollment, an older session without a verified strong factor must sign in again before changing MFA or passkeys. Enrollment of a genuinely missing required factor remains possible; TOTP confirmation invalidates other pending TOTP setup requests. Removal invalidates outstanding enrollment requests and rechecks the effective policy. No schema migration. Added HTTP and concurrent PostgreSQL regression tests; results pending CI.


### Pre-stable review — LDAP, receipts and push (2026-12-04)

Synchronization requires a complete successful LDAP paged search with a paging control on every page. Referrals, incomplete results, duplicate DNs and missing paging controls block reconciliation without applying changes. Automatic referrals are disabled for bind and search: credentials are never forwarded to unconfigured hosts. If the directory returns references to other naming contexts, narrow the BaseDNs and filters to a scope served by the configured primary/secondary. Verify paging and large groups against a test directory.

The daticert.xml parser rejects DTDs and declared entities at XML parser level regardless of encoding, preserving the 256 kB limit and original EML bytes. Signed receipt matching requires unambiguous references and a recipient: absent values do not establish valid evidence. Android push registration rejects duplicate JSON fields and malformed structures before contacting the gateway. No dependency, schema migration or valid client contract changes.

Synthetic regressions added; CI results pending and actual directory/provider testing remains required.


## Pre-stable review: push delivery

Pre-stable push hardening: Web Push and Android share the current workspace session policy (including password change, remembered-session policy, impersonation and retirement). Web Push claims one bounded job at a time with PostgreSQL row locking and rechecks authorization, visibility and expiry after the committed claim, releasing the transaction before delivery. A generic signal already in flight cannot be recalled. Malformed or interrupted gateway responses are treated as unavailable/unknown, without replay. Real provider tests remain required.


## Pre-stable concurrency review

Further pre-stable concurrency review: Web Push registration is serialized against central configuration and competing registrations; replacement of a session/key binding discards pending/attempting old work. LDAP reconciles only a current configuration and sync snapshot under a row lock; a newer sync or configuration change invalidates older remote results. A post-commit SMTP or database failure returns the durable attempt identifier and uncertainty, never automatic retry; confirmed evidence is preserved, and status persistence is best effort if the database is unavailable.


## Private qualification before 1.0.0

Private pre-1.0.0 qualification: development sources retain internal version 0.8.3. The current backend suite requires 449 passes and exactly five PostgreSQL-only skips; native qualification must run all five (three locking/MFA/passkey concurrency tests and two application concurrency tests), alongside migrations, gateway, TLS/CMS/CRL, Compose smoke and raw scans/SBOM for all four images. No application, dependency or schema changes. This is internal qualification, not a 1.0.0 release; the versioned candidate and all publication, backup/restore, performance, browser and live provider gates remain mandatory.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.

### Private qualification runner correction (2026-12-05)

Private build qualification: drain the full default Docker builder inspection before accepting its driver, retaining `pipefail` and rejection of an unexpected driver or failed inspection. Align the packaging regression with the required 451 backend passes and five PostgreSQL-only skips; the runtime gate is unchanged. No application, schema, dependency, UI, release or production change. Full private build, PostgreSQL, performance and release acceptance remain pending.

### Non-root private qualification fixtures (2026-12-05)

Private build qualification: stage only source-manifest-verified test fixtures under the private run directory, with readable file/directory modes exclusively in that isolated copy. Non-root QA and read-only mounts are unchanged; never relax the checkout or private keys. The synthetic TLS key ownership helper accepts only the exact rootless socket for an approved laboratory profile. No application, dependency, schema, UI or production change; complete runtime qualification and public release remain blocked.

### PostgreSQL QA temporary filesystem (2026-12-05)

Private qualification: provide a bounded, non-executable ephemeral `/tmp` to the read-only PostgreSQL query-contract QA container so pytest file-descriptor capture and synthetic storage fixtures can run. Keep the root filesystem and test mounts read-only, non-root execution, capability restrictions and verified TLS unchanged. No application, schema, dependency, UI, production or release change. Both mode-specific PostgreSQL tests and all remaining release gates must still pass.


New PEC notifications: localized sender/subject email and authenticated Android previews `GET /api/v1/mobile/notification-previews` (no PEC metadata in gateway). See [Notifications](notifications.md) and [Mobile](mobile.md); Android client and runtime QA remain pending.


### Card artwork

Aurora is the default artwork for summary and mailbox cards: five static curves derived from Android geometry. Under Personalization → Personal theme choose Aurora, Bubbles, No theme (previous appearance), or Eclipse, then Save artwork. This personal choice is independent of colors and light/dark/system appearance; an enforced administrator theme uses Aurora. Preview is isolated. The preference does not change PEC data, schema or permissions. Authenticated `GET/PUT /api/v1/branding/card-motif` (PUT with `motif`: `aurora`, `bubbles`, `none`, `eclipse`; response `motif`, `forced`). CSRF-protected write, 403 when enforced, 422 for invalid values. The previous palette contract is unchanged.


### Deep pagination optimization

For PostgreSQL offsets of 10,000 or more without a cursor, the exact count and page reuse a materialized CTE of authorized keys only (ID and timestamp). ACL, filters, ordering, exact total beyond the last page and limit remain unchanged. First pages, cursors and SQLite retain the previous path. Latency must be re-qualified on the candidate with the canonical 500,000-message benchmark; no budget is relaxed.

### Provider PEC retention and restore (0.8.3, private candidate)

Additive migration `038_provider_retention` persists per-mailbox policy, generation and per-location journal with UID/UIDVALIDITY, EML proof, attempt state and restored UID. Policy defaults off. The worker holds the pinned mailbox session lock, reconciles unresolved attempts read-only before ingestion and processes at most one queued or automatic candidate after successful sync. Unresolved APPEND holds mailbox ingestion; restored UIDs require exact evidence and never generate a new message, notification or rule. Independent external archives are excluded.

**Prerequisites and activation:** keep `PROVIDER_RETENTION_ENABLED=false` until the candidate passes all QA gates. IMAP mutations require PostgreSQL. Provision an independent backup key and `BACKUP_ENABLED=true`. Mount independent storage on API and worker (e.g. `/recovery/provider-vault`), set `PROVIDER_RECOVERY_ROOT` to that path; the mount must use a different device from EML storage, owned by the application UID, directory mode 0700 and a 0600 `.xtrapec-provider-vault` marker containing `XTRAPEC-PROVIDER-VAULT-1` plus newline. Separate mounts alone do not prove physical independence: protect both key and vault independently. Deletion also requires `BACKUP_RESTORE_ENABLED=true` and a verified full schema-038 isolated restore from a recent authenticated archive within the preceding 24 hours. An existing disposable lab may be rebuilt without preserving its old state, but remote deletion still requires these safeguards. Do not remove backup or vault access while unresolved operations or PECs to restore exist.

Under PEC Mailboxes → Settings → PEC retention on the provider, an administrator can enable **Delete PEC from server**, enter an integer 0–36500 (0: all previously synchronized messages; N: older than N days), inspect the first 25 potential locations and confirm using a fresh TOTP/passkey. The policy also applies to future eligible messages. The panel and individual message details allow manual deletion requests (enabled policy) and restore requests for deleted locations with preview and one-use strong proof. Previews expire after five minutes, MFA proof within 90 seconds; queued requests are not completed operations. The journal shows actual states, unresolved outcomes and errors. Disabling cancels only unattempted deletion. Never retry an ambiguous operation or edit cursors or journal manually.

Before STORE/UID EXPUNGE, the worker verifies UIDPLUS/IMAP4rev2, account identity, UID/UIDVALIDITY, INTERNALDATE, exact BODY.PEEK bytes and authenticated local EML, saves and reads back an AES-256-GCM .xpr capsule, commits intent before I/O, then rechecks permissions/configuration. No global EXPUNGE/CLOSE or local deletion. Restore uses APPEND (not SMTP), fresh quota across all applicable STORAGE/MESSAGE roots, conservative margin, no exact duplicate, APPENDUID and readback. Quota is an estimate, not a reservation; unsupported, ambiguous or insufficient results block work. Restored positions are excluded from automatic deletion.

Logical backup includes policy and journal in mailbox/message groups; prior backup schemas use the compatibility decoder. .xpr capsules are not part of logical backups. Restored clones disable policies and mailboxes, cancel unattempted work, retain attempted unresolved states as uncertain and invalidate sessions. Roll back via coherent backup and remote-state reconciliation, never automatic downgrade.

**Private qualification:** 119 synthetic protocol, recovery, journal, selector and runtime cases rerun PASS. New HTTP/worker regression and PostgreSQL/TLS tests with two isolated databases, full restore, lock and FK remain to run on OMEN. Expected gate: 580 SQLite passes + six PostgreSQL-only skips (all recovered in dedicated PG checks), with other gates unchanged. Visual QA and authorized provider acceptance remain pending; no public publication or live activation authorized. References: https://www.rfc-editor.org/rfc/rfc4315.html and https://www.rfc-editor.org/rfc/rfc9208.html.
