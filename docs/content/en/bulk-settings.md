# Bulk send configuration

Path: Administration → Bulk sends. Enterprise only, admin. Global enable does not grant rights: user needs can_send and can_bulk_send on mailbox. None of three presets grants bulk by default. Minimum interval 10–3600 seconds, default 30.

1. Verify provider hourly/daily limits, quotas and policy first; choose conservative interval (e.g. 60 s) if compatible. Do not saturate provider. One separate PEC per recipient; operator reviews preview, errors and recipient count.
2. Enable, save, assign explicit right only to test account; open campaigns with two synthetic CSV rows, no real data. Verify preview and draft, controlled send only if authorized. Check sent, receipts and report. Creation is not delivery.
3. On sending/unknown, do not delete or recreate campaign to retry. Stop new starts, check receipts/provider, reconcile per recipient. Disabling future campaigns does not cancel already sent PEC. See [campaign guide](campaigns.md).

## Parameters — BulkConfigIn

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `enabled` | `bool` | `Required` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `min_interval_seconds` | `int` | `30` | `ge=10, le=3600` | Minimum send interval in seconds; adapt to provider limits. |

## Estimate send profile and verify queue

Interval is a minimum between PEC, not throughput guarantee. With 60 s and 100 recipients, spacing alone between first and last attempt is at least 99 minutes if sequential processing and throttle apply; SMTP, worker delays, pause and provider limits can extend it. Do not promise delivery deadline from this estimate. Agree volume, time window, quotas and provider policy; leave disabled until test. Set 60 s as adaptable example, save and verify two authorized rows. Verify user with send but without bulk permission cannot start, and revocation blocks new attempts. In emergency pause or disable new processing through supported flows and reconcile in-flight; do not delete queues or edit DB states. See [campaign tutorial](campaigns.md).
