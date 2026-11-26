# XtraPEC 0.3.0-beta.27 — consolidamento UI e gate di sicurezza

25/11/2026 — development preview. Numerazione consecutiva dalla beta.26, su richiesta dell'autore. Schema invariato `023_backups`, nessuna nuova migrazione. Nessuna pubblicazione o intervento sullo stack.

## Italiano

- Piani backup: nome, conteggio categorie e contenuti espandibili; destinazione e pianificazione separate. Storico operazioni con nome/data, tipo e stato separati. Dettaglio in griglia semantica adattiva, label e valori, categorie elencate, hash ed errori lunghi a capo; valori non disponibili non inventati. Primitiva condivisa UiStackedCell/UiDetailList, Design Policy v2.11, traduzioni IT/EN.
- SECURITY.md bilingue con divulgazione coordinata e segnalazione privata GitHub da abilitare prima della pubblicazione. Obiettivo di risposta 7 giorni, non SLA. Nessun indirizzo inventato.
- Vite 6.1.0 → 6.4.6 per GHSA-p4f5-76q4-ffq7; dev/preview solo localhost. Risolutore lockfile npm effettivo e gate integrità/manifest/`npm ci`; nessun lockfile fittizio. Inventario preliminare CycloneDX dichiarato incompleto.
- Script `security_review_030b27.sh` per npm audit, SBOM CycloneDX della risoluzione e immagini API/web/PostgreSQL, Trivy e gate HIGH/CRITICAL o errore scansione; evidenze non ancora acquisite. CI/pre-pubblicazione predisposte, da eseguire e verificare. Le immagini finali multiarch vanno valutate per digest.
- Script `qa_pg_030b27.sh smoke|full`: PostgreSQL 17 usa e getta, migrazione, backup/restore isolato DB+EML, lock e perdita connessione, pg_dump/restore, query e ACL sotto carico. Smoke 10k PEC/100 utenti, full 500k/15k. Nessun volume o segreto live; carico limitato a risorse test. Non benchmark HTTP.
- Collaudi riferiti dall'autore: PEC e SMTP personali e Web Push smartphone/Windows funzionanti. LDAP non collaudato in directory reale. Nessun retest della beta.27 su provider reali.

QA effettiva: 163 test backend PASS, 2 skip PostgreSQL e 8 moduli non raccolti per ldap3 assente; 20 nuove fixture Chromium responsive IT/EN chiaro/scuro, static design gate. Registry e Docker/PostgreSQL/scanner non disponibili: lockfile definitivo, build TS/Vite, audit e SBOM completo, test PG reali e review finale non eseguiti. Consultare QA e SECURITY_REVIEW. Il punto 8 (hardening, evidenze e compliance) resta prossimo; no RC1 automatica.

## English

Consecutive beta.27 development preview based on beta.26, unchanged schema 023. Structured, responsive backup plan/history/detail views with shared primitives and bilingual text. Bilingual SECURITY.md and a preliminary security review; GitHub private reporting must be enabled. Vite 6.4.6 addresses the cited upstream dev-server advisory; dev and preview bind to loopback. Real npm lock resolution and validation required; declared incomplete CycloneDX inventory included, not a deployment SBOM. Isolated PostgreSQL migration/clone/lock/fault/native restore and metadata load harness, plus local-image SBOM/vulnerability gate prepared, not executed here. 163 runnable backend tests and 20 measured CSS fixtures passed, two PG skips and eight LDAP collection errors. Maintainer reports live personal PEC/SMTP and Web Push mobile/Windows acceptance; not independent beta.27 tests. LDAP and other integrations remain to validate. No deploy, publication or claim of compliance/RC readiness.


## Aggiornamento delle evidenze — 25/11/2026

Ricevuti dall'autore il lockfile npm e l'archivio QA. Il lockfile è stato acquisito byte per byte e validato contro `frontend/package.json`: 121 voci risolte, formato 3 e integrità dei riferimenti al registry. L'audit npm non segnala vulnerabilità; ciò non dimostra l'assenza di vulnerabilità non note. Le scansioni Trivy del 25/11/2026 alle 03:26 UTC hanno prodotto SBOM CycloneDX effettivi (frontend 121, API 166, web 72, PostgreSQL 51 componenti). Il gate è **BLOCKED**: API 8 CRITICAL / 95 HIGH, web 0 / 1, PostgreSQL 1 / 26; contano le occorrenze per pacchetto, non CVE univoche. La directory `qa-pg-smoke-OqvngC2N/` è vuota: nessun log, report o esito di restore disponibile, quindi PostgreSQL non è collaudato. Le immagini scansionate risultano identificate nei report; nessuna attestazione di build pulita ripetuta in questo ambiente. PEC, SMTP personale e Web Push restano collaudi riferiti dall'autore. LDAP, Graph/Exchange, syslog e storage remoto non sono collaudati end-to-end. Nessuna RC1 o pubblicazione autorizzata.

