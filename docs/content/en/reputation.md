# Sender reputation

Path: Administration → Sender reputation. Admin only. Local classifier, not DNSBL, SPF/DKIM or legal sender authentication. Case-normalized addresses/domains, max 500 entries per list; no wildcard/arbitrary patterns. Allow overrides block even when allow is domain and block address.

1. Leave disabled initially. Synthetic example: allow `office@example.invalid`, block `other.example.invalid`. Avoid entire domains containing legitimate senders.
2. Use sender test with unsaved values; verify allow/block/neutral/invalid. Test does not change messages or contact provider. Save after review only.
3. Enable and test new unhandled synthetic PEC. Classifier may mark spam on ingest if blocked; does not remove EML from provider or automatically reclassify all history. Check audit and spam queue. Disable on false positives and review/correct committed state with authorization; do not delete mail.

## Parameters — Settings

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `reputation_enabled` | `bool` | `False` | — | Enable local sender classifier; not DNSBL or PEC authentication. |
| `reputation_allow` | `list[str]` | `factory: list` | `max_length=500` | Allowed addresses/domains; allow overrides block. |
| `reputation_block` | `list[str]` | `factory: list` | `max_length=500` | Blocked addresses/domains; may classify newly ingested unhandled mail as spam. |

## Test precedence and false positives

In test environment prepare allow `office@example.invalid` and block `example.invalid`. Specific allowed sender must yield allow, another address in domain block, absent domain neutral. Use form-config test and review before saving. After activation ingest eligible synthetic PEC and check classification, audit and Spam visibility. If a legitimate sender is blocked, correct list and manually review already changed states: disabling classifier does not undo committed changes. Do not treat reputation as signature verification or legal authenticity judgment, or delete PEC because marked spam.
