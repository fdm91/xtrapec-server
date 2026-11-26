# Security and encryption

## Defense in depth

Use approved pinned images, HTTPS, private DB/API, individual credentials, least privilege, independent backups and exact-image scans. Restrict ingress ports and egress destinations by provider. Avoid host privileges, Docker socket, secrets in repositories, insecure cookies on the Internet or unverified CAs. Synchronize time and configure exact trusted proxies. Protect admins with strong factors and test account/session revocation.

Application key enables decryption of protected content/secrets: protect a separate copy and never regenerate during upgrades. At-rest encryption and search indexes are not end-to-end encryption. Host, process and authorized accounts can access content. Verify download, audit and controlled access through APIs as well. For suspected incidents restrict affected access, preserve evidence without passwords/OTP/tokens, evaluate revocations and recovery; never erase logs/data to hide errors. No compliance or vulnerability-free attestation is implied.

See [authentication](auth.md), [backups](backup.md), [audit](audit.md) and [acceptance](acceptance.md).


## Security model
Use HTTPS, Secure cookies, MFA/passkeys, least privilege for users/groups/tokens, strong passwords, patching and segmentation. Do not expose internal DB/API. Configure sessions, revocation, IP and logging for the environment. Admin strong factor mandatory; sensitive actions need fresh proof. Impersonation is read-only and audited, not a way to send on behalf of others. Protect host/root and backups; software cannot isolate data from those controlling keys and server.

## At-rest encryption
Since 0.6.0, application AES-256-GCM, HKDF from the existing key and separate HMAC blind indexes. Sensitive PEC fields, original EML, attachments, drafts, signatures, campaigns, audit details and email queues encrypted; previously encrypted credentials keep their format. Technical metadata (IDs, dates, mailbox, size, state, ACL, hashes) visible; indexes leak equality/frequency. Not E2EE, no protection against host/root, compromised key or DBA able to alter ACL. PEC key rotation not implemented. Never regenerate during upgrade. Old WAL, volumes, snapshots and plaintext backups are not automatically sanitized: migrate on a clone and clean volumes as documented, retain protected backups. Large files may consume RAM; verification/export/restore temporary files may contain plaintext. No physical erasure promise.

## Audit and PEC evidence
Audit visibility by ACL and role: reads, assignment, changes, downloads, sends, security and significant actions; admin filters/export subject to rights. HMAC/checkpoints detect modeled changes, not absolute proof or qualified preservation. Assess unsealed legacy events separately; do not present tampered payload as verified facts. Retain original EML, receipts and validated provider trust/CRL/TSA. A current valid signature does not automatically prove historical validity; interpret uncertain results carefully. Report security issues through the official project contact channel; avoid disclosing sensitive information in public channels.


## Encryption and search details

Sensitive PEC content uses application AES-256-GCM with random nonce and authenticated table/column context (path for files). HKDF derives from existing installation key with separate HMAC index derivation. Subjects, senders, recipients, content, previews, RFC IDs, receipt references, drafts, attachments/EML, audit details, email queues, signatures and campaign data are protected. Previously encrypted credentials retain their format. Technical IDs, dates, mailboxes, sizes, state, ACL relationships and hashes remain visible. Exact-word HMAC indexes do not implement stemming/ranking FTS and reveal equality/frequency patterns. Substring search over authorized rows is limited to 25,000 candidates; narrow date/mailbox. Not E2EE. PEC key rotation is not implemented; losing key loses readability. Encryption migration does not sanitize old disks, WAL, snapshots, replicas or backups. Some operations hold whole files in memory and temporary files may contain plaintext: protect filesystem, size RAM and verify retention. Do not claim physical erasure, legal proof or automatic compliance.

## Protection boundaries and operational responsibilities

Archive encryption protects persistent data according to app model; it is not E2EE against third-party host administrators. App process and key permit authorized reads; host/runtime administrators and write-capable DB actors are in trusted perimeter. Metadata/blind indexes can reveal limited information; backups, WAL and historical volumes may retain pre-migration data. Protect Docker/Portainer, DB, filesystem, backups and keys; never store keys with unprotected copies. Do not rotate APP_ENCRYPTION_KEY without explicit migration/restore procedure: replacement can make existing data unreadable. For incidents retain originals/logs, revoke sessions/tokens, limit access and assess impact; do not delete data or regenerate seals. Receipt signature checks have time/trust limits; no automatic legal preservation or compliance attestation. Use [backup](backup.md) and [recovery](recovery.md) as distinct procedures from access security.

## Rejection reason and report confidentiality

The backend returns current reasons only to authorized curators of already visible PEC. The badge does not alter ACL or expose reasons to ordinary operators through the API. XLSX reports omit body, attachments, subject and PEC addresses; IDs and rule name remain confidential. Text cells are not formulas. Do not publish report links or copies.
