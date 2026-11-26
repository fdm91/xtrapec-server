# Acceptance fixes — 0.4.0-rc.4

Development checkpoint, 2026-11-25. Not approved for distribution.

## Workflow

- Retired users and groups are excluded from current assignments in the list, details, conversations and read APIs. Historical assignments on handled and sent mail and the audit trail are preserved. Other assignees remain. Unmanaged mail with only retired assignees becomes available for assignment/claim under existing ACLs; handled messages are not reopened. No bulk history deletion or schema migration.
- The Actions menu opens focused assignment, history and conversation dialogs rather than the full message reader. Existing state/label/reply/forward/download actions remain. Related messages open the reader only when explicitly selected.
- The composer and reader share the wide drawer (1240 px maximum on desktop, responsive on mobile). Assignee names appear in the shared accessible help tooltip on hover, focus and touch; activating it does not open the message.
- Global sidebar search indexes sections and 279 settings labels in 30 groups in Italian and English, with accent-insensitive matching and aliases (LDAP, MFA, XFF, SMTP). Results respect accessible navigation and feature flags, open the relevant page, expand disclosure panels and highlight the rendered label. Conditional/dialog-only controls may require manually selecting the mailbox, profile or mode; search navigates but never triggers actions. No configuration values, credentials, email contents or private data are indexed. Maintain the static catalogue alongside UI changes.

## Historical replies

Extract the single valid From address and original Message-ID from the nested PEC message (or unwrapped original EML), never substitute the provider envelope sender or client input. Verify an existing EML digest, reject missing/altered/ambiguous files and transport envelopes without a valid original. For pre-hash historical mail, full-send users only may reply after parsing and syntax validation; show an explicit integrity warning, never fabricate historical hashes. Reply-only authorization still requires a matching stored digest; no privilege expansion. Origin and permissions are rechecked at send time. Reply-all excludes the duplicate sender and original Bcc recipients. The actual failing private EML was not inspected, so its specific root cause is not confirmed.

## Acceptance

Use synthetic identities and mailboxes. Retire sole and multiple assignees on managed/unmanaged messages; verify history, counts, claim and ACLs. Exercise ordinary/wrapped PEC with correct/missing/mismatched hashes, reply-only/full-send and concurrent sessions. Test focused dialogs, wide composer, keyboard/touch tooltip, search in IT/EN across roles and conditional forms, themes and read-only impersonation. Use only controlled recipients. Before private deployment verify the exact images, schema 027, coherent DB/EML backup, health and one worker. Schema, dependencies and mandatory settings unchanged. Public release remains blocked on security, remaining acceptance and explicit approval; full DR is not attested.
