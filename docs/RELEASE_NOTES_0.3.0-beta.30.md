# XtraPEC 0.3.0-beta.30 — Feature freeze candidate / Candidata funzionale

25/11/2026. Base beta.29 effettivamente collaudata sulla VPS: 242 PASS, 2 SKIP; hardening e smoke PG PASS; Trivy 79 HIGH/1 CRITICAL. Beta.30 non ancora collaudata su Docker. Nessun deploy/push.

## Italiano
- PostgreSQL esterno 17: modalità bootstrap separata, file segreto e CA read-only, verifica TLS completa e preflight; integrato default.
- Footer autenticato: dialog versione, note locali bilingui e verifica esplicita Docker Hub latest per entrambe le immagini, con cache e stati veritieri.
- Monitoraggio host: collector Linux opzionale, misure reali e soglie >80%/>90%, transizioni persistenti e notifiche admin; DB remoto distinto, nessun socket Docker.
- Schema additivo 024_storage_monitor; compatibilità lettura backup logici 023 su clone 024, runtime alert escluso. Nessun cambio dati PEC.
- QA: correla Docker inspect/config export/DiffIDs e Trivy; prova TLS PostgreSQL isolata con rifiuto hostname errato; gate HIGH/CRITICAL invariato. Rebuild gosu non ripetuto senza sorgente ufficiale verificabile.

## English
- External PostgreSQL 17: separate bootstrap mode, read-only secret and CA, verify-full TLS and preflight; integrated mode default.
- Authenticated footer dialog: local bilingual notes and explicit Docker Hub latest check for both images, with bounded caching and truthful states.
- Host monitoring: optional Linux collector, real measurements, >80%/>90% thresholds, persistent admin alert transitions; remote database distinguished; no Docker socket.
- Additive schema 024_storage_monitor; schema 023 portable backup readability on a 024 clone, runtime state excluded. No PEC changes.
- QA correlates Docker inspect/exported config/ordered DiffIDs/Trivy and exercises isolated PostgreSQL TLS hostname verification. Strict HIGH/CRITICAL gate unchanged. No unverified gosu replacement.

See `docs/content/funzioni-030b30.md`, `docs/content/en/features-030b30.md`, `docs/QA_0.3.0-beta.30.md` and security review. Do not deploy or publish until acceptance and explicit approval.
