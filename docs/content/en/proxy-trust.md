# Client IP and trusted proxies

Path: Administration → Client IP address. Admin only. Initial `peer` uses API TCP peer. Behind web/proxy this may be container rather than client address. Never spoof IP or use `0.0.0.0/0` as trusted network.

| Source | Use when |
|---|---|
| peer | No header trust; safe default until topology verified |
| xff | Known proxy chain, edge replaces X-Forwarded-For, trusted hops verified |
| x-real-ip | Only if directly trusted proxy sets real value and rejects client header; internal web may overwrite |

1. Inventory actual NPM/internal web IPs, Docker networks and load balancers. Internal web is immediate API peer. Do not trust clients, unrelated networks or DB. Prefer stable IPs or small dedicated CIDRs; check dynamic addresses after recreation.
2. Ensure edge removes client XFF and inserts actual peer IP; internal web appends own hop. Check actual X-Real-IP/XFF through chain. Enter only trusted IPs/CIDRs; use UI test before save. Test from separate clients and a forged synthetic header in lab; detected IP must not become forged value.
3. Save only after coherent results. Verify audit and session. IP is not verified identity. If uncertain, revert to peer and correct proxy; no wildcard trust. Do not modify production NPM without other-vhost checks.

## Parameters — Settings

Request contract reference, not necessarily UI labels. Defaults are request model defaults; saved values, UI and cross-field validators may impose additional conditions. Do not use internal APIs to bypass confirmations or permissions.

| Parameter | Type / values | Schema default | Declared constraints | Meaning |
|---|---|---|---|---|
| `source` | `Literal['peer', 'xff', 'x-real-ip']` | `'peer'` | — | Client IP source: peer, xff or x-real-ip; establish proxy trust first. |
| `trusted_proxies` | `list[str]` | `factory: list` | `max_length=32` | CIDRs/IPs of actual trusted proxies only; no Internet/client networks. |

## Spoofing test in isolated environment

Identify actual API TCP peer and full proxy chain. Configure only necessary addresses/CIDRs and verify proxy overwrites trusted headers; client must not choose arbitrary audited IP. From controlled client send normal request and one with artificial X-Forwarded-For/X-Real-IP without changing credentials; verify authorized log contains intended address or untrusted peer. Do not test unrelated vhosts. On failure return to peer behavior and correct chain; never trust a universal network for convenience. Trust policy does not replace ACL, authentication or firewall. After change test login, applicable rate limiting and audit with test session.