## Evidence update — 2026-11-25

The maintainer supplied the actual npm lockfile and QA archive. The lockfile matches the manifest (121 resolved entries, format 3, registry integrity fields). npm audit reports zero findings, not proof of absence of unknown vulnerabilities. The image scans generated actual CycloneDX SBOMs (frontend 121, API 166, web 72, PostgreSQL 51 components), but the HIGH/CRITICAL gate is **BLOCKED**: API 8 CRITICAL / 95 HIGH, web 0 / 1, PostgreSQL 1 / 26. Counts are package findings, not distinct CVEs. The PostgreSQL smoke directory is empty, so migration, clone, fault and load acceptance is unverified. No clean rebuild or production deployment was independently performed. Provider tests remain as reported by the maintainer. Public RC remains blocked pending remediation, repeat scans, PostgreSQL evidence, hardening and the compliance review.

Revisione documentale e lockfile, nessun cambio versione/schema o codice applicativo. / Documentation and lockfile revision; no application or schema change.


## Correzione del runner QA / QA runner fix

**Collaudo PostgreSQL (25/11/2026):** l'autore ha inviato l'output del test `full`: la build del runner è riuscita, ma `createdb` ha fallito sul socket Unix prima dell'avvio dei test. Causa più probabile: `pg_isready` ha rilevato il postmaster temporaneo durante l'inizializzazione Docker. Corretto lo script QA: attesa della query `SELECT 1` su TCP autenticato, timeout di connessione, comandi amministrativi TCP e raccolta di log/stato del container prima della pulizia. Controllo sintattico e percorso positivo con Docker simulato riusciti; nessun collaudo PostgreSQL reale completato. Non eseguire smoke/full su un host produttivo con 2 GB di RAM: i limiti dei due container QA raggiungono complessivamente 3,5 GiB, oltre a sistema e servizi esistenti. Preferire un host di laboratorio separato (indicativamente almeno 4–6 GiB per smoke, 8 GiB per full). Nessuna modifica alle immagini o allo schema.

**PostgreSQL QA (2026-11-25):** maintainer's full run built the runner, but `createdb` failed on the Unix socket before application testing. Likely cause: the readiness probe detected the transient initialization postmaster. QA script now waits for an authenticated TCP `SELECT 1`, uses TCP for all PostgreSQL administration, sets a connection timeout, and preserves diagnostic logs and state before cleanup. Shell syntax and the simulated-Docker success path passed; real PostgreSQL acceptance remains unverified. Run on a separate adequately provisioned lab host, never the live 2 GB VPS. No image or schema changes.

## Nuova evidenza PostgreSQL — 25/11/2026

Il test `full` della beta.27 con runner corretto è terminato con PASS, PostgreSQL 17.12: migrazioni 001–023, upgrade 022→023 (cursore 123 conservato), due test lock, perdita reale di connessione, clone logico DB/EML con SHA-256 campione e ripristino nativo del piccolo clone (`2|1|1|023_backups|0|1`). Dataset sintetico: 500.000 messaggi, 15.000 utenti, seed 59,64 s, quattro lettori; isolamento ACL e revoca verificati. 48 campioni per operazione: cursore mediana 298,702 ms / p95 627,540 ms; offset 525,335 / 914,418 ms; full-text 5.173,083 / 6.821,416 ms. Handler + PostgreSQL + serializzazione, non HTTP né SLA. Il termine `contract` compare in ogni oggetto sintetico e il conteggio è esatto: diagnosticare con query selettive e EXPLAIN su laboratorio prima di modificare indici o ACL. Il test nativo riguarda il piccolo clone, non l'intero archivio da 500.000 EML. Le evidenze sono state fornite dall'autore e confrontate con l'archivio dei log. Non ripetere carichi su VPS produttivi da 2 GB. Il gate vulnerabilità delle immagini resta bloccato.

## PostgreSQL evidence — 2026-11-25

The corrected beta.27 full run passed on PostgreSQL 17.12: migrations, preserved cursor, two lock tests, real connection loss, isolated logical backup/restore with sample EML hash, native restore of the small clone, and ACL checks. Synthetic dataset 500,000 messages, 15,000 users, four readers. Median/p95 (ms): cursor 298.702/627.540, offset 525.335/914.418, full-text 5173.083/6821.416. No HTTP concurrency or production capacity claim. The common search term matches all synthetic subjects; investigate selective searches and query plans. Image vulnerability gate remains blocked.
