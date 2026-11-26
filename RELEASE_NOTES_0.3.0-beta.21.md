# XtraPEC 0.3.0-beta.21 — 24/11/2026

Development preview. Base beta.20 verificata SHA-256. Nessun deploy o pubblicazione.

## IT
- Design Policy v2.5: nessuna sovraintestazione decorativa; aiuto contestuale condiviso e accessibile; allineamento azioni al campo; monitoraggio sempre visibile.
- LDAP primario + secondario opzionale, host senza schema/porta; stesso TLS, scope e credenziali; failover solo per indisponibilità TCP iniziale. Nessun bypass TLS o retry su bind rifiutato. Cache offline solo se tutti gli endpoint sono irraggiungibili e policy precedente la consente.
- Monitoraggio al caricamento e ogni 30 s su scheda visibile; refresh manuale degli snapshot. Distingue casella online, offline, degradata, stale, sospesa e mai verificata; date effettive del worker/IMAP e refresh. Audit automatico campione 100, manuale max 500 per lotto.
- Checkpoint audit HMAC esterno manuale, con rilevazione delle cancellazioni rispetto al baseline; conservarlo indipendentemente e immutabilmente. Riconciliazione CLI invii incerti dry-run, solo evidenza esatta, nessun replay. Nuove condizioni regole: mittente esatto, dimensione, parola intera.
- Migrazione additiva 019: host secondario e ultima verifica IMAP nullable; nessuna riscrittura dati. Conservare stack, volumi, chiave e una replica worker.

## EN
- Design Policy v2.5: no decorative eyebrow, shared accessible contextual help, aligned field actions and persistent monitoring.
- Optional secondary LDAP, bare host names, shared TLS/scope/credentials; initial TCP-only failover, no TLS bypass or rejected-bind retry. Offline cache only if all endpoints unreachable and existing policy permits.
- Immediate and 30s visible-tab snapshot polling/manual refresh, truthful mailbox/worker timestamps and online/offline/degraded/stale/paused/unknown states. Automatic audit sample 100, manual batches max 500.
- Manual external HMAC checkpoint detects deletions relative to baseline; independent immutable retention required. Dry-run uncertain campaign reconciliation with exact evidence and no replay. Exact sender, size and whole-word rules.
- Additive 019 migration, nullable fields; preserve stack, volumes, key and one worker.

## Pending / limiti
No historical certificate validity or timestamp attestation, no reputation engine, no distributed worker safety claim. See QA report for actual tests and blockers. Full frontend build, PostgreSQL, backup/restore and real providers must be validated before any promotion.
