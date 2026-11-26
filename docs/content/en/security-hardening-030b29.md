# Hardening and security acceptance — beta.29

**QA-only candidate. Do not deploy.** Isolated builds, tests and scans. No public release. Schema `023_backups` unchanged.

## Installation and hardening

- Preserve PostgreSQL 17, existing DB/EML/backup volumes, proxy network, UID 10001 and APP_ENCRYPTION_KEY. Never overwrite the actual Portainer stack with historical sample YAML.
- API, worker and migrate: `cap_drop: [ALL]`, `security_opt: ["no-new-privileges:true"]`. Web retains the upstream Nginx privilege model with no-new-privileges. PostgreSQL retains its upstream entrypoint. No privileged container, host network, Docker socket, entire-host bind mount or published DB/API ports. Read-only root filesystems require separate validation with adequately sized temporary storage for attachments and recovery; not imposed in beta29.
- Use `uvicorn app.main:application --host 0.0.0.0 --port 8000 --no-proxy-headers --no-access-log`. The FastAPI `app` object remains available for tooling. API responses, errors and streams use no-store/nosniff; these do not replace TLS. Configure HTTPS at the reverse proxy, COOKIE_SECURE=true and explicit trusted proxies. Enable HSTS only after validating HTTPS for the domain.
- Nginx HTTP access metadata omits URLs/query strings and payloads. Error and third-party logs may still contain sensitive data; protect access and retention. Do not forward secrets to SIEM. Preserve application audit and independent infrastructure logs and NTP. SQLAlchemy hide_parameters reduces exposure, but cannot redact every driver error.
- Bootstrap credentials are only for the first administrator; remove afterwards. Use read-only secret mounts when supported. Store encrypted backups and independent recovery/application keys, offline copies and encrypted storage with restricted access.

## Isolated acceptance

From the `XtraPEC_v0.3.0-beta.29` source directory: `sha256sum -c SOURCE_SHA256SUMS.txt && QA_LOW_MEMORY=1 bash scripts/check_candidate_030b29.sh`. Sequential runner, no live volumes or exposed ports. 2 GiB profile: build 1024 MiB, tests/scanner 768 MiB, PostgreSQL smoke 384+512 MiB. Monitor host RAM/swap; limits do not guarantee host safety. No full workload on the VPS. `QA_GOSU_REBUILD=0` disables only the optional exact-module rebuild; `QA_PG_SMOKE=0` leaves smoke pending and blocks acceptance. Return `qa-beta29-*.zip`; exit 3 for failed/incomplete checks, exit 2 for build/preflight failure. Exit 0 is still subject to manual review.

PostgreSQL candidate images are local QA tags, not authorized deployment artifacts. Never replace gosu manually in a live container. No blanket exemptions for unpatched vulnerabilities.

## Disaster recovery and business continuity

1. Agree a maintenance window, RPO and RTO with the data owner. Proposed small-office targets: RPO <=24 hours, RTO <=4 hours, to be measured and not guaranteed. Tighter targets require more frequent backup/PITR and suitable replication/storage.
2. Record image versions/digests, physical volumes, schema, configuration, database identity, independently escrowed keys, backup plans, trust bundles and mounts. No secrets in evidence.
3. Freeze API writes and sends; stop worker after handling ongoing sends. Capture a consistent PostgreSQL + EML snapshot, native backup and authenticated logical archive, verify hashes and independent copy. Do not restore over production.
4. Restore to an isolated clone with distinct identity/volume and provider egress disabled, authorized keys. Verify schema, counts, cursors, ACL, revoked sessions/tokens, EML/attachment hashes, audit and no-send mode; measure time and volume. The previous smoke proves only a small clone, not a complete 500,000-message recovery.
5. Before cutover, establish freeze and return point; reconcile provider and uncertain sends without replay; require explicit owner approval. If unsuccessful, stop the new instance, restore images/configuration and consistent snapshot according to the approved return point. No automatic Alembic downgrade, down -v, prune, UID reset, Fernet rotation or mass resend.
6. Restore one combined worker; verify health, ACL, sync and logs. Send one authorized test PEC only after reconciliation. Record measured RPO/RTO, incidents and corrective actions. Repeat drills periodically including actual remote storage.

## NIS2 and GDPR support (not certification)

References: [Directive (EU) 2022/2555 Article 21](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32022L2555), [Regulation (EU) 2016/679 Article 32](https://eur-lex.europa.eu/eli/reg/2016/679/oj). Verify Italian D.Lgs. 138/2024, current ACN requirements and entity-specific applicability. XtraPEC provides technical controls, not compliance certification; the organization is responsible for governance, risk analysis, incident notifications, training, suppliers and retention.

| Area | XtraPEC controls | Pending evidence and organizational activities |
|---|---|---|
| Access and MFA | roles/ACL, scoped tokens, MFA/passkeys, revocation | real LDAP/role acceptance, access review, onboarding/offboarding |
| Confidentiality | secret encryption, configured TLS, no-store | encrypted volumes/backups, keys, DPA, minimization and retention |
| Audit and incidents | audit, checkpoint, syslog, monitoring | actual SIEM, protected independent logs, incident response ownership |
| Continuity | backup/isolated recovery, locks and no replay | full drill, RPO/RTO, offsite/PITR as required, periodic tests |
| Supply chain | lockfile, SBOM, scan, release gate | CVE remediation/review, CI/CD, disclosure workflow |
| Effectiveness | synthetic suite and PG smoke | real E2E, independent assessment, periodic review and training |

## Roadmap

Beta.30: external PostgreSQL, authenticated version dialog/Docker Hub check, host storage alerts >80%/>90%. RC1: build/test/security gate, manual acceptance and explicit approval, GitHub `v0.3.0-rc.1` prerelease and Docker Hub `0.3.0-rc.1` + `latest`, verified digests; separate `stable`. No beta29 publication.
