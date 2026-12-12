# Compose, reply and forward

Prerequisites: enabled account, active mailbox, send capability for new mail and forwarding or reply capability for a restricted reply. Check composition policy for BCC and signatures. Do not send real data in demo or test environments. The `example.invalid` addresses are not delivery destinations.

## New PEC: complete each field

1. In Inbox or Sent select the relevant mailbox and choose **New PEC**, if available. The composer is a dialog: opening it does not send anything or create an empty draft by itself.
2. **From mailbox:** choose the actual sender among authorized, active mailboxes. Verify the address, not only the descriptive name. Changing mailbox may change available signatures, recipients and BCC policy.
3. **To:** enter primary recipients. Confirm each address in the recipient control and check that it becomes a separate item. Saved contacts may be suggested; select the actual address, not only its name. Check separators and remove duplicates or unintended addresses.
4. **CC:** recipients visible to others. **BCC:** hidden recipients if effective policy permits. BCC is not an individual campaign feature. Do not send a single message to hundreds of people through CC/BCC without assessing confidentiality and following authorized procedures.
5. **Subject:** required by the interface, maximum 998 characters. Use a short recognizable reference, for example `Case P-104 - documents submitted`. Avoid unnecessary personal data in subjects because they may appear in metadata and notifications.
6. **Body:** choose plain text or HTML. Enter relevant text and check the result. HTML is a code editor with formatting controls, not WYSIWYG. Preview updates after about 350 ms; scripts, active content, forms and remote images are not allowed. Input is limited to 200,000 characters; switching HTML to text requires confirmation and removes formatting. Do not add tracking images or links.
7. **Signature:** choose an available signature or no signature when permitted. If an administrative signature is enforced, the selector is locked and it cannot be overridden. Profile placeholders render according to user and policy; inspect preview. A signature block is not a digital certification signature. Do not manually duplicate an application-added signature.
8. **Attachments:** choose files and verify names, contents, versions and authorized recipients. Single-message sending supports up to five files, each at most 20,000,000 bytes and a total maximum of 100,000,000 bytes; provider, proxy and other limits can be stricter. Encoded MIME can be larger than source files. Do not rename files to bypass a limit.
9. Before sending, recheck sender, To/CC/BCC, subject, body, signature and attachments. If anything is missing, save the draft and inspect save status. A saved draft is not a sent PEC.
10. Choose send once and wait for the response. Ordinary sending saves/updates the draft, persists an attempt and calls SMTP in the send path; **it is not the campaign queue**. A slow or interrupted response does not prove the provider did not receive the message. Check Sent and [receipts](receipts.md), without duplicating the attempt.

## Reply to the sender

Open the received PEC and choose **Reply**. The composer proposes the original mailbox, recipient derived from the original, prefixed subject and quoted text. Recheck the actual recipient: a certified transport envelope can have a different transport address from the original sender. The server verifies reference and original when required. With reply-only rights the primary recipient is constrained; this path cannot be used for free composition or forwarding. A warning about historical messages without hashes requires particular care; it is not an integrity attestation.

If a colleague is replying, the system may reject opening or sending because of a reply lock. Do not compose a separate new message to bypass it. Contact the colleague/manager and resume only after checking that the previous attempt is neither in progress nor uncertain. A confirmed reply can offer to mark the original handled: agree only if the case is actually complete under department rules.

## Reply all

Choose **Reply all** when all recipients need the response. The composer reconstructs available CC addresses from the original according to application logic; original BCC recipients are not reconstructed. Always check who will receive the data: broad replies can disclose documents to unintended recipients. To respond only to the requester use Reply and check CC/BCC.

## Forward a PEC

Choose **Forward** in the reader or row menu when authorized. The recipient must be entered and the body contains quoted text; explicitly select recipients. **Include original EML with all attachments** adds the complete original rather than a text copy. You must be able to acquire the EML and satisfy attachment limits; the original may contain recipients, documents and metadata inappropriate for the new recipient. Leave it off when not needed. Forwarding is a new transmission and does not automatically transfer the original's certified validity to the new recipient.

## When sending does not complete

| Situation | Action |
|---|---|
| Invalid field / unavailable signature | Correct the field or request policy review; do not remove an enforced signature. |
| Attachment over limit | Reduce or replace authorized files; check provider and proxy limits with the administrator. |
| Expired session or lease | Reopen the draft after proper sign-in and acquisition; check whether sending already occurred. |
| Timeout during sending | Do not press send again; locate it in Sent and verify with manager/provider. |
| Partial or uncertain outcome | Do not resend to everyone; check recipient-specific outcomes. |
| Disabled mailbox or revoked grant | Do not change sender to bypass denial; ask the manager. |

For unfinished work see [drafts](operator-drafts.md). To verify technical outcomes see [receipts and outcomes](receipts.md).
