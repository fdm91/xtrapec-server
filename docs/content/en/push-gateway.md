# Central push gateway 0.1.0 — candidate

**Maintainer only, never install at customer sites.** Source: `push-gateway/` in the server repository. No verified public deployment exists. Backend 0.8.3 contains only the official URL and contract-2 client, never Firebase sender credentials. The gateway is not required for normal PEC access and mail.

## Trust boundary and prerequisites

Use a **dedicated test Firebase project** distinct from production. Register `it.xtrapec.android.test`; production uses a separate project and volume, `it.xtrapec.android` and actual Play signing certificate. Configure Play Integrity App Check in production. Debug provider, if needed, is restricted to the isolated test project/host. Enable FCM HTTP v1 and App Check APIs. Create a dedicated service account with only Firebase Cloud Messaging API Admin and Firebase App Check Token Verifier (or verified equivalent custom roles). No Owner/Editor or access to PEC data. Keep private JSON exclusively on the maintainer host, never in GitHub, Docker Hub, Drive, logs or chat. Prefer keyless identities where a future supported platform permits them, after compatibility verification.

Official docs: [App Check custom backend](https://firebase.google.com/docs/app-check/custom-resource-backend), [Android limited-use tokens](https://firebase.google.com/docs/app-check/android/custom-resource), [Play Integrity](https://firebase.google.com/docs/app-check/android/play-integrity-provider), [FCM HTTP v1](https://firebase.google.com/docs/cloud-messaging/send/v1-api), [pricing](https://firebase.google.com/pricing). FCM has no per-message fee; check hosting, other services, App Check/attestation quotas and project requirements in the console.

## Private laboratory startup

Docker Engine with Compose v2 and Linux AMD64 (other targets not verified). Use the exact reviewed source. In `push-gateway/`, copy `.env.example` to mode-0600 `.env`; set test Project ID/App ID and two host secret paths. Never replace source placeholders with credentials. Create private directory outside the build context, install service-account file with UID/GID 10001 and mode 0400. Generate an independent 32-byte random base64url Fernet key **once only**; never regenerate it for an existing volume. Back up secrets separately with encrypted restricted storage. Example for new lab directory and volume only:

```bash
umask 077
install -d -m 0700 /opt/xtrapec-push/secrets
# Install the private service account file obtained from Google outside source.
# Generate a new key ONLY if the file does not exist.
test ! -e /opt/xtrapec-push/secrets/registry.key &&
  openssl rand -base64 32 | tr '+/' '-_' > /opt/xtrapec-push/secrets/registry.key
chown 10001:10001 /opt/xtrapec-push/secrets/registry.key
chmod 0400 /opt/xtrapec-push/secrets/registry.key
docker compose config --quiet
docker compose build gateway
docker compose up -d gateway
curl -fsS http://127.0.0.1:8099/healthz
curl -fsS http://127.0.0.1:8099/v1/status
```

Initially keep `PUSH_ACCEPT_TRAFFIC=false` and `PUSH_PUBLIC_READY=false`. Health is liveness; status is contract readiness. Missing configuration prevents startup; invalid OAuth credentials keep readiness false. After verifying IAM, project and Firebase setup, permit traffic only within private lab; set public readiness only after integration checks. These are central maintainer gates, not customer instance settings. Never use a test gateway in production.

Candidate Compose binds only 127.0.0.1:8099. For containerized Nginx Proxy Manager use a dedicated Docker network, upstream gateway:8099 and no host port (validate override); proxy container loopback is not the host. Require valid TLS and exact host, 8 KiB body limit, bounded headers/connections/rate/timeouts at edge; never log Authorization, X-Firebase-AppCheck, bodies or query. Forwarded-IP headers are not trusted: peer limit sees the proxy as a shared ceiling. Google HTTPS egress (OAuth/App Check/FCM), validated DNS/TLS; no Docker socket. Never expose 8099 directly or connect to PEC storage/PostgreSQL networks. No automatic deployment.

## HTTP contract 2 (app and backend)

Mutations accept JSON only, integer `contract:2`, exact keys, no PEC text or installation origin. App generates random 32-byte base64url unpadded binding (43 chars); gateway generates grant, challenge ID and nonce in same format. External HTTPS required. Error JSON `{"contract":2,"code":"..."}` never echoes inputs. Responses no-store.

| Method/path | Authentication and input | Success |
|---|---|---|
| GET /healthz | Liveness | 200 status ok |
| GET /v1/status | Public, no secret | 200 contract, ready |
| POST /v1/enroll/start | Fresh limited-use X-Firebase-AppCheck; contract, FCM token, binding | 202 contract, challenge_id, expires_at |
| POST /v1/enroll/confirm | **Another** limited-use App Check token; contract, challenge_id, nonce, binding | 201 contract, grant, binding, expires_at |
| POST /v1/grants/verify | Authorization Bearer grant; contract, binding | 200 contract, valid, expires_at |
| POST /v1/deliver | Authorization Bearer grant; contract, binding | 202 contract, accepted |
| POST /v1/grants/revoke | Authorization Bearer grant; contract, binding | 200 contract, revoked |

Expiries are Unix UTC seconds. Data-only FCM challenge contains type=xtrapec_enroll, binding, challenge_id, nonce (120s TTL); nonce never in HTTP response. App must accept only a locally initiated enrollment, match binding and challenge ID even if FCM arrives before HTTP response, confirm with a new limited-use token. Never display challenge as notification. Ordinary signal contains exactly type=xtrapec and binding (60s TTL). Check current binding, OS permission and opt-in before showing localized generic notification; no PEC access without valid session. Grant is device-only capability, max seven days, not Google credentials. Transfer only contract, grant and binding via PUT /api/v1/mobile/devices/current to instance. Never reuse bindings between accounts/instances; on logout, instance/token change or consent withdrawal invalidate locally first, revoke grant and instance registration when reachable. Store grant securely, renew with proof, respect session expiry. Contract-1 builds are incompatible.

Errors: 401 grant_required/app_not_verified/invalid_proof; 404 grant_unknown; 409 challenge_pending; 410 grant_revoked (definite revocation); 413 request_too_large; 415/422 invalid_request (422 also definite challenge_unavailable); 429 rate_limited/coalesced, Retry-After 60; 503 provider_unavailable/attestation_unavailable/challenge_unavailable/delivery_unknown/registry_unavailable/unavailable. No blind delivery or challenge retries. 202 does not prove device delivery. Generic 404 does not prove FCM revocation; only typed UNREGISTERED revokes grant. Client may re-enroll after expiration or revocation with consent and fresh proof.

## Limits, security and recovery

SQLite WAL, BEGIN IMMEDIATE transactions; hashed grants/nonces, Fernet token ciphertext, HMAC token/peer digests, periodic expiry sweep. Initial limits: 10,000 active grants, 1,000 pending challenges, 3 challenges/token/15min, 8 grants/token/day, 15s between delivery attempts, 4/min and 240/day/token, 120/min and 20,000/day global FCM including challenges. HTTP 3,000/min and 200,000/day; enrollment 60/min, 5,000/day, 30/min/peer. Fixed windows allow boundary bursts; edge controls and concurrency cap required. In-flight signals may arrive after revocation, but invalidated local binding prevents display. Grant holder can send only generic signal to its associated device within quotas, never other destinations or arbitrary content. Protect grant as secret.

Transient registry: do not restore stale grants, challenges or budgets. Recover using a new empty volume (keep old volume), re-enroll devices, revoke compromised Google credentials. Fingerprint prevents accidental volume reuse across project/app/key; key change requires new registry. Token fields encrypted at application level, not full filesystem encryption. Monitor disk/CPU/errors and aggregate logs without personal data. App Check is not absolute protection against a compromised client. Candidate remains blocked until exact dependency/image QA, CVE/secret checks, real App Check/FCM including UNREGISTERED, enrollment/renewal/logout, concurrency, Doze, unstable networks, credential rotation and rollback pass.


### Candidate build compatibility

CI 46164177813: 18 gateway tests passed; Alpine image failed because Firebase Admin SDK's transitive google-crc32c dependency lacks a compatible musllinux wheel. Only the gateway changes to official digest-pinned Python 3.13.18/Debian trixie slim, with constraints from successful CI resolution and wheel-only installation. Backend/worker/web/DB images remain unchanged. New commit build and scan still require verification. Base: https://hub.docker.com/_/python/tags?name=3.13-slim-trixie .

CI 46164390897 exposed an incompatible typing-inspection 0.4.2 constraint: Pydantic 2.14.4 requires >=0.4.4. Corrected to 0.4.5, already pinned by the backend. No downgrade or disabled pip checks.

### Gateway packaging remediation — private candidate

Integration CI 46191006039 passed backend, frontend, rclone and documentation; the raw Debian gateway report contained 53 HIGH and 13 UNKNOWN system dependency findings. Re-evaluate the exact digest-pinned Python 3.13 Alpine base without changing Firebase Admin SDK, APIs, grants, quotas or schema. Build only google-crc32c 1.9.0, which has no musllinux wheel, from its hash-pinned official PyPI sdist in a separate stage linked to Alpine crc32c 1.1.2-r3. No general source fallback: remaining installs are wheel-only with the existing constraints. QA and runtime share dependencies; CI records the wheel checksum, checks native CRC32C against a known vector, SDK/gRPC imports, UID, absence of toolchain/installers, SSL/SQLite versions, Alpine regressions and unfiltered scans/SBOM. Actual Alpine build, cryptographic library remediation, live Firebase delivery, registry digests and publication remain unverified. Readiness flags stay false. Sources: https://pypi.org/project/google-crc32c/1.9.0/ and https://uk.alpinelinux.org/v3.24/community/x86_64/ .

CI 46192003013 successfully built the native google-crc32c 1.9.0 CPython 3.13 AMD64 wheel. Subsequent pip check raised FileNotFoundError after deleting its current working directory. Return to /app before removing the wheelhouse; add a static regression, retain all dependency and security gates. New build and scans still pending.
