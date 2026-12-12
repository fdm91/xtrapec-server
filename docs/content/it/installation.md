# Installazione Docker Compose

## 1. Scegli il pacchetto

Questi file sono adattati ai Compose del sorgente 0.8.2 per nuove installazioni isolate. Richiedono immagini locali già approvate; non scaricano tag inesistenti e non eseguono build durante il deploy. Il template di riferimento del sorgente è disponibile separatamente. Non usare su installazioni esistenti: seguire [aggiornamento](upgrade.md).

| Topologia | File da scaricare |
|---|---|
| PostgreSQL integrato | [compose.integrated.yaml](../downloads/compose.integrated.yaml) |
| PostgreSQL esterno | [compose.external.yaml](../downloads/compose.external.yaml) |
| Variabili | [env.example.txt](../downloads/env.example.txt) |
| Riferimento originale | [compose.prod.yaml](../downloads/source-compose.prod.yaml) · [esterno](../downloads/source-compose.external.prod.yaml) |

Il Compose integrato avvia `db`, `migrate`, `api`, `worker`, `web`; quello esterno non include `db`. Il servizio migrator deve uscire con codice 0 prima dell'API. Il worker gestisce sincronizzazione, invii e altre code; il web espone solo `127.0.0.1:8088` di default. Non sono pubblicati DB e API. Il proxy deve raggiungere il web sul medesimo host oppure usare il template [Portainer](portainer.md) per un proxy in container.

## 2. Crea la directory e prepara i file

Scegli un nome nuovo per il progetto e una directory dedicata. Scarica il Compose e l'esempio `.env` dalla tabella, verifica che corrispondano alla versione; trasferisci sul server. Esempio integrato:

```bash
mkdir -p /opt/xtrapec-new
cd /opt/xtrapec-new
umask 077
cp env.example.txt .env
chmod 600 .env
```

Modifica `.env` con un editor locale; sostituisci **tutti** i valori `CHANGE_ME` applicabili. Le variabili del DB esterno non servono nella topologia integrata. Genera segreti unici, mai quelli di un'altra installazione. Per la chiave Fernet, usa un ambiente Python con `cryptography` oppure il seguente generatore standard Python:

```bash
python3 -c 'import secrets,base64;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())'
openssl rand -hex 32
```

Il primo comando genera la chiave di cifratura, il secondo una password DB casuale. Conserva chiave e password in un secret manager. Imposta un indirizzo bootstrap realmente controllato e una password univoca; non pubblicare `.env`, non salvare screenshot contenenti segreti. Configura RP ID e origin per HTTPS (esempio `pec.example.invalid` e `https://pec.example.invalid`, da sostituire). Consulta [tutte le variabili](configuration.md).

## 3. Preflight senza avvio

Imposta `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE`, `XTRAPEC_POSTGRES_IMAGE` sui riferimenti esatti delle immagini approvate e già caricate. Verifica con `docker image inspect RIFERIMENTO` per ciascuna. Per le candidate non esiste un tag pubblico garantito: reperisci i pacchetti sorgente e le immagini buildate tramite il processo QA del manutentore, non usare `latest`. Se le immagini mancano, fermati.

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env config --quiet
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env config --images
docker ps --format 'table {{.Names}}	{{.Status}}'
docker volume ls
ss -lnt
```

Controlla che progetto e volumi siano nuovi, che la porta loopback sia libera e che non esistano collisioni con altri stack. Non stampare `docker compose config` completo: contiene segreti. Se usi PostgreSQL esterno, completa prima il capitolo relativo e sostituisci il nome del file nei comandi.

## 4. Avvia senza worker e verifica

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env up -d --pull never db migrate api web
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env ps -a
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env logs --tail 80 migrate api web
curl -fsS http://127.0.0.1:8088/api/health
```

Per DB esterno ometti `db`. `migrate` deve essere `Exited (0)`; API healthy; web raggiungibile. Non aggirare dipendenze o migrazioni fallite. Configura HTTPS prima del login (cookie secure, passkey). Apri l'origin dal browser, completa [primo accesso](first-access.md), prova account e permessi e verifica che la casella di test sia quella desiderata. Non inserire credenziali reali in ambiente dimostrativo.

## 5. Attiva il worker quando autorizzato

Solo dopo i controlli, con nessun altro coordinatore attivo sul DB e dopo aver configurato una casella di prova:

```bash
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env up -d --pull never worker
docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env logs --tail 80 worker
```

