# Original PEC messages, receipts and search · MegaPEC 0.3.0-beta.1

**0.3.0-beta.2 preview:** clickable Overview counters, server pagination, email recipient chips, large attachments (20 MB each/100 MB total), nested rules, TOTP MFA and WebAuthn passkeys pending live HTTPS verification. [Read the beta 2 guide](beta-2-updates.md).

> **Status:** beta preview under testing. Every change must update **Italian, English and documentation** together. The behavior below is implemented in the source; deployment against the maintainer's real PEC provider is still pending.

## Reading an original certified message

For a recognized PEC transport envelope (`daticert.xml` declaring type `posta-certificata`) with an attached `postacert.eml`, MegaPEC displays the embedded **original sender, subject and message body** directly in the portal. The outer transport EML remains untouched and downloadable; no IMAP provider flags are changed.

Both `message/rfc822` and `application/octet-stream` representations of `postacert.eml` are recognized. Plain text is displayed; HTML-only messages are converted to safe text without executing HTML, JavaScript or remote resources. Embedded attachments, including opaque octet-stream attachments, are separately downloadable. An unrecognized envelope is never blindly promoted to an original message. **No provider signature or legal-validity verification is performed.**

Existing messages display the original body on demand by reading their stored EML; searching **historical inner bodies** requires an optional index refresh after a consistent backup while the IMAP worker is stopped.

## Search and receipt filters

- **Inbox:** recognized PEC technical receipts are **hidden by default**. Enable *Show technical receipts in Inbox* to display them again; no messages are deleted. Unrecognized provider formats may remain visible.
- **Sent:** filter by delivery status, including *Sending*, *Submitted (SMTP)*, *Accepted*, *Delivered*, *Delivery failed*, and *Uncertain outcome*. *Delivered* reflects an **observed** receipt, not a cryptographically verified signature.
- Both lists support mailbox, inclusive date range (Europe/Rome), read/unread state, and searches over stored subject, sender, recipients and indexed body **before pagination**.
- **Sent details:** the receipt list is **collapsed by default**. Expand using *Show receipts*, or collapse with *Hide receipts*. Original receipt EMLs remain downloadable.

## Optional historical message reindex

**Not automatic during upgrade.** Stop the MegaPEC IMAP worker, confirm PostgreSQL + EML backup and sufficient disk space. The command defaults to non-modifying **DRY-RUN** from the API container:

```bash
python -m app.cli.reindex_embedded_pec
# Only after checking backup and dry-run results:
python -m app.cli.reindex_embedded_pec --apply
```

Optional `--mailbox-id UUID` and `--batch-size 100`. Only message `body_text` and `preview` are updated on `--apply`; EMLs, UIDs, assignments, auditing and workflow states are not changed. Do not bulk-run on critical mailboxes without an explicit operator decision.

## Mandatory translation and docs rule

**Every modification**, however small, requires Italian and English strings and the corresponding documentation update. Run `node scripts/check_i18n.cjs`; CI must reject missing translations and documentation. No code change is considered release-ready without both languages.

## Known limitations

PEC receipt signatures are not verified, not all live-provider formats have been tested, and this is not compliant legal preservation. LDAP/LDAPS, group RBAC, bulk personalized PEC campaigns, browser Web Push, Graph/SMTP notifications and public Docker Hub/GitHub/docs deployment remain separate pending work.
