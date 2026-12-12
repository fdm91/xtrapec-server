# Preparazione della prima release

**1.0.0 — candidata privata.** La versione attuale richiede il runner locale autorizzato, non il workflow hosted storico. Riferimento schema 038, PostgreSQL 17 e AMD64. Build esatta, test, DR, licenze, documentazione verificata e publisher restano obbligatori. Non utilizzare artefatti o digest delle candidate precedenti come 1.0.0. I paragrafi successivi sono storico tecnico.

Questa è una candidata 0.8.2 (REV2) e non una versione pubblicata. Il workflow `candidate.yaml` può essere eseguito manualmente sul repository privato, dopo il successo della CI del commit esatto. Compila API, web e PostgreSQL 17 su un runner AMD64, registra le basi risolte per digest, esegue una prima installazione sintetica isolata, verifica health, versione e schema, conserva le immagini esatte in un archivio privato e le evidenze. Non effettua push a registri, non crea release o tag e non aggiorna alcuna istanza. L'archivio contiene immagini candidate, non digesti di manifest remoti. Non ricompilare per una successiva promozione; prima occorrono staging privato, verifica dei digest remoti, QA completa, sicurezza, DR, approvazioni e gate HTTPS della documentazione. L'archivio ha conservazione limitata, va custodito dal manutentore. La build non costituisce un'approvazione al rilascio. Non pubblicare log o artefatti privati. Il Compose ufficiale e l'env pubblico saranno asset della release approvata.

La prima importazione conserva la licenza e il comportamento della REV2; normalizzazione di soli whitespace, documenti di progetto e strumenti CI separati.

Il repository contiene esclusivamente i manuali della candidata corrente e gli strumenti attivi. Le migrazioni Alembic e i test di regressione restano completi. Le versioni interne precedenti sono archiviate separatamente; non sono release pubbliche supportate.

## Avvio esplicito della CI

Dal repository privato eseguire `gh workflow run ci.yaml --ref develop -R fdm91github/xtrapec`. Controllare `gh run list -R fdm91github/xtrapec --workflow ci.yaml --branch develop`. La CI deve terminare con successo sul commit esatto prima di avviare `candidate.yaml`. Nessuna pubblicazione automatica.

Il job frontend usa `NODE_PATH` verso `frontend/node_modules` dopo `npm ci`. Un controllo preliminare confronta il percorso e la versione TypeScript risolta dalla root con il lockfile; non richiede installazioni globali. In caso di errore correggere la CI e rieseguirla sul nuovo commit, senza saltare controlli.

Lo smoke test PostgreSQL genera una chiave di cifratura temporanea e mascherata per il solo database isolato della CI, verificata prima di Alembic. La migrazione 032 deve rifiutare chiavi mancanti o invalide; non usare chiavi o database di installazioni reali.

I test grafici del footer verificano le coordinate effettive degli elementi, anche su più righe, invece della rappresentazione CSS restituita da Chromium (`flex-end` o `flow-end`). Un controllo negativo rileva intenzionalmente un allineamento errato. Nessuna modifica a layout o CSS applicativi.

Il controllo di installabilità PWA avviene con Chromium completo e un profilo temporaneo non in incognito, eliminato al termine anche in caso di errore. Il controllo CDP deve riuscire; nessun errore di installabilità viene ignorato. Restano obbligatorie le prove del service worker, API, offline e riconnessione.

## Packaging della candidata 0.8.2

La nuova immagine API usa Python 3.13 su Alpine e mantiene UID/GID `10001:10001`; le dipendenze runtime sono vincolate alle versioni osservate nel laboratorio AMD64. `pip` ed `ensurepip` non sono disponibili nel runtime; il target `qa` è esclusivamente per test, non per installazione. Web usa Nginx non-root sulla porta interna `8080`; la porta host resta `127.0.0.1:${APP_HTTP_PORT:-8088}`. Il proxy Docker/NPM deve raggiungere l'alias Web su `8080`, non `80`. PostgreSQL 17 integrato parte direttamente come utente `postgres` senza `gosu` e senza correzione automatica dei proprietari dei volumi da root. Non sostituire immagini o porta interna separatamente.

Per upgrade, prima verificare UID/GID effettivi della nuova immagine in laboratorio e proprietari/permessi di PGDATA e mount esistenti; i volumi nominati fresh sono gestiti da Docker, i bind mount devono essere predisposti dal gestore. Non eseguire `chmod -R 777` o chown indiscriminati: in caso di differenza arrestare il piano, verificare un clone con backup coerente DB/EML/chiavi e concordare la correzione mirata. Mantenere nome progetto, volumi e chiave. La nuova candidata non è ancora approvata per deploy; verificare CI, immagini/digest, QA, restore e documentazione HTTPS prima del rilascio.


## Android 0.8.3

**0.8.3:** nuovo ramo di sviluppo per notifiche Android. Le evidenze, i digest e il kit di pubblicazione 0.8.2 descritti in questa pagina sono storici e non si trasferiscono alla nuova candidata. Gateway, APK contract 2, migrazione e QA sono bloccanti. Nessuna release pubblica.

## Dipendenze native 0.8.3 — candidata privata

