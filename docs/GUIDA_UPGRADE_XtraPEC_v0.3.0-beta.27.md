# Aggiornamento XtraPEC 0.3.0-beta.27 / Upgrade guide

Sorgenti development preview, schema invariato 023. Nessun deploy automatico. Conservare lo stack Portainer esistente `xtrapec`, i mount reali PostgreSQL, EML, backup, chiave di cifratura applicativa e chiave di recupero. Non sostituire il Compose dell'istanza con un esempio che riferisce nomi legacy di volume differenti. Nessun `down -v`, reset, prune o rotazione chiavi.

## Fase 1 — build e lockfile (non cambia i container live)

```
cd /opt/xtrapec
unzip XtraPEC_v0.3.0-beta.27_SOURCE_REVIEWED.zip
cd XtraPEC_v0.3.0-beta.27
bash scripts/build_local_0.3.0-beta.27.sh
```

Il lockfile effettivo è incluso nella revisione documentale dei sorgenti beta.27 ed è stato validato rispetto al manifest; non rigenerarlo arbitrariamente. La build usa Node 22 e `npm ci`. Conservare gli ID delle immagini. Il report del 25/11/2026 contiene un audit npm senza segnalazioni e SBOM delle immagini, ma il gate HIGH/CRITICAL è bloccato. Non aggiornare Portainer né promuovere a RC1. Consultare i [requisiti di sistema](docs/content/requisiti-sistema.md) e il rapporto di sicurezza. Contatto: private reporting channel (pending verification); repository previsto: https://github.com/fdm91github/xtrapec.

## Fase 2 — collaudi isolati, su host con risorse adeguate

```
bash scripts/qa_pg_030b27.sh smoke
bash scripts/security_review_030b27.sh
```

Solo dopo smoke e verifica risorse, su laboratorio dedicato:

```
bash scripts/qa_pg_030b27.sh full
```

Nessun collegamento allo stack in esercizio, nessuna porta DB pubblicata, nessun provider reale. Il test full crea 500.000 record PEC e 15.000 utenti sintetici (non 500.000 EML) e misura handler/query/ACL, non traffico HTTP. Consuma CPU/RAM/disco anche se isolato: non eseguire sul server produttivo se manca capacità. Lo scanner usa archivi temporanei di immagini, necessita Internet e spazio; non pubblica immagini. Restituire i report `qa-pg-*`, `qa-security-*` e lockfile dopo revisione. HIGH/CRITICAL, scan incompleto o errori di restore/blocco impediscono la promozione. Non usare output o log con credenziali reali. Non procedere con RC1 finché non completati hardening, gate e review finale.

## Fase 3 — eventuale deploy solo dopo esiti e autorizzazione

Congelare invii/scritture, backup DB+EML coerente e verifica restore isolato con le procedure esistenti; verificare `docker inspect` dei mount dei servizi reali. Conservare l'intero YAML effettivo e le variabili BACKUP_* funzionanti, inclusi mount e chiavi. Schema 023 invariato rispetto a beta.26. Cambiare solo i tag delle immagini API, migrate, worker e web a `0.3.0-beta.27`; preflight senza worker, smoke test UI e ACL, poi singolo worker. Se rollback necessario, mantenere i dati e chiavi, verificare compatibilità e riconciliare invii; non ripristinare a caso un vecchio dump. Nessuna modifica eseguita automaticamente da questa guida.

EN: build-only first; archive the genuinely generated npm lockfile. Run isolated PostgreSQL smoke and dependency/image scans; full synthetic load only on adequately provisioned lab. Keep real stack, mounts, keys and existing backup settings; do not apply legacy volume names blindly. No migration beyond 023, no automatic deployment or publication. Evidence, hardening and restore acceptance remain mandatory before RC1.


## Correzione del runner QA / QA runner fix

**Collaudo PostgreSQL (25/11/2026):** l'autore ha inviato l'output del test `full`: la build del runner è riuscita, ma `createdb` ha fallito sul socket Unix prima dell'avvio dei test. Causa più probabile: `pg_isready` ha rilevato il postmaster temporaneo durante l'inizializzazione Docker. Corretto lo script QA: attesa della query `SELECT 1` su TCP autenticato, timeout di connessione, comandi amministrativi TCP e raccolta di log/stato del container prima della pulizia. Controllo sintattico e percorso positivo con Docker simulato riusciti; nessun collaudo PostgreSQL reale completato. Non eseguire smoke/full su un host produttivo con 2 GB di RAM: i limiti dei due container QA raggiungono complessivamente 3,5 GiB, oltre a sistema e servizi esistenti. Preferire un host di laboratorio separato (indicativamente almeno 4–6 GiB per smoke, 8 GiB per full). Nessuna modifica alle immagini o allo schema.

**PostgreSQL QA (2026-11-25):** maintainer's full run built the runner, but `createdb` failed on the Unix socket before application testing. Likely cause: the readiness probe detected the transient initialization postmaster. QA script now waits for an authenticated TCP `SELECT 1`, uses TCP for all PostgreSQL administration, sets a connection timeout, and preserves diagnostic logs and state before cleanup. Shell syntax and the simulated-Docker success path passed; real PostgreSQL acceptance remains unverified. Run on a separate adequately provisioned lab host, never the live 2 GB VPS. No image or schema changes.

## Nuova evidenza PostgreSQL — 25/11/2026

Il test `full` della beta.27 con runner corretto è terminato con PASS, PostgreSQL 17.12: migrazioni 001–023, upgrade 022→023 (cursore 123 conservato), due test lock, perdita reale di connessione, clone logico DB/EML con SHA-256 campione e ripristino nativo del piccolo clone (`2|1|1|023_backups|0|1`). Dataset sintetico: 500.000 messaggi, 15.000 utenti, seed 59,64 s, quattro lettori; isolamento ACL e revoca verificati. 48 campioni per operazione: cursore mediana 298,702 ms / p95 627,540 ms; offset 525,335 / 914,418 ms; full-text 5.173,083 / 6.821,416 ms. Handler + PostgreSQL + serializzazione, non HTTP né SLA. Il termine `contract` compare in ogni oggetto sintetico e il conteggio è esatto: diagnosticare con query selettive e EXPLAIN su laboratorio prima di modificare indici o ACL. Il test nativo riguarda il piccolo clone, non l'intero archivio da 500.000 EML. Le evidenze sono state fornite dall'autore e confrontate con l'archivio dei log. Non ripetere carichi su VPS produttivi da 2 GB. Il gate vulnerabilità delle immagini resta bloccato.

## PostgreSQL evidence — 2026-11-25

The corrected beta.27 full run passed on PostgreSQL 17.12: migrations, preserved cursor, two lock tests, real connection loss, isolated logical backup/restore with sample EML hash, native restore of the small clone, and ACL checks. Synthetic dataset 500,000 messages, 15,000 users, four readers. Median/p95 (ms): cursor 298.702/627.540, offset 525.335/914.418, full-text 5173.083/6821.416. No HTTP concurrency or production capacity claim. The common search term matches all synthetic subjects; investigate selective searches and query plans. Image vulnerability gate remains blocked.
