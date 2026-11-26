> **0.3.0-beta.24 — Development preview.** Recheck the indexed EML hash on the bytes verified; snapshot trust material and validate/import existing TSR with python -m app.cli.import_receipt_timestamp --receipt-id UUID --timestamp-file /path/proof.tsr. No overwrite, timestamp generation, signing-time or qualified preservation claim. Reconcile only exact signed recipient/reference.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 removes personal acknowledgement (historic rows kept). Historical external RFC3161 exact EML proof, trusted historical PEC/TSA CA/CRL, validity at attested time; fail closed without evidence. Not exact signing instant, qualified preservation or automatic timestamp acquisition.

---

# Advanced PEC and customization (beta.18)

> Beta.21 (development preview): [Administration, monitoring and reliability](administration-030b21.md). Design Policy v2.5, optional secondary LDAP with TCP failover, automatic snapshot monitoring, sampled audit and external checkpoint, no-replay reconciliation and new PEC rule conditions. Additive schema 019. Real validation, historical trust, single-worker restriction and RC1 gates remain.


**0.3.0-beta.20 update (development preview):** [Reliability, performance and settings](reliability-030b20.md). Flat settings/direct LDAP; PostgreSQL indexes and word search, API cursors, operations/HMAC audit, worker guard, exact MIME and receipt reconciliation. Optional current-time CA/CRL checks, not historical/legal validation. Synthetic SQLite benchmark only; real provider/PG, tracked lockfile/build, restore and security assessment remain RC1 gates. Older sections describe historical releases.


- Overview transport prefix removed in display only; sent recipient display names resolved through the authorized personal address book. Five admin palettes plus custom primary/accent, contrast validation, system/light/dark sign-in mode; signed-in personal appearance is retained. LDAP moves to Administration; Preferences sections start collapsed.
- RFC conversation metadata and mailbox indexes; ACL-filtered bounded traversal, explicitly labelled subject fallback for historical mail; optional dry-run historical reindex before apply on a backed-up clone. Original envelope bytes remain unchanged. CID raster images are locally normalized and size-limited; no remote loads. Nested RFC822 extraction may reserialize the original MIME; only the stored envelope is guaranteed byte-exact.
- Conservative same-mailbox receipt correlation with unique Message-ID and per-recipient observed outcomes. Conflicts/errors are not delivery proof. On-demand audited OpenSSL CMS integrity check (16 MiB/10 s), download permission required; provider identity, CA trust, revocation and signing-time validation remain pending; no legal proof asserted. No automatic historic receipt reconciliation.
- Explicit personal acknowledgement in separate storage, without changes to shared workflow or historical read records. Advanced boolean rules add individual recipients and bounded wildcards; existing `all` behavior unchanged.
- See QA report for actual checks; production PostgreSQL, genuine provider receipts, complete frontend build and real-device/browser acceptance remain release gates. No deployment or publication performed.

## Administration and API

`GET /api/v1/branding/theme` returns non-sensitive appearance settings; PUT requires admin. Message conversation, personal acknowledgement, recipient outcomes and receipt verification endpoints enforce existing ACLs; verification requires download rights and writes an audit event. See OpenAPI for schemas.

## RC2 correction

Current CA/CRL receipt validation uses a trust snapshot, expected EML digest and bounded reads; revocation verification remains mandatory. Actual provider trust configuration and chain acceptance remain administrator responsibilities. No legal preservation claim.