L'API Linux AMD64 passa a psycopg C 3.3.2, compilato esclusivamente dal sdist ufficiale con SHA256 verificato, setuptools 80.3.1 e wheel 0.46.3 in stage separato. libpq/libpq-dev Alpine 18.7-r0 sono fissati; runtime e QA condividono le dipendenze, PSYCOPG_IMPL=c e controllo versione build/runtime, nessuna wheel psycopg-binary o toolchain nel runtime. Il client libpq 18.7 non modifica il server PostgreSQL 17 o lo schema 037. Il laboratorio ha superato TLS verify-full, rifiuto CA/hostname errati, migrazione e regressioni; la CI integrata ripete questi controlli sulle immagini effettive e registra hash, linkage e scansioni raw. Per sviluppo locale servono compilatore e header libpq; gli utenti delle immagini approvate non devono installarli. Il gateway fissa la wheel musllinux gRPC 1.85.4 e l'hash del modulo cygrpc già verificati; i marker BoringSSL e TLS del laboratorio non attestano il commit sorgente della wheel. Nessuna modifica GUI, stringhe IT/EN, API, permessi, dati, configurazione o formato backup. Non modificare stack live; mantenere backup coerente e restore verificato, usare soltanto digest approvati. In caso di failure non promuovere la candidata. Remediation OpenSSL di sistema/cryptography, review advisories, QA/DR, test provider/FCM, documentazione HTTPS e approvazioni restano bloccanti. Nessuna nuova immagine qualificata o release attestata prima della CI esatta.

## Gate candidata 0.8.3: identità e copertura delle scansioni

Il gate privato richiede report raw e SBOM CycloneDX di API, Web, PostgreSQL e gateway centrale della stessa candidata. Verifica SHA256 dei byte della configurazione nell'archivio Docker, tag locale, piattaforma linux/amd64, revisione/versione OCI e DiffID contro report e SBOM; ricontrolla le identità dopo l'archiviazione. Non sono digest di registry né una verifica indipendente dei byte dei layer. Blocca HIGH, CRITICAL, UNKNOWN, finding senza severità valida, segreti, report mancanti/malformati, SBOM non corrispondenti e gli advisory obbligatori CMS/CRL e Go anche a severità inferiore. Il gateway ha target QA/runtime con layer comuni, 18 test sintetici, import/CRC32C/App Check e assenza credenziali; archivio separato e solo privato, mai asset cliente. Il gate non attesta recapito FCM, restore, QA completa, provenienza/firma registry o review indipendente. Nessun parametro, schema, GUI, stringa IT/EN o configurazione di installazione cambia. Il blocco esplicito OpenSSL resta attivo prima di ogni build candidata; i test del validatore non autorizzano il rilascio. Se manca un controllo, correggere e ripetere sul commit esatto senza escludere finding. Nessun deploy o rollback richiesto per questi soli strumenti CI.

## Passkey Android — integrazione privata 0.8.3

Recuperata selettivamente l'associazione DAL e WebAuthn nativa dal laboratorio precedente, senza il trasporto FCM legacy. Due parametri ambiente opzionali, default vuoti; nessuna migrazione o nuova dipendenza, nessuna modifica GUI. Origin Android derivata solo dal certificato di firma configurato, HTTPS/RP esatti e cookie Secure; verifica firma, UV, challenge, CSRF, MFA e contatore invariate. Discovery pubblica no-store e 404 senza associazione; Nginx inoltra il percorso esatto. Push contract 2 invariato. Aggiunti test HTTP con ES256 e attestation sintetiche, casi negativi e policy entrambi i fattori; esito da CI esatta. Collaudo fisico, proxy HTTPS, review e tutti i gate di release restano obbligatori. Per disattivare svuotare i due parametri dopo aver verificato fattori alternativi; nessuna cancellazione automatica delle passkey.

### Candidata privata 0.8.3 — integrazione nativa

Il percorso privato rootless integra gli input firmati OpenSSL 3.5.9-r9000, Cryptography 50.0.2 con OpenSSL 4.0.3 e gRPC 1.85.4 con backport BoringSSL, preservando il lock libpq 18.7-r0 e il binario rclone qualificato. Le ricette effettive sono generate dal sorgente esatto, non dalle immagini sperimentali; tutti gli hash, le prove native, TLS/CMS/CRL, QA, Compose, scan e SBOM sono obbligatori. La build effettiva non è ancora attestata. Il publisher resta bloccato; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` e `fdm91/xtrapec:X.X.X` sono il contratto richiesto per un alias API da qualificare, non immagini monolitiche o tag già pubblicati. Il Compose approvato conserva API/Web/PostgreSQL distinti e digest esatti. Documentazione completa: [docs.xtrapec.it](https://docs.xtrapec.it/).


## Qualificazione privata precedente alla 1.0.0

Qualificazione privata pre-1.0.0: il sorgente di sviluppo conserva la versione interna 0.8.3. La suite corrente richiede 449 test backend superati, esattamente cinque skip riservati a PostgreSQL; il laboratorio nativo deve recuperare tutti e cinque (tre test lock/concorrenza MFA/passkey e due test applicativi), oltre a migrazioni, gateway, verifiche TLS/CMS/CRL, smoke Compose e scansioni/SBOM delle quattro immagini. Nessuna modifica applicativa, delle dipendenze o dello schema. Questo e un collaudo interno, non una release 1.0.0; la candidata versionata e tutti i gate di pubblicazione, backup/restore, performance, browser e provider reali restano obbligatori.


Gli strumenti di build privata supportano un secondo profilo di laboratorio WSL2 esplicitamente autorizzato, mantenendo il profilo Linux dedicato. Entrambi richiedono commit di sviluppo privato esatto e pulito, input originali con hash, Docker rootless privato, lock esclusivo, verifica risorse/spazio, test nativi/runtime, scan raw e SBOM invariati. Nessuna modifica a installazione, API, UI, dati, dipendenze o schema. Accettazione performance e qualifica completa sul nuovo host ancora pendenti; pubblicazione bloccata.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.
