# Composition permissions and signatures

## Control composition and signatures

Grant send/write only on necessary mailboxes. Verify new PEC, reply, reply-all and forward separately; read permission does not imply send. Configure available signatures by mailbox and intended audience (users, groups, mailbox). An enforced signature overrides personal selection, which is not editable while policy applies. Prior preferences stay dormant until enforcement is removed. Test composition with group member and non-member, inspect preview and final message. Text signatures are not qualified digital signatures. Avoid unnecessary personal information and verify sender authorization.


## Dynamic signatures

In Administration → Composition permissions → Assigned/Required signatures (or Mailbox → Mailbox signatures for managers), create signature, choose all or authorized users/groups and configure enforcement. User > group > all; conflicting groups block send until resolved. Example:

```text
${first_name} ${last_name}
${email}
${phone}
${custom.department}
```

Also supports `${username}`, `${mobile}`, `${fiscal_code}`, `${birth_date}`, `${address}` and Italian aliases. Missing data becomes empty, unknown placeholders rejected. Verify appropriate disclosure to recipients. Enforced signature is checked again at send and cannot be removed by composer. Applicable BCC restriction prevails and reply-only rights do not permit forwarding or new PEC.

## Parameters — BccPolicy

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `allow_bcc` | `bool` | `Required` | — | Bcc permission for target; verify all applicable policies. |

## Parameters — AudienceIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `scope` | `Literal['user', 'group']` | `Required` | — | Principal type user/group for signature distribution. |
| `principal_id` | `str` | `Required` | `min_length=1, max_length=36` | Signature audience principal ID, not username. |

## Parameters — SignatureIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `name` | `str` | `Required` | `min_length=1, max_length=120` | Display name in the relevant list. |
| `format` | `Literal['text', 'html']` | `'text'` | — | Signature text/html format; HTML sanitized. |
| `body` | `str` | `Required` | `min_length=1, max_length=16000` | Plain body or message/signature content according to format. |
| `restricted` | `bool \| None` | `None` | — | Restrict signature availability to configured audience. |
| `audiences` | `list[AudienceIn] \| None` | `None` | `max_length=100` | User/group audience list, does not grant PEC read rights. |

## Parameters — SignaturePolicy

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `allow_personal_signatures` | `bool` | `Required` | — | Allow personal signatures subject to enforced policies. |

## Parameters — BindingIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `signature_id` | `str \| None` | `None` | `max_length=36` | Available/enforced signature ID; respect precedence and ACL. |

## Practical case: department signature and BCC prohibition

Create synthetic mailbox signature, e.g. «${first_name} ${last_name} — Processing office», check profile and preview. Distribute only to authorized group and verify outsider cannot select it. To enforce, configure relevant policy separately from availability; check user/group/all precedence and conflicts. Set BCC according to organization: applicable prohibition prevails, so test multi-group user too. Open composer with test operator, verify enforced signature and no personal default override, disallowed BCC and reply flow. Save draft, change policy in isolated environment, reopen and confirm send revalidates current signature; do not assume draft freezes it. Never place secrets in custom attributes. Use only authorized test PEC recipients to verify MIME and received signature.
