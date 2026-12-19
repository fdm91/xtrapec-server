# XtraPEC — stato di sviluppo / Development status

## 1.1.0 — candidata / candidate

Schema `041_admin_controls`. [Guida IT/EN](docs/ADMIN_1.1.0.md). Collaudo e pubblicazione ancora da approvare. Le funzionalità non validate restano in valutazione per la 1.2.0. I gate di sicurezza e ripristino restano obbligatori.

Acceptance and publication are pending. Unvalidated features remain under consideration for 1.2.0. Security and recovery gates remain mandatory.

## 1.0.0 — interoperabilità IMAP / IMAP interoperability (2026-12-09)

Correzione interoperabilità IMAP: dopo il login sono ammesse al massimo otto risposte CAPABILITY complete, tutte byte per byte identiche; risposte discordanti o malformate bloccano l'operazione. Solo il flag transitorio `\Recent`, gestito dal server, è escluso dal confronto delle prove. UID, UIDVALIDITY, data, dimensione, byte EML, flag persistenti, quota, vault e ripristino completo recente restano vincolanti. Le prove diagnostiche su Aruba e PosteCert hanno completato cancellazione e ripristino del solo EML sintetico in cartelle nuove; non costituiscono accettazione del worker o della candidata modificata. Due nuove regressioni portano il gate backend atteso a 582 PASS e sei skip esclusivamente PostgreSQL da recuperare nel laboratorio TLS. Il verificatore offline accetta anche il suffisso temporale pytest in formato ore:minuti:secondi senza cambiare conteggi o requisiti. Nessuna modifica a schema, dipendenze, API o GUI; la retention resta disattivata per default e la pubblicazione bloccata.

IMAP interoperability fix: after login accept at most eight complete CAPABILITY replies only when byte-for-byte identical; conflicting or malformed replies block the operation. Only the server-owned transient `\Recent` flag is excluded from proof comparison. UID, UIDVALIDITY, date, size, EML bytes, persistent flags, quota, vault and recent complete restore remain mandatory. Diagnostic Aruba and PosteCert tests deleted and restored only one synthetic EML in newly created folders; this is not worker or modified-candidate acceptance. Two new regressions raise the expected backend gate to 582 passes and six PostgreSQL-only skips recovered in the TLS lab. The offline verifier also accepts pytest's hours:minutes:seconds elapsed suffix without changing counts or requirements. No schema, dependency, API or UI change; retention remains disabled by default and publication blocked.

## 1.0.0 — release QA regression (2026-12-09)

QA della release: allineato il test di regressione della versione OpenAPI e health alla 1.0.0. Restano obbligatori i controlli sulla versione esatta della candidata in configurazione applicativa, OpenAPI e health. Nessuna modifica a runtime, schema, dipendenze o GUI; qualificazione completa ancora pendente.

Release QA: align the OpenAPI and health version regression with 1.0.0. The assertions still require the exact candidate version across application settings, OpenAPI and health. No runtime, schema, dependency or UI change; full qualification remains pending.


## 1.0.0 — private version alignment / allineamento versione

IT: candidata privata 1.0.0 basata sulla qualificata 0.8.3; backend, frontend, versione visualizzata, tag di sviluppo, schema compatibilità e runner allineati. Nessuna nuova funzionalità o modifica delle dipendenze/schema. Restano obbligatori 580 PASS backend, sei skip PG recuperati sul laboratorio PostgreSQL, tutti gli altri gate nativi e scansioni/SBOM, QA, benchmark, DR, licenze, docs e publisher. Non rinominare gli artefatti 0.8.3; la nuova build non è ancora qualificata. Pubblicazione BLOCKED.

EN: private 1.0.0 candidate derived from qualified 0.8.3; align backend, frontend, visible version, development tags, compatibility schema and local runner. No new functionality, dependencies or schema. Preserve 580 backend passes, six PG skips recovered in PostgreSQL lab, all native gates and scans/SBOM, QA, performance, DR, licensing, docs and publisher gates. Do not relabel old artifacts. New build not qualified; publication BLOCKED.

The following entries describe historical development candidates / Le sezioni successive descrivono candidate storiche.

IT: Qualificazione privata pre-1.0.0: il sorgente di sviluppo conserva la versione interna 0.8.3. La suite corrente richiede 451 test backend superati, esattamente cinque skip riservati a PostgreSQL; il laboratorio nativo deve recuperare tutti e cinque (tre test lock/concorrenza MFA/passkey e due test applicativi), oltre a migrazioni, gateway, verifiche TLS/CMS/CRL, smoke Compose e scansioni/SBOM delle quattro immagini. Nessuna modifica applicativa, delle dipendenze o dello schema. Questo e un collaudo interno, non una release 1.0.0; la candidata versionata e tutti i gate di pubblicazione, backup/restore, performance, browser e provider reali restano obbligatori.

