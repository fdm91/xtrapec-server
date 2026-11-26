> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

# Collaboration and historical archives — 0.4.0-rc.1

**Development source, not for deployment.** Publication of 0.3.0-rc.2 is paused. These are source-level features, not completed acceptance. Additive schema `025_collaboration` from `024_storage_monitor`.

## Assignment and workflow

Inbox assignment status and user/group names are distinct from workflow status and returned only after ACL filtering. Administrators and mailbox managers can assign operational incoming messages in shared and controlled mailboxes, only to principals with read access; the existing rule against new individual assignments to global administrators is retained. Technical receipts cannot be assigned. Add label remains separate. Unassigned filters unmanaged operational inbound messages without assignees in managed controlled mailboxes, excluding handled messages. Self-claim is an explicit opt-in permission, not access to messages already assigned to others.

## Composition and permissions

Reply-only (`can_reply_only`) requires read access, allows only visible original replies, no new message or forward. The verified original sender is the sole, non-removable To recipient; additional Cc/Bcc are allowed under policy. Reply all adds original visible To/Cc to Cc, excluding duplicates, mailbox address and original Bcc. Full send/management and reply-only are incompatible across direct/group grants; external LDAP conflicts are restricted at runtime and must be reviewed. `can_claim_unassigned` is independent. Bcc denial at any user, active group or mailbox overrides an allow. Server-side checks cover draft and send/API paths; tokens never elevate rights. Bcc is not serialized in MIME headers. Legacy grants are retained, new restrictions default off, Bcc allowed and personal signatures disabled by default.

Administration > Composition manages multiple named signatures for a mailbox, user or group. Sanitized HTML has no remote resources or scripts; a plain-text alternative is generated. Select an available signature in the composer; it is reauthorized at send time, not frozen into a draft. The administrator can allow personal signatures in Personalization globally. HTML preview is inert source text; actual UI and MIME acceptance pending.

## Reply leases and drafts

Controlled-mailbox replies use a PostgreSQL message-row lock and persistent session-bound hashed token. Renew every 30 s; idle TTL 120 s, capped by session expiry. Normal close releases; logout/revocation/expiry invalidate idle leases. Inbox refreshes periodically; message drawer polls the status every 10 s. Red lock icon and accessible operator name disable both reply actions. A lease never grants access. Durable in-flight state protects SMTP attempts; never retry uncertain sends automatically. Audited administrative force release requires verification of no actual send and cannot override in-flight grace of 900 s. Time alone does not prove SMTP has stopped. Real concurrent/fault acceptance is pending.

Reply drafts can be private or shared with an eligible group (assigned/manager group for controlled mailboxes). Original message ACL is still required. Only owner can change sharing/delete; members with appropriate rights can read/edit/resume. Revocation removes group visibility. No implicit reassignment of drafts or automatic sending.

## Identity retirement

Deletion is logical, retaining identity IDs, audit and managed history. User credentials/sessions/tokens are disabled or revoked. Preview counts per mailbox, select an authorized replacement or Ignore, then explicitly confirm fingerprint-bound work set. Ignore removes only retired assignee on unmanaged PEC; other assignees/history remain. Initial atomic limit 10,000 messages; larger workloads need an assisted procedure. Do not reactivate retired LDAP identities; live concurrency/LDAP validation pending.

## Optional PST import (CLI)

Set private host directory `PST_IMPORT_ROOT`; optional `compose.pst.yaml` mounts it read-only at `/imports/pst` in API. Do not deploy this checkpoint. On a separate offline parser host with no application secrets and quota-limited scratch disk, install distro-supported `readpst`. Preserve original PST and run `python3 scripts/stage_pst_040.py --root /private/path --pst archive.pst`. The converter emits `pst-<sha256>/eml`, manifest and folder list. Keep source/staged files immutable. Supply an explicit complete JSON mapping such as `{"Inbox":"inbound","Sent Items":"outbound","Deleted Items":"skip"}` using actual folder names.

On a future migrated isolated instance, first dry run: `python -m app.cli.import_pst --sha256 HASH --mailbox-id UUID --mapping /imports/pst/map.json`. Only after validation, coherent DB/EML backup, sufficient disk and no mailbox sync conflict, use `--apply` with PostgreSQL. No automatic startup import. The durable archive/entry ledger is included in data backups, binds archive hash, manifest, target mailbox and direction map. Same archive or same-byte mail within mailbox/direction is not reinserted; commits per item allow resume. Renaming does not bypass identity. Deletion does not remove ledger. Reserialized PST/EML semantic equivalence and later IMAP UID dedup are not guaranteed. Imported history is handled by default with no new-mail rules, notifications or sends. Reconstructed PST EML is labelled, not original cryptographic evidence; reconstructed receipts remain unlinked observations. Preserve original PST. Real readpst/PST acceptance not performed; only synthetic staged EML tested.

## Late receipts and compatibility

Native receipts and imported sent records trigger conservative mailbox-scoped exact ID/recipient correlation and EML hash checks; no subject matching or SMTP status regression over observed receipt status. Reverse lookup bounded to 250 per message; existing reconciliation CLI can process remaining unlinked observations. No legal proof claim. Additive migration 024→025, old backup defaults tested synthetically, preserve data/keys/cursors/volumes/network. No blind downgrade, no reuse of old security attestations for changed images.

## API and QA

`GET/PUT /api/v1/composition/bcc/{kind}/{id}`; scoped `/api/v1/composition/signatures`; `GET/POST /api/v1/retirement/{kind}/{id}`; `GET/POST/PUT /api/v1/messages/{id}/reply-lease`, POST `.../release`, `.../force-release`, `POST /api/v1/messages/{id}/claim`; `/api/v1/drafts/share-groups/{message_id}`. Draft/send fields `reply_message_id`, `reply_token`, `signature_id`, draft-only `shared_group_id`. Mutations require authenticated session/CSRF and effective rights, no secrets in audit. Runtime OpenAPI validation pending.

Before stable: separate repeatable rich synthetic demo, realistic roles, mailboxes, ACLs, assignments, leases, drafts, campaigns, signatures, mock receipts/audit; no real customer data, credentials or mail egress. Not yet implemented.


**0.4.0-rc.2 (development):** [HTML composition, sent visibility, receipts, API and upgrade](composition-visibility-040rc2.md). No approved deployment or publication.