Il worker può effettuare azioni esterne reali. Verifica prima sync, download e una PEC di prova con destinatario consenziente. Controlla ricevute, audit e backup. Per fermare l'istanza nuova usa `docker compose -p xtrapec-new -f compose.integrated.yaml stop`; non usare `down -v`, `prune` o cancellazioni. Il [collaudo](acceptance.md) resta obbligatorio.


## Compose integrato completo

Il blocco seguente è identico al file scaricabile di questa versione. Usa il file integrale senza rimuovere dipendenze, reti o volumi. Compila le variabili prima di avviare.

```yaml
# XtraPEC 0.8.2 - NEW ISOLATED INSTALLATION ONLY / NUOVA INSTALLAZIONE ISOLATA
# Local approved images required. No automatic pull or build. Do not overwrite existing stacks.
x-backend-env: &backend-env
  DATABASE_MODE: integrated
  POSTGRES_HOST: db
  UPDATE_IMAGE_NAMESPACE: ${UPDATE_IMAGE_NAMESPACE:-}
  UPDATE_AUTO_CHECK: ${UPDATE_AUTO_CHECK:-false}
  UPDATE_CHANNEL: ${UPDATE_CHANNEL:-latest}
  HOST_STORAGE_MONITOR_ENABLED: ${HOST_STORAGE_MONITOR_ENABLED:-false}
  POSTGRES_DB: ${POSTGRES_DB:?Configure POSTGRES_DB}
  POSTGRES_USER: ${POSTGRES_USER:?Configure POSTGRES_USER}
  POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Configure POSTGRES_PASSWORD}
  APP_ENCRYPTION_KEY: ${APP_ENCRYPTION_KEY:?Configure APP_ENCRYPTION_KEY}
  BOOTSTRAP_ADMIN_EMAIL: ${BOOTSTRAP_ADMIN_EMAIL:-}
  BOOTSTRAP_ADMIN_PASSWORD: ${BOOTSTRAP_ADMIN_PASSWORD:-}
  COOKIE_SECURE: ${COOKIE_SECURE:-true}
  STORAGE_ROOT: /data/mail
  PROVIDER_RETENTION_ENABLED: ${PROVIDER_RETENTION_ENABLED:-false}
  PROVIDER_RECOVERY_ROOT: ${PROVIDER_RECOVERY_ROOT:-}
  BACKUP_ENABLED: ${BACKUP_ENABLED:-false}
  BACKUP_RESTORE_ENABLED: ${BACKUP_RESTORE_ENABLED:-false}
  BACKUP_RESTORE_URL_FILE: /run/secrets/xtrapec_restore_url
  BACKUP_RESTORE_ROOT: /recovery/mail
  BACKUP_MAX_BYTES: ${BACKUP_MAX_BYTES:-107374182400}
  BACKUP_MIN_FREE_BYTES: ${BACKUP_MIN_FREE_BYTES:-2147483648}
  BACKUP_ROOT: /data/backups
  BACKUP_KEY_FILE: /run/secrets/xtrapec_backup_key
  BACKUP_RCLONE_CONFIG: /run/backup-config/rclone.conf
  BACKUP_MOUNT_ROOT: /backup/remote
  MAX_MESSAGE_BYTES: ${MAX_MESSAGE_BYTES:-150000000}
  APP_WEBAUTHN_RP_ID: ${APP_WEBAUTHN_RP_ID:-}
  APP_WEBAUTHN_ORIGIN: ${APP_WEBAUTHN_ORIGIN:-}
  APP_ANDROID_PASSKEY_PACKAGE: ${APP_ANDROID_PASSKEY_PACKAGE:-}
  APP_ANDROID_PASSKEY_CERT_SHA256: ${APP_ANDROID_PASSKEY_CERT_SHA256:-}
  PEC_TRUST_BUNDLE: ${PEC_TRUST_BUNDLE:-}
  PEC_HISTORICAL_BUNDLE: ${PEC_HISTORICAL_BUNDLE:-}
  PEC_TSA_BUNDLE: ${PEC_TSA_BUNDLE:-}
  PEC_TIMESTAMP_DIR: ${PEC_TIMESTAMP_DIR:-}
  WORKER_MODE: ${WORKER_MODE:-combined}
  WORKER_IMAP_CONCURRENCY: ${WORKER_IMAP_CONCURRENCY:-1}
  SYSLOG_CA_FILE: ${SYSLOG_CA_FILE:-}
  AUDIT_CHECKPOINT_DIR: ${AUDIT_CHECKPOINT_DIR:-}
  AUDIT_CHECKPOINT_INTERVAL_HOURS: ${AUDIT_CHECKPOINT_INTERVAL_HOURS:-0}

services:
  db:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_POSTGRES_IMAGE:?Use the exact PostgreSQL digest from the release manifest}
    pull_policy: never
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?}
      POSTGRES_USER: ${POSTGRES_USER:?}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 10s
      timeout: 5s
      retries: 10
    networks: [appnet]

  migrate:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    environment: *backend-env
    command: ["alembic", "upgrade", "head"]
    depends_on:
      db: { condition: service_healthy }
    restart: "no"
    networks: [appnet]

  api:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    environment: *backend-env
    volumes:
      - mail_data:/data/mail
      - backup_data:/data/backups
      # Optional operator-provisioned mounts; enable BACKUP_ENABLED only after setup.
      # - /private/xtrapec-backup-key:/run/secrets/xtrapec_backup_key:ro
      # - /mnt/independent-provider-vault:/recovery/provider-vault
      # - /private/xtrapec-rclone:/run/backup-config
      # - /mnt/backup:/backup/remote
      # Optional recovery clone ONLY on worker; separate DB and volume.
      # - /private/xtrapec-restore-url:/run/secrets/xtrapec_restore_url:ro
      # - /mnt/xtrapec-recovery-mail:/recovery/mail
    depends_on:
      migrate: { condition: service_completed_successfully }
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=5)"]
      interval: 15s
      timeout: 8s
      retries: 6
    networks: [appnet]

  worker:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_API_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    command: ["python", "-m", "app.worker"]
    environment: *backend-env
    volumes:
      - mail_data:/data/mail
      - backup_data:/data/backups
      # Optional operator-provisioned mounts; enable BACKUP_ENABLED only after setup.
      # - /private/xtrapec-backup-key:/run/secrets/xtrapec_backup_key:ro
      # - /mnt/independent-provider-vault:/recovery/provider-vault
      # - /private/xtrapec-rclone:/run/backup-config
      # - /mnt/backup:/backup/remote
      # Optional recovery clone ONLY on worker; separate DB and volume.
      # - /private/xtrapec-restore-url:/run/secrets/xtrapec_restore_url:ro
      # - /mnt/xtrapec-recovery-mail:/recovery/mail
    depends_on:
      migrate: { condition: service_completed_successfully }
    networks: [appnet]

  web:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_WEB_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    ports:
      - "127.0.0.1:${APP_HTTP_PORT:-8088}:8080"
    depends_on:
      api: { condition: service_healthy }
    networks: [appnet]

networks:
  appnet:
volumes:
  backup_data:
  postgres_data:
  mail_data:
```


