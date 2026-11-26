# XtraPEC 0.3.0-beta.29 — Security & hardening

25/11/2026. Candidata QA, non distribuire. Nessuna migrazione oltre `023_backups`, nessuna nuova macrofunzionalità.

## Italiano

- Riduzione privilegi API/worker/migrate, no-new-privileges anche web, nessuna modifica al modello di avvio PostgreSQL.
- Header no-store/nosniff direttamente all'entrypoint ASGI, log HTTP senza query, oscuramento parametri SQL, esclusione comuni file segreti dai contesti di build.
- Starlette 1.10.0 già risolta nella beta28; lockfile frontend conservato salvo versione.
- Base Debian Trixie ufficiale aggiornata e PostgreSQL 17 Alpine derivato QA con aggiornamenti; tentativo opzionale di build dello stesso modulo gosu v1.20.0 con Go 1.27.4 solo previa verifica fonte e metadati, altrimenti mantenere l'originale. Non dichiarare CVE risolte senza report.
- Runner QA low-memory sequenziale: build, controlli runtime, regressioni, SBOM/Trivy, smoke PG; gate invariato. Guida hardening, threat assessment preliminare, DR e matrice NIS2/GDPR non certificativa. Pubblicazione beta29 bloccata.
- Beta30: PostgreSQL esterno, modale versione e aggiornamenti Docker Hub dopo login, monitoraggio storage host. RC1 dopo collaudo, gate e approvazione.

## English

- Reduced API/worker/migrate privileges, no-new-privileges for web, upstream PostgreSQL startup preserved.
- Direct ASGI no-store/nosniff, query-free HTTP access logs, hidden SQL bind parameters and common secret files excluded from build contexts.
- Pin the previously tested Starlette 1.10.0; frontend dependency graph unchanged except root version.
- Updated official Debian Trixie base and QA-only PostgreSQL 17 Alpine derivative; optional exact upstream gosu module rebuild with Go 1.27.4 only if verified, otherwise retain upstream. No claim of CVE remediation until scanned.
- Sequential low-memory build/runtime/regression/SBOM/Trivy/PG smoke, unchanged gate, preliminary assessment, bilingual hardening, DR and NIS2/GDPR support matrix. No beta29 publication.
- Beta30 features reserved; RC1 requires security gates, manual acceptance and explicit approval.
