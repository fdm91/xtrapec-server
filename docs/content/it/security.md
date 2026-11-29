# Sicurezza e cifratura

## Difesa a strati

Mantieni immagini approvate e pin esatti, HTTPS, DB/API privati, credenziali individuali, privilegi minimi, backup indipendenti e scansione delle immagini effettivamente installate. Limita porte in ingresso e destinazioni in uscita secondo provider. Non usare privilegi host, Docker socket, segreti in repository, `COOKIE_SECURE=false` su Internet o CA non verificate. Mantieni tempo sincronizzato e configura proxy attendibili esatti. Proteggi amministratori con fattori forti e prova la revoca di account/sessioni.

La chiave applicativa consente decifratura di contenuti e segreti protetti: conserva una copia separata protetta e non rigenerarla durante upgrade. I meccanismi di cifratura a riposo e indici di ricerca non equivalgono a cifratura end-to-end. Host, processo e account con autorizzazioni possono accedere ai contenuti. Verifica policy di download, audit e accesso controllato anche tramite API. Per un sospetto incidente, limita accesso interessato, conserva evidenze senza password/OTP/token, valuta revoche e ripristino; non cancellare log o dati per nascondere l'errore. Nessuna attestazione di conformità normativa o assenza vulnerabilità è implicita.

Vedi [autenticazione](auth.md), [backup](backup.md), [audit](audit.md) e [collaudo](acceptance.md).


## Modello di sicurezza
Usare HTTPS, cookie Secure, MFA/passkey, privilegi minimi per utenti/gruppi/token, password forti, patch e segmentazione. Non esporre DB o API interni. Configurare policy sessioni, revoca, IP e log secondo il proprio ambiente. MFA admin sempre forte, operazioni sensibili con prova fresca. L'impersonificazione è di consultazione e tracciata; non usarla per inviare PEC per conto di altri. Proteggere host/root e backup; il software non può isolare i dati da chi controlla chiavi e server.

## Cifratura a riposo
Dalla 0.6.0 AES-256-GCM applicativo, HKDF dalla chiave esistente e indici ciechi HMAC separati. Cifrati campi sensibili PEC, originali EML, allegati, bozze, firme, campagne, dettagli audit e code email; credenziali già cifrate conservano il formato precedente. Metadati tecnici (ID, date, casella, dimensione, stato, ACL, hash) rimangono visibili; gli indici rivelano uguaglianza/frequenza. Non E2EE, nessuna protezione da host/root, chiave compromessa o DBA capace di alterare ACL. Rotazione chiave PEC non implementata. Non rigenerare chiave durante aggiornamento. Vecchi WAL, volumi, snapshot e backup in chiaro non vengono bonificati automaticamente: migrare su clone e volumi puliti secondo guida specifica, conservare backup protetti. File grandi possono richiedere molta RAM; temporanei di verifica/export/restore possono contenere plaintext. Nessuna promessa di cancellazione fisica.

## Audit e prova PEC
Registro consultabile secondo ACL e ruolo: letture, assegnazioni, modifiche, download, invii, sicurezza e azioni significative; filtri e export amministrativi secondo permessi. HMAC/checkpoint e verifiche rilevano alterazioni previste dal modello, non sono prova assoluta né conservazione qualificata. Controllare eventi legacy non sigillati separatamente; non presentare payload alterati come fatti. Conservare originali EML, ricevute e trust provider/CRL/TSA verificati. Firma valida oggi non prova automaticamente validità storica; interpretare esiti e incertezze con cautela. Per segnalazioni di sicurezza utilizzare il canale ufficiale di contatto del progetto, evitando informazioni sensibili nei canali pubblici.


## Cifratura e ricerca: dettagli

