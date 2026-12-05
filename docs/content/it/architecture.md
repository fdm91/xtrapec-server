# Architettura e dati

## Flusso dei dati

Browser → HTTPS reverse proxy → web frontend → API FastAPI → PostgreSQL. Il worker comunica con PostgreSQL, volume EML, provider IMAP/SMTP e canali notifiche configurati. Il migrator è one-shot e precede API/worker. DB e API sono interni; il proxy accede soltanto al web. Il volume EML e il DB formano un insieme coerente: backup separati nel tempo possono creare riferimenti mancanti. L'API applica ACL server-side; il frontend non è una barriera di sicurezza. Il worker combinato coordina code e sync; non presumere HA distribuita semplicemente aumentando repliche. Vedi [installazione](installation.md) e [recovery](recovery.md).


## Componenti
Frontend React/TypeScript, backend FastAPI, PostgreSQL con migrazioni Alembic, worker Python IMAP/SMTP e job, Nginx web. API e worker condividono DB e archivio; il web inoltra le API, non accede direttamente al DB. Il migrator è un job separato. Un coordinatore combined per default; modalità split e concorrenza solo dopo collaudo. Storage EML separato e cifrato; PostgreSQL conserva dati e indici, audit e code. Nessuna dipendenza da servizi cloud obbligatori per il funzionamento base.

## Dati e scalabilità
Paginazione, ACL prima di conteggi/risultati, indici e ricerca cieca dopo 0.6.0. Ricerca parola esatta non equivalenza a FTS; substring limitata. Misurare PostgreSQL con dataset rappresentativi, query plan e carico reale, controllare RAM su EML grandi, spazio WAL/backup e tempo restore. Le dimensioni suggerite non sono SLA. Non dichiarare HA, failover automatico multi-worker o prestazioni a 500.000 PEC senza collaudi specifici.

## Archivi storici e PST
Import PST opzionale CLI, mai automatico. Conservare originale PST; parsing `readpst` in ambiente offline senza segreti applicativi, staging immutabile con manifest/hash, mapping esplicito cartelle/direzione, dry-run `python -m app.cli.import_pst --sha256 HASH --mailbox-id UUID --mapping /imports/pst/map.json`, solo dopo backup e test usare apply su PostgreSQL isolato. Ledger riduce duplicazioni dello stesso archivio/byte, non garantisce equivalenza semantica o dedup IMAP successivo. EML ricostruito non è originale certificato; conservare PST. Provider e PST reali richiedono accettazione separata.

## Flussi e confini di persistenza

Il browser accede al web tramite HTTPS/proxy; il web inoltra le richieste applicative all'API, che valida sessione, ACL e stato prima di operare sul DB e sui file. Il migrator applica lo schema prima dei writer. Il worker sincronizza IMAP, correla ricevute ed elabora job come campagne, notifiche e backup secondo modalità configurata. L'invio singolo dal composer segue il percorso API/SMTP con tentativo persistente; non va confuso con il worker bulk. PostgreSQL conserva identità, configurazione, metadati, dati operativi e riferimenti file; il volume EML conserva originali cifrati e altri file protetti. Backup spool e chiave di backup hanno funzioni distinte dalla chiave applicativa. Per un ripristino coerente occorrono tutti gli elementi pertinenti, non solo dump DB. Non scalare coordinatori indiscriminatamente: lock, modalità e limiti sono specifici. Gli indici ciechi e la ricerca limitata su campi cifrati comportano trade-off di prestazione e informazione; dimensionare con carico reale. I test sintetici non misurano automaticamente prestazioni di centinaia di migliaia di PEC.

## Packaging della candidata 0.8.2

La nuova immagine API usa Python 3.13 su Alpine e mantiene UID/GID `10001:10001`; le dipendenze runtime sono vincolate alle versioni osservate nel laboratorio AMD64. `pip` ed `ensurepip` non sono disponibili nel runtime; il target `qa` è esclusivamente per test, non per installazione. Web usa Nginx non-root sulla porta interna `8080`; la porta host resta `127.0.0.1:${APP_HTTP_PORT:-8088}`. Il proxy Docker/NPM deve raggiungere l'alias Web su `8080`, non `80`. PostgreSQL 17 integrato parte direttamente come utente `postgres` senza `gosu` e senza correzione automatica dei proprietari dei volumi da root. Non sostituire immagini o porta interna separatamente.

Per upgrade, prima verificare UID/GID effettivi della nuova immagine in laboratorio e proprietari/permessi di PGDATA e mount esistenti; i volumi nominati fresh sono gestiti da Docker, i bind mount devono essere predisposti dal gestore. Non eseguire `chmod -R 777` o chown indiscriminati: in caso di differenza arrestare il piano, verificare un clone con backup coerente DB/EML/chiavi e concordare la correzione mirata. Mantenere nome progetto, volumi e chiave. La nuova candidata non è ancora approvata per deploy; verificare CI, immagini/digest, QA, restore e documentazione HTTPS prima del rilascio.


## Android 0.8.3

La coda native push 0.8.3 è additiva (schema 037) e processata dal worker coordinatore/combinato, separata da Web Push/email. HTTPS verso gateway fisso del manutentore; credenziali FCM solo nel suo runtime. Nessun servizio aggiuntivo obbligatorio per l'installazione, nessun dato PEC al gateway. Guasto push non blocca posta. Gateway/app e collaudo ancora mancanti: [contratto](release-notes.md).


## Gateway push 0.1.0

Servizio centrale candidato implementato nel repository server, separato dalle istanze. Contratto 2 con App Check monouso, challenge FCM, grant vincolato, rate limit e segreto solo al manutentore. Non ancora operativo; vedere [Gateway push](push-gateway.md) per configurazione, sicurezza e test.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.
