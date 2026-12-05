# XtraPEC — stato di sviluppo / Development status

IT: Qualificazione privata pre-1.0.0: il sorgente di sviluppo conserva la versione interna 0.8.3. La suite corrente richiede 449 test backend superati, esattamente cinque skip riservati a PostgreSQL; il laboratorio nativo deve recuperare tutti e cinque (tre test lock/concorrenza MFA/passkey e due test applicativi), oltre a migrazioni, gateway, verifiche TLS/CMS/CRL, smoke Compose e scansioni/SBOM delle quattro immagini. Nessuna modifica applicativa, delle dipendenze o dello schema. Questo e un collaudo interno, non una release 1.0.0; la candidata versionata e tutti i gate di pubblicazione, backup/restore, performance, browser e provider reali restano obbligatori.

EN: Private pre-1.0.0 qualification: development sources retain internal version 0.8.3. The current backend suite requires 449 passes and exactly five PostgreSQL-only skips; native qualification must run all five (three locking/MFA/passkey concurrency tests and two application concurrency tests), alongside migrations, gateway, TLS/CMS/CRL, Compose smoke and raw scans/SBOM for all four images. No application, dependency or schema changes. This is internal qualification, not a 1.0.0 release; the versioned candidate and all publication, backup/restore, performance, browser and live provider gates remain mandatory.

Last observed hosted CI: 449 passed, 5 skipped, 22 warnings; 3 PostgreSQL tests, migration 037, frontend, docs/Compose and gateway PASS at `5cd6fe3`. New local qualification NOT_RUN. Publication BLOCKED. [IT](docs/content/it/first-release-candidate.md) / [EN](docs/content/en/first-release-candidate.md).

## Private build host qualification / Qualificazione host di build privato (2026-12-05)


Private build tooling now supports a second explicitly approved WSL2 laboratory profile alongside the existing dedicated Linux profile. Both require the exact clean private development commit, original hashed inputs, private rootless Docker, exclusive lock, resource and storage checks, unchanged native/runtime tests, raw scans and SBOMs. No change to deployment settings, API, UI, data, dependencies or schema. Performance acceptance and full qualification on the new host remain pending; public release is blocked.


Gli strumenti di build privata supportano un secondo profilo di laboratorio WSL2 esplicitamente autorizzato, mantenendo il profilo Linux dedicato. Entrambi richiedono commit di sviluppo privato esatto e pulito, input originali con hash, Docker rootless privato, lock esclusivo, verifica risorse/spazio, test nativi/runtime, scan raw e SBOM invariati. Nessuna modifica a installazione, API, UI, dati, dipendenze o schema. Accettazione performance e qualifica completa sul nuovo host ancora pendenti; pubblicazione bloccata.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.
