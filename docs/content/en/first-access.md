# First access and modes

## Secure first startup

1. Open the reserved HTTPS domain. Sign in with bootstrap email/password. These are not a reset mechanism for an initialized database.
2. Complete required strong authentication (TOTP or passkey). Protect recovery mechanisms; never share QR codes or secrets.
3. Choose **Business** or **Private** in the wizard and confirm. The choice is persistent, not a toggle. Do not edit it in SQL.
4. Set language/preferences and verify admin identity, HTTPS and sessions before adding mailboxes.
5. Configure a test mailbox with worker stopped; configure permissions and verify with a non-admin account in Business mode.
6. Start the worker only after authorization; observe initial sync and one controlled send.

## Choose an installation mode

Private is designed for personal management; Business enables multi-user workflows, groups, mailbox-specific access and assignments. Private mode is a new-installation choice, not a way to convert or simplify an existing Business database. Use separate stacks, databases, volumes and keys for both modes. See [identity](identity.md) and [acceptance](acceptance.md).

## Parameters — ModeIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mode` | `Literal['enterprise', 'private']` | `Required` | — | enterprise or private: permanent first-run choice, strong-auth owner and confirmation. |
| `confirmed` | `bool` | `Required` | — | Explicit confirmation after reviewing impact; do not bypass. |

## Parameters — BindIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Required` | `min_length=1, max_length=36` | Authorized mailbox ID; use value returned by UI/API. |

## Verify owner and mode

Before a permanent choice confirm the intended fresh database, not a production copy. Owner is global even in Personal: do not choose it if organization needs LDAP, groups, shared management and Business role separation. Enroll strong factor and verify independent administrative access in a second trusted session. Select mode once; never wipe DB to fix an incorrect choice. After login verify expected scope in PEC mailboxes, then configure one test mailbox without worker. Store Compose/env and key securely and remove bootstrap credentials from future deployment after verifying owner. Removing bootstrap does not change the already configured password. See [administrator sequence](admin-sequence.md) and [operator access](operator-access.md).