## Come ottenere le immagini (sorgente verificato)

Prima della pubblicazione delle immagini, un manutentore può compilare la candidata da un archivio sorgente autorizzato. Su un host build separato con spazio e RAM adeguati, verifica SHA256 esterno e manifest interno; entra nella directory estratta della versione 0.8.2. Lo script esatto di QA è:

```bash
sha256sum -c SOURCE_SHA256SUMS.txt
gh workflow run ci.yaml -R fdm91github/xtrapec --ref develop
# Dopo CI verde sul commit esatto:
gh workflow run candidate.yaml -R fdm91github/xtrapec --ref develop
```

Il runner GitHub usa il commit esatto con CI superata, basi pin, target Alpine di test separato dalle immagini runtime, smoke isolato PostgreSQL e HTTP, scansioni Trivy raw e SBOM. Conserva le tre immagini esatte solo a gate automatici superati. Un archivio candidato privato non è una release approvata: revisione, staging, QA completa, DR e documentazione HTTPS approvata rimangono obbligatori. Non compilare sugli host di produzione.

## Riferimenti operativi

[Scelta infrastruttura e prima installazione](deployment-path.md) · [Rete, firewall e pubblicazione HTTPS](network-production.md) · [Messa in produzione e controlli](production-checklist.md) · [Versioni, tag e canali](release-channels.md)

## Leggere il risultato del primo avvio

Con il progetto e file scelti nelle sezioni precedenti, esegui `docker compose -p xtrapec-new -f compose.integrated.yaml --env-file .env ps -a` (usa il nome reale del file per DB esterno). Il DB integrato deve essere healthy; migrate deve terminare con codice 0; API e web devono risultare avviati e sani. Il migrator è un processo one-shot: `Exited (0)` è atteso, non va impostato un restart continuo. Un errore di migrazione blocca l'avvio dei writer; non eseguire `alembic stamp` per saltarlo. Leggi soltanto i log pertinenti e non condividere il dump di configurazione interpolata.