I dati PEC sensibili sono cifrati con AES-256-GCM applicativo, nonce casuale e contesto autenticato tabella/colonna (anche percorso per file). HKDF deriva dalla chiave installazione esistente, con derivazione separata per indici HMAC. Oggetti, mittenti, destinatari, contenuti, anteprime, ID RFC, riferimenti ricevute, bozze, allegati/EML, dettagli audit, code email, firme e dati campagne sono protetti. Segreti già cifrati mantengono il formato precedente. Metadati tecnici (ID, date, caselle, dimensioni, stato, associazioni ACL e hash) restano visibili. Indici a parole HMAC esatte non sono FTS con stemming/ranking e rivelano pattern di uguaglianza/frequenza. Ricerca sottostringa su righe autorizzate limitata a 25.000 candidate; restringi periodo/casella. Non è E2EE. Rotazione chiave PEC non implementata; perdita chiave rende dati illeggibili. La migrazione di cifratura non bonifica automaticamente vecchi dischi, WAL, snapshot, repliche o backup. I file sono gestiti in memoria durante alcune operazioni e temporanei possono contenere plaintext: proteggi filesystem, dimensiona RAM e verifica retention. Non dichiarare bonifica fisica, prova legale o conformità automatica.

## Confini della protezione e responsabilità operative

La cifratura dell'archivio protegge dati persistenti secondo il modello applicativo; non è E2EE contro un host amministrato da terzi. Processo applicativo e chiave consentono lettura autorizzata; amministratori host, runtime e DB con capacità di modifica rientrano nel perimetro fidato. Metadati e indici ciechi possono rivelare informazioni limitate; backup, WAL e volumi storici possono contenere dati precedenti alla migrazione. Proteggi accesso Docker/Portainer, DB, filesystem, backup e chiavi; non archiviare chiavi insieme a copie non protette. Non ruotare APP_ENCRYPTION_KEY senza procedura esplicita di migrazione e restore: sostituirla può rendere illeggibili dati esistenti. Per incidenti conserva originali e log, revoca sessioni/token, limita accessi e verifica impatto; non cancellare dati o rigenerare sigilli. La verifica di firma ricevute ha limiti temporali e trust; non attestare conservazione legale o conformità automatica. Usa [backup](backup.md) e [recovery](recovery.md) come procedure distinte dalla sicurezza dell'accesso.

## Riservatezza dei motivi di rifiuto e report

Il backend restituisce il motivo corrente solo ai curatori autorizzati delle PEC già visibili. Il badge non modifica ACL e non espone il motivo agli operatori ordinari tramite API. Il report XLSX non contiene corpo, allegati, oggetto o indirizzi PEC; include identificativi e nome regola, quindi rimane riservato. Celle testuali non sono formule. Non pubblicare link o copie dei report.

## Packaging della candidata 0.8.2

La nuova immagine API usa Python 3.13 su Alpine e mantiene UID/GID `10001:10001`; le dipendenze runtime sono vincolate alle versioni osservate nel laboratorio AMD64. `pip` ed `ensurepip` non sono disponibili nel runtime; il target `qa` è esclusivamente per test, non per installazione. Web usa Nginx non-root sulla porta interna `8080`; la porta host resta `127.0.0.1:${APP_HTTP_PORT:-8088}`. Il proxy Docker/NPM deve raggiungere l'alias Web su `8080`, non `80`. PostgreSQL 17 integrato parte direttamente come utente `postgres` senza `gosu` e senza correzione automatica dei proprietari dei volumi da root. Non sostituire immagini o porta interna separatamente.

Per upgrade, prima verificare UID/GID effettivi della nuova immagine in laboratorio e proprietari/permessi di PGDATA e mount esistenti; i volumi nominati fresh sono gestiti da Docker, i bind mount devono essere predisposti dal gestore. Non eseguire `chmod -R 777` o chown indiscriminati: in caso di differenza arrestare il piano, verificare un clone con backup coerente DB/EML/chiavi e concordare la correzione mirata. Mantenere nome progetto, volumi e chiave. La nuova candidata non è ancora approvata per deploy; verificare CI, immagini/digest, QA, restore e documentazione HTTPS prima del rilascio.


## Android 0.8.3