EN: Private pre-1.0.0 qualification: development sources retain internal version 0.8.3. The current backend suite requires 451 passes and exactly five PostgreSQL-only skips; native qualification must run all five (three locking/MFA/passkey concurrency tests and two application concurrency tests), alongside migrations, gateway, TLS/CMS/CRL, Compose smoke and raw scans/SBOM for all four images. No application, dependency or schema changes. This is internal qualification, not a 1.0.0 release; the versioned candidate and all publication, backup/restore, performance, browser and live provider gates remain mandatory.

Last observed hosted CI: 449 passed, 5 skipped, 22 warnings; 3 PostgreSQL tests, migration 037, frontend, docs/Compose and gateway PASS at `5cd6fe3`. New local qualification NOT_RUN. Publication BLOCKED. [IT](docs/content/it/first-release-candidate.md) / [EN](docs/content/en/first-release-candidate.md).

## Private build host qualification / Qualificazione host di build privato (2026-12-05)


Private build tooling now supports a second explicitly approved WSL2 laboratory profile alongside the existing dedicated Linux profile. Both require the exact clean private development commit, original hashed inputs, private rootless Docker, exclusive lock, resource and storage checks, unchanged native/runtime tests, raw scans and SBOMs. No change to deployment settings, API, UI, data, dependencies or schema. Performance acceptance and full qualification on the new host remain pending; public release is blocked.


Gli strumenti di build privata supportano un secondo profilo di laboratorio WSL2 esplicitamente autorizzato, mantenendo il profilo Linux dedicato. Entrambi richiedono commit di sviluppo privato esatto e pulito, input originali con hash, Docker rootless privato, lock esclusivo, verifica risorse/spazio, test nativi/runtime, scan raw e SBOM invariati. Nessuna modifica a installazione, API, UI, dati, dipendenze o schema. Accettazione performance e qualifica completa sul nuovo host ancora pendenti; pubblicazione bloccata.


### Query performance — private development qualification (2026-12-05)

The message list, mailbox summary and statistics disable PostgreSQL JIT only within their current transaction. The ordered message page selects authorized narrow ID/timestamp keys before loading the page in the same SQL statement; exact totals, filters, cursor/offset and ACLs are unchanged. PostgreSQL statistics compute the existing daily and mailbox aggregates with grouping sets; SQLite retains its separate aggregations. No global database setting, new dependency, schema migration, endpoint, user-facing string or permission change. The two mode-specific regression cases must pass on both SQLite and isolated PostgreSQL over verified TLS. The 500,000-message benchmark must be repeated with the original correctness and p95 budgets; performance acceptance is not yet established. No publication or production deployment is approved.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.

### Private runner and packaging / Runner privato e packaging (2026-12-05)

CI at `7a9aeccf`: scope, backend, frontend and gateway succeeded, docs-and-compose failed on the stale 449-pass packaging assertion; hosted native jobs intentionally skipped. The private WSL2 run passed 18 tests but stopped at the repeated builder inspection (exit 255). Private build qualification: drain the full default Docker builder inspection before accepting its driver, retaining `pipefail` and rejection of an unexpected driver or failed inspection. Align the packaging regression with the required 451 backend passes and five PostgreSQL-only skips; the runtime gate is unchanged. No application, schema, dependency, UI, release or production change. Full private build, PostgreSQL, performance and release acceptance remain pending.

Qualificazione build privata: consumare integralmente l'output dell'ispezione del builder Docker default prima di accettarne il driver, mantenendo `pipefail` e il rifiuto di un driver inatteso o di un'ispezione fallita. Allineare il test di packaging ai 451 test backend superati e ai cinque skip riservati a PostgreSQL già richiesti; il gate runtime resta invariato. Nessuna modifica applicativa, di schema, dipendenze, UI, release o produzione. Build privata completa, PostgreSQL, performance e accettazione del rilascio ancora pendenti.

### Non-root private QA fixture staging / Fixture QA private non-root (2026-12-05)

`bf81c9a` local OMEN run: 19/19 harness tests and frozen inputs PASS; all seven image targets built; gateway pytest stopped at permission denied before regression execution. Private build qualification: stage only source-manifest-verified test fixtures under the private run directory, with readable file/directory modes exclusively in that isolated copy. Non-root QA and read-only mounts are unchanged; never relax the checkout or private keys. The synthetic TLS key ownership helper accepts only the exact rootless socket for an approved laboratory profile. No application, dependency, schema, UI or production change; complete runtime qualification and public release remain blocked.