Verifica dalla macchina host il web locale, ad esempio `curl -fsS http://127.0.0.1:8088/api/health` se il mapping e la route del template sono quelli scelti. Esegui poi la verifica HTTPS del proxy, il login owner, la modalità e lo schema; controlla che non ci sia ancora un worker in esecuzione. Prima di abilitare sync prepara i diritti, un target di prova, backup e i test provider. Se l'installazione fallisce, non cancellare volumi alla cieca: identifica quelli creati dal nuovo progetto, arresta solo quel progetto e conserva log/volumi per diagnosi. Correggi la singola causa e ripeti i controlli dal punto coerente. Per i dati già migrati usa un piano di recupero, non il rollback dei soli tag.

## Identificazione dell’artefatto 0.8.2 REV2

Verificare l’archivio sorgente REV2 esatto e il relativo manifest prima di preparare le immagini. Il valore APP_VERSION incorporato è 0.8.2: non sostituirlo con 0.8.2-rev2. Il suffisso identifica la revisione del pacchetto candidato, non un tag stable pubblicato. I file `source-compose*.yaml` sono riferimenti originali invariati dal sorgente; usare i template di installazione isolata soltanto dopo collaudo della topologia. Non importare i vecchi template privati Portainer su un archivio cifrato esistente. Per un’istanza già attiva seguire [upgrade](upgrade.md).

## Packaging della candidata 0.8.2

La nuova immagine API usa Python 3.13 su Alpine e mantiene UID/GID `10001:10001`; le dipendenze runtime sono vincolate alle versioni osservate nel laboratorio AMD64. `pip` ed `ensurepip` non sono disponibili nel runtime; il target `qa` è esclusivamente per test, non per installazione. Web usa Nginx non-root sulla porta interna `8080`; la porta host resta `127.0.0.1:${APP_HTTP_PORT:-8088}`. Il proxy Docker/NPM deve raggiungere l'alias Web su `8080`, non `80`. PostgreSQL 17 integrato parte direttamente come utente `postgres` senza `gosu` e senza correzione automatica dei proprietari dei volumi da root. Non sostituire immagini o porta interna separatamente.

Per upgrade, prima verificare UID/GID effettivi della nuova immagine in laboratorio e proprietari/permessi di PGDATA e mount esistenti; i volumi nominati fresh sono gestiti da Docker, i bind mount devono essere predisposti dal gestore. Non eseguire `chmod -R 777` o chown indiscriminati: in caso di differenza arrestare il piano, verificare un clone con backup coerente DB/EML/chiavi e concordare la correzione mirata. Mantenere nome progetto, volumi e chiave. La nuova candidata non è ancora approvata per deploy; verificare CI, immagini/digest, QA, restore e documentazione HTTPS prima del rilascio.


## Android 0.8.3

Per 0.8.3 non inserire credenziali Firebase nei Compose, .env, immagini o repository. La feature nativa è inclusa ma non operativa prima di gateway ufficiale e nuovo APK. Migrazione 037 additiva: backup coerente e prova di restore prima di ogni aggiornamento, schema 036 leggibile dal decoder; nessun downgrade automatico. I manifest/digest 0.8.2 sono storici e non validi per 0.8.3. Solo laboratorio, vedere [note](release-notes.md).

### Candidata privata 0.8.3 — integrazione nativa

Il percorso privato rootless integra gli input firmati OpenSSL 3.5.9-r9000, Cryptography 50.0.2 con OpenSSL 4.0.3 e gRPC 1.85.4 con backport BoringSSL, preservando il lock libpq 18.7-r0 e il binario rclone qualificato. Le ricette effettive sono generate dal sorgente esatto, non dalle immagini sperimentali; tutti gli hash, le prove native, TLS/CMS/CRL, QA, Compose, scan e SBOM sono obbligatori. La build effettiva non è ancora attestata. Il publisher resta bloccato; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` e `fdm91/xtrapec:X.X.X` sono il contratto richiesto per un alias API da qualificare, non immagini monolitiche o tag già pubblicati. Il Compose approvato conserva API/Web/PostgreSQL distinti e digest esatti. Documentazione completa: [docs.xtrapec.it](https://docs.xtrapec.it/).
