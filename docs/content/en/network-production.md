# Network, firewall and HTTPS exposure

## Connection matrix

| Source | Destination | Port/protocol | Rule |
|---|---|---|---|
| Client | Reverse proxy | TCP 443, 80 only redirect/ACME | Valid TLS, private access initially |
| Host Nginx | Web | 127.0.0.1:8088 HTTP | Host only, CLI |
| NPM | Web | alias:8080 HTTP | Dedicated Docker ingress network only |
| Web | API | api:8000 HTTP | App network, no host port |
| API/migrate/worker | PostgreSQL | 5432 TCP or configured port | App network or external allowlist + verify-full |
| Worker/API test | IMAP provider | typical 993 TLS / 143 STARTTLS | Egress to authorized provider |
| Worker/API test | PEC SMTP | typical 465 TLS / 587 STARTTLS | Egress to authorized provider |
| Worker/API | LDAPS/STARTTLS | 636/389 TCP as configured | Authorized directory only |
| Worker | System SMTP/Graph/Push | Configured SMTP or HTTPS 443 | Configured services only |
| Worker | Syslog / backup | 6514 TLS, SFTP 22, HTTPS 443, host mount | Approved targets only |

Typical ports are not universal settings. DNS/NTP, ACME and registry access depend on infrastructure. Template app networks allow egress; do not blindly mark them internal when worker needs providers. Restrict egress via tested host/network firewall rules, accounting for provider dynamic IPs.

## Procedure before exposure

1. Reserve stable DNS; check A/AAAA with authoritative and client resolvers. Do not publish AAAA without IPv6 connectivity. Check 443 and ACME for selected method. Do not modify existing service records.
2. For host Nginx, use this example in a new virtual host, replacing paths/domain. Obtain valid certificate using approved ACME mechanism first; run `nginx -t` before reload. Do not overwrite existing config. NPM: use [proxy fields](proxy.md), not a full `server` block in Advanced.

```nginx
server {
    listen 80;
    server_name pec.example.invalid;
    return 301 https://$host$request_uri;
}
server {
    listen 443 ssl;
    server_name pec.example.invalid;
    ssl_certificate /etc/letsencrypt/live/pec.example.invalid/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/pec.example.invalid/privkey.pem;
    client_max_body_size 145m;
    location / {
        proxy_pass http://127.0.0.1:8088;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 120s;
    }
}
```

Ordinary traffic example, not implicit support for 100 GiB backup imports. Verify routes and buffering and use endpoint-specific limits only after testing. Do not expose API or DB to fix 502. Internal Nginx overwrites X-Real-IP and appends XFF: in a two-proxy chain use XFF only with all actual proxies trusted and edge header replaced, after testing; otherwise keep peer. See [client IP](proxy-trust.md).

## Verify

```bash
curl -I https://pec.example.invalid/
curl -fsS https://pec.example.invalid/api/health
docker ps --format 'table {{.Names}}	{{.Ports}}'
```

From an authorized client verify certificate, Secure cookies, redirect, denied unauthorized requests, representative upload, EML download, passkey, ACL, and existing vhosts before/after. `curl -k` is not valid TLS verification. Verify renewal before HSTS; no preload/subdomains without plan.

## Network and isolation acceptance matrix

From an authorized client verify A/AAAA resolution, HTTPS certificate and hostname; ensure anonymous access is denied in private environments. From proxy verify only web upstream. From app node verify API can reach PostgreSQL and worker can reach configured providers. Use provider DNS names and contracted ports; do not open the whole management network. LDAP and system SMTP traffic differ from PEC IMAP/SMTP. A proxy on a different host requires a private path and explicit ACLs; do not extend a Docker bridge across unrelated hosts.

Use `docker ps --format 'table {{.Names}}	{{.Ports}}'` to check no unintended DB/API publication. Inspect only involved networks for aliases/subnets, not environments. If NPM has other vhosts check all upstreams and `nginx -t` before modifying network: an unresolved static upstream can prevent proxy startup. Retain original configuration, apply minimal change and verify existing services. Rollback must affect only the new connection or vhost, not other stacks.
