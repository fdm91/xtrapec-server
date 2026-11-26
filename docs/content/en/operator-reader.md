# Message reader, attachments and originals

## Open and interpret a PEC message

Open a row in Inbox or Sent. Check the mailbox, sender, recipients, subject and date. A PEC can arrive in a transport envelope containing the original message and certification data: the outer subject (for example with POSTA CERTIFICATA prefix) may differ from the original content's subject. XtraPEC attempts to present the readable inner message; it does not rewrite provider EML bytes to remove prefixes. A contact name is not a digital signature or identity certification.

### Body, metadata and safety

The body may contain text or sanitized HTML. A message with no displayable text may have an available EML: it is not automatically corrupt or empty. HTML protection does not make every downloaded attachment safe. Check recipients, certification information and message nature; text resembling a receipt is not sufficient proof of delivery. Do not trust instructions to change bank details, disclose secrets or run software. When appropriate, contact the sender via a previously known channel under your organization's procedures.

## Download documents

| Control | Result | When to use |
|---|---|---|
| Original EML | Complete original, including MIME structure and acquired envelope | Retain and inspect original evidence |
| Attachment name | Individual file | Work on a specific document |
| Download all (ZIP) | Archive of available attachments for that message | Authorized transfer of documents |
| Associated receipt | EML for the specific receipt | Verify acceptance/delivery or negative outcome |
| Download selected EML (ZIP) | Multiple original EMLs; maximum 50 and 100 MiB | Targeted list export |
| Export PEC audit | CSV of accessible log for that message | Operational reconstruction within permissions |

Read access does not imply download. If controls are absent or the request is denied, contact the permission administrator. A missing original or integrity failure cannot be repaired by exporting the displayed body: preserve the message and request an archive check. Do not store PEC or attachments in personal cloud-sync folders, public drives or unauthorized external services.

### Export a case

1. Identify the received original and any sent reply in the reader; verify actual addresses and case reference.
2. Download original EML, relevant associated receipts and required attachments. For ZIP exports check expected files and ensure no unrelated case documents are included.
3. Store in authorized organizational storage without editing the original EML. If a PDF reading copy is needed, distinguish it from original evidence: a printout or PDF may omit certification data.
4. Record useful case references: message ID, mailbox, date, recipient and receipt type. Follow the organization's document procedure. Downloading a file alone is not legally compliant preservation.
5. Check that action history and audit reflect operations you may view. Application audit protection alone does not establish legal validity of a receipt.

## Conversation and history

**Search in conversation** finds related messages using available information; similar subjects alone do not prove that two PEC belong to one case. Open authorized results and compare real addresses and references. **Action history** shows relevant operational events. If a colleague handled a message, check note and status before reopening it. Audit is distinct from the conversation: it records operations rather than creating a PEC message.

## Common problems

If the body is empty but EML exists, request examination using authorized tools; do not upload it to arbitrary websites. If a ZIP exceeds limits or the browser interrupts it, reduce the group and verify the result; a failed download does not change workflow state. If a receipt is unrecognized or tampering is suspected, do not modify the file; request verification by those with integrity controls and provider evidence. See [receipts](receipts.md).

## Read a rejection reason

If authorized to manage the mailbox, use the Rejected badge in details. For longer reasons open action history; audit is subject to retention. The reason is plain text, not HTML. A prior reply can be recorded: read history before deciding whether another reply is needed. Do not resend automatically.
