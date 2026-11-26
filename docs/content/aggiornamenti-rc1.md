> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

# Aggiornamenti e compatibilità — 0.3.0-rc.2

**Stato: release candidate, non stable.** La beta.30 ha superato la checklist concordata (11/11) e 267 test backend; la RC2 richiede nuove evidenze e approvazione. Non usare tag pubblici finché non esistono.

## Verifica automatica

Dopo l'avvio dell'API, se `UPDATE_IMAGE_NAMESPACE` è configurato, `UPDATE_AUTO_CHECK=true` avvia una verifica in background senza richiedere un login. In condizioni normali il controllo avviene ogni sei ore; in caso di errore viene riprovato dopo circa 15 minuti. Il controllo manuale con cache di 15 minuti (due minuti per errori) rimane disponibile. Il risultato è in memoria nel processo API, non in un archivio persistente; al riavvio viene aggiornato. In caso di dati scaduti o servizio remoto non raggiungibile non si dichiara il software aggiornato.

`UPDATE_CHANNEL=latest` include le RC pubblicate e approvate; `stable` considera soltanto release finali. In Compose pubblico il namespace segue `XTRAPEC_IMAGE_NAMESPACE`; nelle build locali può rimanere vuoto. La modale, disponibile soltanto dopo autenticazione completa, mostra esito, versione, architettura, data, note locali IT/EN, link GitHub/Docker Hub e percorso di aggiornamento. Nel footer degli amministratori appare un avviso quando è rilevata una nuova versione; non è una notifica persistente in-app/email. Nessun download, socket Docker, accesso ai dati PEC o aggiornamento automatico. GET `/api/v1/release` legge la cache; POST `/api/v1/release/check` richiede una sessione e CSRF. Il controllo è effettuato da HTTPS verso Docker Hub e l'asset ufficiale `upgrade-manifest.json` su GitHub; i link sono derivati da versioni validate.

## Manifest delle release

Il manifest pubblicato è l'asset della release GitHub corrispondente: formato 1, namespace, target, release con schema Alembic, major PostgreSQL e digest per piattaforma (API, Web e PostgreSQL), archi espliciti `tested_edges` con versione sorgente, destinazione, schema e major PostgreSQL sorgenti e architetture testate. Solo le immagini corrispondenti alla piattaforma corrente possono essere suggerite. La coppia API/Web del canale deve coincidere con i digest del target. Il planner cerca un percorso fra archi espliciti e monotoni, non presume compatibilità per intervalli. In caso di manifest mancante, incoerente, versione non supportata o checkpoint non dichiarato, non propone un upgrade eseguibile. Il manifest proviene dal repository ufficiale tramite TLS; non è ancora firmato autonomamente. Controllare i digest e la disponibilità di ogni tappa prima della manutenzione.

Esempi di versioni future, esclusivamente illustrativi: 0.3.0-rc.2 → 0.4.7 o 0.4.4 → 0.4.7 se esiste un arco testato; 0.3.0-rc.2 → 0.8.3 → 1.0.0 se soltanto questo percorso è dichiarato. Nessuna di queste release future è stata collaudata. La prima RC prevede solo l'architettura Linux amd64 e il passaggio locale beta.30 → RC2; la prova reale deve ancora essere completata.

## Nuova installazione (solo dopo la release ufficiale)

Su un host/progetto nuovo e dedicato, acquisire il Compose della release esatta e verificarne i checksum. Creare `.env` privato da `.env.example` solo se non esiste, permessi 0600, password DB/admin forti e distinte, nuova chiave Fernet. Impostare i tre riferimenti immutabili e il namespace dal manifest ufficiale; HTTPS tramite proxy attendibile e porta web loopback. Lasciare backup/restore e mount opzionali disabilitati fino alla configurazione. Validare `docker compose --env-file .env -f compose.prod.yaml config --quiet`, quindi `docker compose --env-file .env -f compose.prod.yaml pull` e `docker compose --env-file .env -f compose.prod.yaml up -d` solo per quella nuova installazione. Verificare exit 0 del migrator, health API, primo login e fattore forte obbligatorio. In Portainer creare un nuovo stack solo per una nuova installazione, usare il Compose di produzione ufficiale e le stesse variabili private; non esporre porte PostgreSQL/API. Usare `compose.external.prod.yaml` solo con PostgreSQL 17 dedicato, ruolo limitato e mount CA/secret TLS verificati. Non usare questa sequenza su uno stack esistente senza il preflight di aggiornamento.

