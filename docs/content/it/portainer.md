# Installazione Portainer

## 1. Prerequisiti e file

Portainer deve gestire Docker Standalone sullo stesso Engine del reverse proxy per usare i template con rete ingress. Non sono stack Swarm. Le immagini devono esistere localmente, la rete bridge dedicata deve già esistere ed essere raggiungibile dal proxy, e nessuna delle risorse deve appartenere a un altro progetto.

| Database | Prima fase senza worker | Seconda fase con worker |
|---|---|---|
| Integrato | [Preflight YAML](../downloads/portainer.integrated.preflight.yaml) | [Sync YAML](../downloads/portainer.integrated.sync.yaml) |
| Esterno | [Preflight YAML](../downloads/portainer.external.preflight.yaml) | [Sync YAML](../downloads/portainer.external.sync.yaml) |

Scarica anche [env.example.txt](../downloads/env.example.txt). Non modificare il Compose NPM esistente né riutilizzare reti PEC di altri stack senza una valutazione della topologia.

## 2. Crea lo stack

1. In Portainer scegli l'ambiente Docker corretto, **Stacks → Add stack**.
2. Inserisci un nome univoco, ad esempio `xtrapec-new`. Il nome definisce i volumi e non va cambiato nelle fasi successive.
3. Seleziona **Web editor** (incolla il file YAML preflight completo) oppure Upload del file YAML. Non usare entrambi.
4. In Environment variables, Advanced mode, incolla l'esempio dopo averlo compilato localmente. Sostituisci tutti i placeholder applicabili. Usa password e chiave generate come nella [guida Compose](installation.md), immagini locali esatte, `COOKIE_SECURE=true`, origin/RP ID effettivi. Imposta `XTRAPEC_PROXY_NETWORK` al nome esatto della rete e `XTRAPEC_WEB_ALIAS` a un alias non già in uso, per esempio `xtrapec-new-web`. I file password/CA esterni sono sul filesystem dell'host Docker, non nel container Portainer.
5. Controlla che non vi siano porte host pubblicate, che solo `web` sia collegato alla rete ingress e che non siano presenti mount o volumi di produzione estranei. Non forzare il pull delle immagini.
6. Deploy the stack. Controlla i container: DB healthy (se integrato), migrator Exited 0, API healthy, web avviato; nessun worker. In caso contrario apri i log dei soli servizi dello stack e fermati.

## 3. Configura NPM

Crea un Proxy Host nuovo con nome DNS dedicato, schema `http`, hostname uguale a `XTRAPEC_WEB_ALIAS`, porta `8080`. NPM e `web` devono condividere la rete indicata. Certificato TLS valido, Force SSL dopo la verifica, accesso privato fino al collaudo. Nessun riavvio del proxy è necessario per creare un vhost. Vedi [reverse proxy](proxy.md). Completa il primo login e il wizard.

## 4. Abilita la sincronizzazione

Riapri **Stacks → xtrapec-new → Editor** e sostituisci il YAML con il file sync della **stessa topologia e versione**. Mantieni nome, tutte le variabili e i volumi. Verifica il diff: deve aggiungere il servizio worker, non cambiare DB, chiave, immagini o mount. Aggiorna lo stack senza pull forzato. Controlla log e health, quindi prova con una casella isolata. Non eseguire due worker coordinatori sullo stesso DB. Se fallisce, ferma solo il worker/stack interessato e ripristina lo YAML preflight, senza eliminare volumi.

## 5. Verifica post-installazione

Da SSH, senza stampare environment:

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new
docker network inspect NOME_RETE --format '{{range .Containers}}{{println .Name}}{{end}}'
```

Sostituisci `NOME_RETE`. Controlla la risposta HTTPS con browser e account autorizzato, la versione e lo schema, l'assenza di esposizione DB/API e la disponibilità dei servizi già esistenti. Salva una copia protetta del Compose e delle variabili, completa il [collaudo](acceptance.md).


## YAML integrato — fase preflight (senza worker)

Copia questo blocco integrale nell'editor di Portainer oppure scarica il file dalla tabella. Per la fase sync usa esclusivamente il file completo corrispondente; non assemblare a mano due Compose.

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

  web:
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    image: ${XTRAPEC_WEB_IMAGE:?Set exact published image reference from upgrade manifest}
    pull_policy: never
    restart: unless-stopped
    depends_on:
      api: { condition: service_healthy }
    networks:
      appnet: {}
      ingress:
        aliases:
          - ${XTRAPEC_WEB_ALIAS:?Set unique web alias}

networks:
  appnet:
  ingress:
    external: true
    name: ${XTRAPEC_PROXY_NETWORK:?Set existing dedicated proxy network}
volumes:
  backup_data:
  postgres_data:
  mail_data:
```