Qualificazione build privata: predisporre solo fixture di test verificate tramite il manifest sorgente nella directory privata del run, con permessi di lettura esclusivamente sulla copia isolata. QA non-root e mount in sola lettura invariati; non modificare i permessi del checkout o delle chiavi private. L'helper di proprietà delle chiavi TLS sintetiche accetta solo il socket rootless esatto del profilo di laboratorio approvato. Nessuna modifica applicativa, delle dipendenze, dello schema, della UI o della produzione; qualificazione runtime completa e pubblicazione ancora bloccate.

### PostgreSQL QA temporary filesystem / Filesystem temporaneo QA PostgreSQL (2026-12-05)

`da64b50` run: 23 harness tests and 56 staged fixtures PASS; 451 SQLite passes, five expected skips; native checks reached PostgreSQL TLS setup, then pytest could not create a temporary file. Private qualification: provide a bounded, non-executable ephemeral `/tmp` to the read-only PostgreSQL query-contract QA container so pytest file-descriptor capture and synthetic storage fixtures can run. Keep the root filesystem and test mounts read-only, non-root execution, capability restrictions and verified TLS unchanged. No application, schema, dependency, UI, production or release change. Both mode-specific PostgreSQL tests and all remaining release gates must still pass.

Qualificazione privata: predisporre una `/tmp` effimera, limitata e non eseguibile nel container QA PostgreSQL delle query, per consentire la cattura dei descrittori di pytest e le fixture di storage sintetiche. Filesystem radice e mount di test in sola lettura, utente non-root, restrizioni delle capability e TLS verificato restano invariati. Nessuna modifica applicativa, di schema, dipendenze, UI, produzione o rilascio. Entrambi i test PostgreSQL per modalità e tutti i gate residui devono ancora superare il collaudo.


### New PEC copy / Testo nuova PEC (2026-12-08)

IT: candidata 8fd82c5 preservata; nuovo codice compone email IT/EN dopo verifica autorizzazione e offre preview Android per dispositivo/sessione autenticati. Gateway contract 2, schema 037, conteggio test e APK beta.12 invariati. Nuovi casi nei test email e mobile esistenti; build/QA OMEN, integrazione Android e accettazione reali ancora da eseguire. Pubblicazione BLOCKED.

EN: preserved 8fd82c5 evidence; new code renders localized emails after authorization and provides device/session-scoped authenticated previews. Gateway contract 2, schema 037, test count and beta.12 APK unchanged. Existing email/mobile regressions extended; OMEN build/QA and Android integration/live acceptance pending. Release BLOCKED.


### 2026-12-08 — Deep offset


### Ottimizzazione paginazione profonda

Con PostgreSQL e offset da 10.000 senza cursore, il conteggio esatto e la pagina condividono una CTE materializzata delle sole chiavi autorizzate (ID e timestamp). ACL, filtri, ordinamento, conteggio anche oltre l'ultima pagina e limite rimangono invariati. Prime pagine, cursori e SQLite mantengono il percorso precedente. La nuova latenza va verificata sulla candidata con il benchmark canonico da 500.000 PEC; nessuna soglia è stata ridotta.


### Deep pagination optimization

For PostgreSQL offsets of 10,000 or more without a cursor, the exact count and page reuse a materialized CTE of authorized keys only (ID and timestamp). ACL, filters, ordering, exact total beyond the last page and limit remain unchanged. First pages, cursors and SQLite retain the previous path. Latency must be re-qualified on the candidate with the canonical 500,000-message benchmark; no budget is relaxed.

## 1.0.0 — rclone input qualification / Qualifica input rclone

Aggiornamento sicurezza rclone 1.0.0: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) usa Go 1.27.5, x/net 0.64.0 e x/crypto 0.60.0 per correggere CVE-2026-97044, 97047, 97048, 97049, 97050 e 97053. La qualifica privata del solo input ha verificato il delta esatto dei moduli, govulncheck sul sorgente e sul binario, Trivy e smoke isolato. Restano invariati i provider, il formato backup, le API, lo schema, la configurazione e le stringhe IT/EN. La build finale deve verificare il binario e la licenza installati, inventario Go, SBOM, scansioni complete e i percorsi backup/restore interessati. Conservare il precedente input e le evidenze; non distribuire candidate private. Licenze e sorgenti corrispondenti del nuovo input, inclusa la ricompilazione/ricombinazione ove richiesta, restano da riconciliare prima della pubblicazione.

rclone 1.0.0 security update: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) uses Go 1.27.5, x/net 0.64.0 and x/crypto 0.60.0 to address CVE-2026-97044, 97047, 97048, 97049, 97050 and 97053. Private input-only qualification verified the exact module delta, source and binary govulncheck, Trivy and isolated smoke. Providers, backup format, APIs, schema, configuration and Italian/English strings are unchanged. The final build must verify the installed binary and license, Go inventory, SBOM, full scans and affected backup/restore paths. Retain the prior input and evidence; do not distribute private candidates. Reconciliation of licenses and corresponding sources for the new input, including rebuild/relink where required, remains a publication gate.
