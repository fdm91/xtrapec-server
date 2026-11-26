# HTTPS and reverse proxy

## DNS, TLS and ports

Point A/AAAA records to the actual reverse proxy, verify external resolution and a valid hostname certificate. Do not publish `api:8000` or PostgreSQL `5432`. The web service already proxies `/api/` and applies frontend policies.

| Nginx Proxy Manager field | Value |
|---|---|
| Domain Names | Actual XtraPEC domain |
| Scheme | http |
| Forward Hostname | `XTRAPEC_WEB_ALIAS` (same Engine and network) |
| Forward Port | 80 |
| Cache Assets | OFF during acceptance |
| SSL | Valid certificate, Force SSL after verification |
| Access List | Private until acceptance |

For a host-native proxy the CLI Compose binds `127.0.0.1:8088`. Do not use that address from containerized NPM: it would refer to NPM itself. Use the shared network [Portainer templates](portainer.md).

## Upload limits and timeouts

The bundled web config has a general body limit of 145m, branding 2m, campaign 32m and extended streaming timeouts for backup import/download. The application `MAX_MESSAGE_BYTES` limit is separate. Ensure the outer proxy does not accidentally lower required limits: diagnose 413/504 and actual EML size, including encoded attachments. Do not disable limits globally; use scoped authorized endpoint exceptions with verified disk headroom. Do not add unsafe-inline or wildcard CORS to work around access failures.

## Cookies, WebAuthn and real IP

Keep `COOKIE_SECURE=true`, RP ID = domain without scheme/port and origin = actual HTTPS URL. Verify login and passkeys in real browsers. Configure only actual trusted reverse proxy IPs/networks in application security settings, not client networks. Ensure the trusted proxy overwrites real IP and clients cannot forge it. Do not change the domain after passkey enrollment without a recovery plan. Enable HSTS only after validating TLS/certificate management; avoid preload or subdomains without explicit decision.

```bash
curl -fsS https://pec.example.invalid/api/health
curl -I https://pec.example.invalid/
```

Replace the domain and use authorized access. Access List 401/403 is expected for unauthorized requests; never bypass certificate validation with `-k`.

## Operational references

[Network, firewall and HTTPS exposure](network-production.md) · [Client IP and trusted proxies](proxy-trust.md)

## Test proxy without weakening TLS

First check web from the reverse proxy; for same-engine NPM use intended Docker alias and internal web port. Private HTTP upstream and user's HTTPS origin are different layers: browser must use the HTTPS domain configured for WebAuthn. Verify HTTP→HTTPS redirect, Secure cookies, login and factors on final domain. For 502 inspect Docker DNS, port, web health and proxy logs; do not expose API directly. For 413 compare proxy/web/API limits with MIME/base64 sizes, not indiscriminate global increases. For send timeout check attempt state before retry. If IP is always proxy address follow [proxy trust](proxy-trust.md); do not trust browser-supplied headers. `curl -k` is not proof of successful TLS; verify certificate, chain and hostname. Save private configuration and validate all vhosts before any NPM change.
