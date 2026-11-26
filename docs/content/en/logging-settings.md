# Log retention and syslog

Path: Administration → Logs and syslog. Admin only. App audit and Nginx/Docker/OS logs differ; GUI retention does not configure logrotate or remote collector.

## Retention

`0` means no automatic expiry. Enabled range 184–36500 days. First review organization/legal obligations and audit protection. Record approval and backup; expiry deletes, not just filters. Check integrity and checkpoints; errors may suspend retention. Never edit audit tables directly. Use approved process for complex policies.

## Syslog

1. Prepare management-network collector, TLS listener (e.g. 6514), trusted CA and firewall. Mount `SYSLOG_CA_FILE` in API/worker read-only, readable by runtime. Verify hostname. Plain TCP exists but must not be exposed; use only after network/confidentiality review.
2. Enter host without scheme, port and transport, enable forwarding, save. Use available test/monitoring; generate harmless synthetic event (e.g. test preference change), check collector timestamp, identifier and backlog. No real contents to unauthorized collector.
3. In monitoring check last delivery, errors and queue. If TLS fails check CA/name/time before changing transport. Never disable certificate validation. Manage collector ACL/retention separately.

HMAC checkpoints: dedicated protected mount and interval in hours; copy to independent target and verify. Single seal detects record alteration, not every deletion; legacy_unsealed/unavailable differ from mismatch. No legal immutability claim.

## Parameters — Settings

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `retention_days` | `int` | `0` | `ge=0, le=36500` | 0 = no automatic expiry; otherwise 184–36500 days. Review obligations and integrity first. |
| `enabled` | `bool` | `False` | — | Enable this specific feature; prerequisites in chapter. Disabling does not generally delete data. |
| `host` | `str` | `''` | `max_length=253` | Remote service hostname; verify DNS, network path and certificate. |
| `port` | `int` | `6514` | `ge=1, le=65535` | Service TCP port; match actual transport and configuration. |
| `transport` | `Literal['tls', 'tcp']` | `'tls'` | — | tls recommended with CA; cleartext tcp only over protected management network after review. |

## Retention and collector: controlled verification

First define approved duration, external preservation needs and log readers; 0 disables automatic expiry and is not a legal retention policy. Do not reduce retention on real archive without assessing record deletion. For syslog prepare hostname, TLS port and CA, collector restricted to management network. Save, generate authorized synthetic event, verify receipt, timestamp, type, no secrets and matching ID. Simulate collector loss only in lab and inspect queue/status, recovery and limits. Do not disable audit or send full payloads for debugging. External checkpoints need independent custody and verification; same-host file does not protect against complete compromise. Record effective policy and collector readback.