## Riferimenti operativi

[Scelta infrastruttura e prima installazione](deployment-path.md) · [Rete, firewall e pubblicazione HTTPS](network-production.md) · [Messa in produzione e controlli](production-checklist.md)

## Ambiente Portainer: controlli prima di Deploy

Nella lista Stacks verifica che il nome scelto non esista. Se usi una rete esterna, seleziona l'endpoint Docker corretto e controlla da Networks il nome esatto, subnet, membri e assenza di conflitti. Il file YAML deve essere quello della fase preflight. In Environment variables usa la variante corrispondente (integrato/esterno), sostituisci ogni placeholder in locale, senza inviare screenshot dei valori; il segreto di cifratura è unico e va salvato indipendentemente. Per immagini pre-caricate verifica digest/ID sul nodo target e lascia Re-pull disabilitato. Un file presente sul computer che apre Portainer non è automaticamente presente sul Docker host: i bind mount devono esistere sull'host dell'endpoint.

Dopo Deploy apri Containers, filtra per stack, esamina stato/health e il log di migrate; per un container terminato verifica ExitCode. Controlla rete, alias del web e risposta da NPM prima di creare il Proxy Host. Se il web non è raggiungibile, verifica alias/porta interna e membership; non pubblicare porte DB/API per aggirare l'errore. Dopo accesso HTTPS e collaudo iniziale, aggiorna lo stesso stack usando il file fase sync, preservando env, volumi e rete. Controlla il diff YAML: deve aggiungere il worker previsto senza sostituire il database. In caso di STOP conserva il Compose precedente e il nome esatto del progetto; non rimuovere stack e volumi con azioni distruttive.

## Verifica versione e revisione

Controllare in Portainer gli ID delle immagini API e web corrispondenti alla REV2, non solo il tag 0.8.2. Il valore applicativo è 0.8.2 e lo schema 036. Non cambiare nome stack o volumi durante l’upgrade; i template qui riportati sono per nuove installazioni, non sostituiscono il Compose effettivo di un archivio cifrato. Vedere [aggiornamenti](upgrade.md).

Per il nuovo packaging, upstream HTTP `8080` nell'alias Web; non modificare NPM di altre installazioni. I template e le immagini devono appartenere alla stessa candidata.

## Reverse proxy remoto — candidato 1.1.0 (non ancora pubblicato)

Quando il proxy è su un host Docker differente, usa le varianti remote preflight/sync del kit 1.1.0 **qualificato**. Il generatore `release/publisher/remote_portainer.py` riceve la directory del candidato contenente tutti e quattro i template Portainer locali corrispondenti; va eseguito prima di creare ZIP e inventario checksum. Preserva i template locali e crea le alternative remote per database integrato ed esterno. Non pubblica né avvia servizi.

Imposta `APP_HTTP_BIND` a un indirizzo privato esplicito assegnato all'host Docker e `APP_HTTP_PORT` a una porta libera (default 8088). Non usare indirizzi wildcard. Prima del deploy limita il traffico inoltrato da Docker al solo reverse proxy autorizzato mediante firewall host/rete; le regole ordinarie di input dell'host potrebbero non filtrare le porte pubblicate da Docker. Il proxy raggiunge in HTTP l'endpoint privato e termina HTTPS con certificato valido; mantieni cookie sicuri e origin HTTPS pubblico. Solo Web è pubblicato, mai API o PostgreSQL. Verifica percorsi consentiti e negati in QA isolato, quindi passa da preflight a sync sullo stesso stack senza cambi di nome o volumi.

Per un'installazione 1.0.0 esistente, mantieni immagini e volumi originali e salva la configurazione in uso. Una modifica locale Compose revisionata può sostituire l'aggancio alla rete proxy esterna del solo servizio web con un bind esplicito indirizzo/porta privata verso la porta container 8080, mantenendo la rete app. Non modificare il kit storico pubblicato. Il workaround richiede gli stessi controlli firewall/TLS e rollback pianificato alla configurazione originale.