## Aggiornamento sicuro

1. Scaricare la release GitHub ufficiale e il relativo manifest. Individuare versione installata, `SELECT version_num FROM alembic_version`, architettura e major PostgreSQL. Non sostituire database, volumi o chiavi durante un aggiornamento di applicazione.
2. Leggere le note e la guida per **ogni** tappa. Verificare gli ID/digest, lo spazio, la compatibilità dei mount, la configurazione TLS e le nuove variabili. In Compose pubblico impostare `XTRAPEC_API_IMAGE=<namespace>/xtrapec-api@sha256:...`, `XTRAPEC_WEB_IMAGE=<namespace>/xtrapec-web@sha256:...`, `XTRAPEC_POSTGRES_IMAGE=<namespace>/xtrapec-postgres@sha256:...` (solo modalità integrata), `XTRAPEC_IMAGE_NAMESPACE` con il namespace ufficiale. Le variabili `XTRAPEC_TAG` degli esempi storici non bastano. In modalità esterna mantenere il DB esistente; questa procedura non migra il server DB.
3. Congelare scritture, invii, sync e backup in corso in finestra concordata, fermare il worker e impedire mutazioni API. Conservare YAML/env protetto, chiave `APP_ENCRYPTION_KEY`, chiave backup, mount esterni, dump PostgreSQL e archivio EML coerenti. Provare il ripristino su clone separato, senza egress e senza reinviare PEC. Non proseguire se il clone non è verificato.
4. Sul clone, usare il Compose della versione esatta con i propri volumi isolati. Controllare `docker compose ... config --quiet`; scaricare i digest dichiarati e verificare che corrispondano; eseguire migrate e controllare exit code, Alembic head, salute API e Web. Verificare ACL, credenziali, EML, cursori, MFA, code e invii incerti. Ripetere per ogni checkpoint prima dell'upgrade reale.
5. Soltanto dopo approvazione, applicare il medesimo percorso allo stack esistente, usando i medesimi nomi di volumi. Eseguire una tappa alla volta, verificare migrator/health, login, permessi, messaggi e monitoraggio, quindi riattivare un solo worker. Non usare `latest` per installare o aggiornare; `latest` è un indicatore di release, non un riferimento immutabile. Non eseguire `down -v`, prune, downgrade Alembic automatico o reset UID.
6. In caso di errore, mantenere bloccate le scritture, salvare log e verificare stato schema/DB/EML. Non tentare un downgrade automatico. Ripristinare l'intero snapshot coerente e immagini precedenti se richiesto, verificare e riconciliare gli invii dopo lo snapshot prima di riaprire. Il ripristino e i tempi di recupero dipendono dai backup effettivi dell'installazione.

Il comando locale `scripts/plan_upgrade.py --help` espone il planner di sola lettura. Non effettua pull o modifiche. Richiede valori attesi verificati, compresi i digest API/Web. Le procedure storiche delle beta non sono template validi per installazioni pubbliche.

### RC2: immagine database e sicurezza

L’immagine integrata diventa il derivato PostgreSQL 17 XtraPEC, aggiornato da Alpine stable e identificato nel manifest. La candidata non è pubblicata; il percorso beta.30 → RC2 richiede test reale sul clone. Il gate sicurezza conserva scansioni originali e richiede revisione per singolo finding; nessuna deroga automatica.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.