Il grant nativo è cifrato e limitato al device/binding e sessione, escluso dai backup. ACL/MFA e preferenze ricontrollate prima della consegna. Nessun service account nel container ufficiale; gateway fisso e protocollo senza dati PEC. Gate pubblicazione bloccato finché App Check/prova di possesso, revoca, quote, migrazione e verifica reale FCM non risultano positivi. Vedi [contratto 0.8.3](release-notes.md).


## Gateway push 0.1.0

Servizio centrale candidato implementato nel repository server, separato dalle istanze. Contratto 2 con App Check monouso, challenge FCM, grant vincolato, rate limit e segreto solo al manutentore. Non ancora operativo; vedere [Gateway push](push-gateway.md) per configurazione, sicurezza e test.

## Integrazione dipendenze 0.8.3 — candidata privata

Ripristinata la recipe completa rclone verificata sulla 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, lock del sorgente e controllo govulncheck) e Pydantic Settings 2.14.2 con hash della wheel. La compatibilità deve essere verificata sul commit esatto 0.8.3. Non cambia la migrazione 037 né il contratto push 2. Il laboratorio OpenSSL non equivale a pacchetti runtime approvati: rimangono il blocco esplicito della build candidata, la qualificazione delle librerie e la review del gateway. Nessun digest GHCR, release o deploy attestato. Usare esclusivamente un manifest verificato e le procedure di backup/restore prima di aggiornare.

## Remediation rclone 0.8.3 — candidata privata

Il binario di backup conserva rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 e tutti i provider. La patch e i lock verificati nel laboratorio privato aggiornano x/crypto a 0.59.0, x/sys a 0.50.0, x/term a 0.48.0, x/text a 0.44.0 e x/sync a 0.25.0; il modulo OpenPGP legacy non è ammesso. La build integrata verifica hash, grafo, binario e govulncheck senza risolvere nuove versioni; la CI confronta il binario dell'immagine API e ripete smoke, Trivy raw e SBOM. Nessun campo GUI, API, schema, permesso, configurazione o formato backup cambia; le traduzioni IT/EN restano invariate. Prima di un upgrade usare esclusivamente immagini approvate e manifest digest, verificare backup coerente e restore isolato e collaudare i provider effettivi. In caso di errore non promuovere la candidata; mantenere immagine e configurazione precedenti. Il laboratorio è passato, la nuova CI integrata è ancora da verificare. Le librerie OpenSSL incorporate, QA/DR, documentazione HTTPS e approvazioni rimangono gate obbligatori; nessun rilascio o deploy autorizzato.

## Dipendenze native 0.8.3 — candidata privata

L'API Linux AMD64 passa a psycopg C 3.3.2, compilato esclusivamente dal sdist ufficiale con SHA256 verificato, setuptools 80.3.1 e wheel 0.46.3 in stage separato. libpq/libpq-dev Alpine 18.7-r0 sono fissati; runtime e QA condividono le dipendenze, PSYCOPG_IMPL=c e controllo versione build/runtime, nessuna wheel psycopg-binary o toolchain nel runtime. Il client libpq 18.7 non modifica il server PostgreSQL 17 o lo schema 037. Il laboratorio ha superato TLS verify-full, rifiuto CA/hostname errati, migrazione e regressioni; la CI integrata ripete questi controlli sulle immagini effettive e registra hash, linkage e scansioni raw. Per sviluppo locale servono compilatore e header libpq; gli utenti delle immagini approvate non devono installarli. Il gateway fissa la wheel musllinux gRPC 1.85.4 e l'hash del modulo cygrpc già verificati; i marker BoringSSL e TLS del laboratorio non attestano il commit sorgente della wheel. Nessuna modifica GUI, stringhe IT/EN, API, permessi, dati, configurazione o formato backup. Non modificare stack live; mantenere backup coerente e restore verificato, usare soltanto digest approvati. In caso di failure non promuovere la candidata. Remediation OpenSSL di sistema/cryptography, review advisories, QA/DR, test provider/FCM, documentazione HTTPS e approvazioni restano bloccanti. Nessuna nuova immagine qualificata o release attestata prima della CI esatta.
