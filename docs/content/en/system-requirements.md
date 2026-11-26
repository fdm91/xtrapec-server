> **Current status — beta.29 candidate (2026-11-25):** beta.28 backend regression and isolated PostgreSQL smoke passed; residual HIGH/CRITICAL findings block publication. Beta.29 hardening is a source candidate pending build and acceptance. See [security](security.md) and [roadmap](roadmap.md). Earlier entries are historical.

# System requirements and capacity planning

The estimates below assume a dedicated Linux host running Docker Engine and Compose v2, PostgreSQL, API, web and one combined worker. Prefer SSD/NVMe, a tested architecture, HTTPS and persistent DB/EML/backup storage. Account separately for the OS, reverse proxy, other stacks, and backup staging. Avoid builds and heavy benchmarks on a resource-constrained live host.

| Profile | Mailboxes | Total archived messages | Concurrent active users (assumption) | vCPU | Host RAM | Initial available SSD* |
|---|---:|---:|---:|---:|---:|---:|
| Personal / evaluation | 1–2 | up to 5,000 | 1–2 | 2 | 2–4 GiB | 25–40 GiB |
| Small office | 3–10 | up to 50,000 | 2–10 | 4 | 4–8 GiB | 80–150 GiB |
| Business | 11–20 | up to 100,000 | 10–25 | 4–8 | 8–16 GiB | 150–300 GiB |
| Large archive | 21–50+ | up to 500,000 or more | 25–50+ | 8–16+ | 16–32+ GiB | 500 GiB–1 TiB+ |

*Provisional starting estimates for moderate activity, not benchmark results or guaranteed limits. Use the most demanding mailbox, archive or user profile; validate disk capacity against actual message size, growth and backup needs.*

**Observed evidence (2026-11-25):** the maintainer reports satisfactory operation on an IONOS VPS with 2 vCPU, 2 GB RAM, one mailbox and 23 messages. This is not an instrumented benchmark or validation at 5,000 messages. The prior SQLite metadata microbenchmark does not validate PostgreSQL sizing. Revise estimates following actual PostgreSQL smoke/full tests and resource measurements.

Estimate original EML storage using measured average message size including attachments and receipts. For example 20 × 5,000 messages × 500 kB is roughly 50 GB of EML alone (decimal units). Add database, indexes, WAL, logs, growth and temporary backup/restore/verification capacity. Remote backups may still require local staging. Measure disk use after first import and reserve at least 25–30% operational headroom, more for backups or migrations. Monitor RAM/swap, CPU, storage latency, DB/EML growth, IMAP cycle duration, mailbox health age, p95 latency, queue depth and free space. Initial import, large attachments, searches, audit and backups may coincide. Keep the default single combined worker until distributed concurrency has been tested. Use an appropriately sized dedicated lab for full load tests; do not run them on the live 2 GB VPS.

No SLA or capacity guarantee. Planned repository: https://github.com/fdm91github/xtrapec (not published yet).

**Beta.27 PostgreSQL full acceptance (2026-11-25):** 500,000 synthetic metadata rows, 15,000 users and four readers; p95 cursor 628 ms, offset 914 ms, full-text 6821 ms. No HTTP concurrency, resource measurements or capacity guarantee. Preserve provisional sizing recommendations.
