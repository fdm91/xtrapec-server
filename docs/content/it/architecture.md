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
