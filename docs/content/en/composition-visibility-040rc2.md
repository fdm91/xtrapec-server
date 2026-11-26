> **RC4 development:** see [0.4.0-rc.4 acceptance fixes](acceptance-fixes-040rc4.md) for effective assignments, focused dialogs, historical replies and settings search. Schema 027 unchanged; not approved for distribution. Earlier notices are historical.

# HTML composition and sent-mail visibility — 0.4.0-rc.2

**Development checkpoint, do not deploy.** Includes [RC1 collaboration](collaboration-040rc1.md); no separate RC1 build required. See the QA report for actual evidence.

## Composition

Switch between plain text and HTML source. Formatting buttons wrap the selection in bold, italic, underline, paragraph or list markup. Message preview refreshes while typing (350 ms debounce) and includes the selected signature. This is a source editor, not full WYSIWYG. Switching to plain text requires confirmation and removes formatting. Server-side sanitization, 200,000-character input limit, no active content, forms, remote images or scripts; preview uses an isolated sandboxed iframe with no active links or network. HTML mail uses multipart/alternative with plain text derived from sanitized markup and the selected signature appended once. Signatures are revalidated at send time and not frozen into the draft. Existing EML is untouched; client rendering may vary.

## Sent mail and receipts

Controlled mailboxes require mailbox read access plus message-level visibility. Admins and authorized managers can see all. Unrecognized IMAP sent imports without assignments are visible only to them and can be assigned in the list or detail even when already managed. Import never guesses authors or groups; recognized local messages retain assignments. Ordinary new sends persist all active sender groups with read/manage permission on that mailbox. Without eligible groups, only author/admin/manager can see the message. Current group membership and mailbox rights are checked on access; revocation removes derived access. Sharing is not a mailbox grant. Managers can change assignments. No historical backfill.

Replies and same-mailbox forwards automatically share only the sender's eligible groups explicitly assigned to the original. Personal replies are not shared with unrelated groups. Cross-mailbox forwards, forwarded receipts and unknown reply references remain private by default. Forward-source references on drafts are immutable; source ACL is rechecked. Claim rights do not expose sent mail. Full-access mailboxes retain normal read visibility.

Linked receipts follow the corresponding sent message ACL in controlled mailboxes; unlinked receipts are manager/admin only. Stale receipt assignments cannot override it. Shared server predicate governs lists, detail, search, downloads, threads, counts and notification visibility. Explicitly delegated administrative integration tokens retain their mailbox scope; they are not operator sessions. Revocation cannot retract previously downloaded or externally delivered data. Correlation is not legal validation.

## API, installation and upgrade

Authenticated CSRF-protected `POST /api/v1/composition/preview` accepts mailbox_id, body, optional body_html and signature_id; returns sanitized body_text/body_html, with no save/send. Optional body_html and forward_message_id on send/draft payloads; forward requires permission and current source visibility. Plain-text clients remain supported. Additive `026_html_composer` migration from `025_collaboration`, two nullable draft columns; existing message assignment tables are reused. Backups 023/024/025 readable with explicit defaults. No new required environment variables, volume, key or cursor changes. Test on a clone with coherent DB/EML backup, validate upgrade and ACL before approved cutover, never blindly downgrade. Publication requires a fresh security gate and explicit approval.

## Acceptance still required

Exercise two users, distinct/overlapping groups, new sends, personal/group replies, cross-mailbox forwards, unknown IMAP imports, assignment/revocation, search/detail/thread/EML/attachments/receipts/notifications. HTML/plain conversion, signature, reopened draft, special characters, malicious markup, preview and MIME; actual responsive bilingual SPA. Real concurrent PostgreSQL, real PST and fresh scans are pending. Synthetic demo before stable, no live mail.
