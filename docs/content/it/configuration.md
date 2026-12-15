# Variabili e configurazione

## Dove impostare i valori

Il file [env.example.txt](../downloads/env.example.txt) è un modello per nuove installazioni, non una configurazione funzionante. Sostituisci i placeholder e usa il Compose della topologia scelta. In Portainer inserisci in Environment variables, modalità Advanced; i mount sono riferiti all'host Docker. Con CLI usa `.env` protetto. Le variabili non passate dal Compose non arrivano al container: non aggiungere impostazioni a caso. Mantieni le chiavi e i riferimenti DB invariati su upgrade. Per DB esterno usa il [capitolo dedicato](external-db.md), per segreti e risorse [sicurezza](security.md).


## Impostazioni iniziali
| Variabile | Funzione |
|---|---|
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database integrato, mantenere i valori esistenti in upgrade |
| `APP_ENCRYPTION_KEY` | Chiave Fernet dell'installazione; non rigenerare mai per un upgrade |
| `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` | Solo creazione primo amministratore |
| `APP_HTTP_PORT` | Porta locale del web (8088 di default) |
| `COOKIE_SECURE` | true con HTTPS; false solo per test HTTP locale |
| `APP_WEBAUTHN_RP_ID`, `APP_WEBAUTHN_ORIGIN` | Dominio e origin HTTPS effettivi per passkey |
| `APP_ANDROID_PASSKEY_PACKAGE`, `APP_ANDROID_PASSKEY_CERT_SHA256` | Associazione Android opzionale, vuota per default; vedere [Mobile](mobile.md) |
| `MAX_MESSAGE_BYTES` | 150.000.000 byte predefiniti; aumentare solo dopo verifica risorse e proxy |
| `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE`, `XTRAPEC_POSTGRES_IMAGE` | Riferimenti esatti dal manifest approvato, non tag d'esempio |
| `EXTERNAL_POSTGRES_HOST`, `EXTERNAL_POSTGRES_PORT`, `EXTERNAL_POSTGRES_PASSWORD_FILE`, `EXTERNAL_POSTGRES_CA_FILE` | Solo Compose esterno, file privati e CA verificata |
| `WORKER_MODE`, `WORKER_IMAP_CONCURRENCY` | Default combined e 1; evitare coordinatori concorrenti |
| `BACKUP_ENABLED`, `BACKUP_RESTORE_ENABLED`, `BACKUP_MAX_BYTES`, `BACKUP_MIN_FREE_BYTES` | Backup opzionale; restore isolato, inizialmente off |
| `PEC_TRUST_BUNDLE`, `PEC_HISTORICAL_BUNDLE`, `PEC_TSA_BUNDLE`, `PEC_TIMESTAMP_DIR` | Trust/evidenze opzionali read-only |
| `SYSLOG_CA_FILE`, `AUDIT_CHECKPOINT_DIR`, `AUDIT_CHECKPOINT_INTERVAL_HOURS` | Log TLS e checkpoint opzionali |
| `HOST_STORAGE_MONITOR_ENABLED`, `PST_IMPORT_ROOT` | Collector storage/archivi PST opzionali, mount dedicati |
| `UPDATE_IMAGE_NAMESPACE`, `UPDATE_AUTO_CHECK`, `UPDATE_CHANNEL` | Verifica aggiornamenti; non autorizza installazione automatica |

Non copiare credenziali reali nelle guide o nei log. Le impostazioni funzionali si gestiscono dalla dashboard Amministrazione; configurazione TLS, mount e segreti host restano infrastrutturali. Conservare DB, EML (`/data/mail`), backup (`/data/backups`) e chiavi con accessi separati. L'API interna usa porta 8000, il web 8080 nel container, PostgreSQL 5432; non esporre le porte interne.

## Reverse proxy e risorse
Il browser deve raggiungere il frontend e le API sullo stesso origin HTTPS. Impostare i timeout e il limite body coerenti con i file PEC/backup, senza buffering eccessivo per download grandi. Proteggere gli endpoint amministrativi con autenticazione, non rendere pubbliche porte DB/API dirette. Verificare gli header IP e la fiducia proxy; non fidarsi ciecamente di X-Forwarded-For.

## Altre impostazioni backend e Compose

Non tutte sono esposte in `.env.example`: modificare solo le variabili effettivamente passate dal proprio Compose. Non sostituire i file segreti con valori in chiaro.

| Variabile | Funzione |
|---|---|
| `DATABASE_MODE` | Modalità integrata/esterna, impostata dal Compose. |
| `POSTGRES_HOST` | Host del database; nel Compose integrato db. |
| `POSTGRES_PORT` | Porta DB; predefinita 5432. |
| `POSTGRES_PASSWORD_FILE` | File password DB nel container, per deployment esterno. |
| `POSTGRES_SSLROOTCERT` | CA PostgreSQL nel container; verificare hostname e CA. |
| `DATABASE_URL` | DSN opzionale; contiene possibili segreti, non pubblicare. Usare solo se previsto dalla configurazione. |
| `SESSION_HOURS` | Durata sessione, default 8 ore, 1–168. |
| `STORAGE_ROOT` | Root archivio EML; mantenere il volume. Default /data/mail. |
| `WORKER_POLL_SECONDS` | Intervallo worker, default 15 secondi, minimo 5. |
| `HOST_STORAGE_SNAPSHOT` | File snapshot del collector, default /run/xtrapec-monitor/storage.json. |
| `BACKUP_ROOT` | Archivio backup, default /data/backups. |
| `BACKUP_MOUNT_ROOT` | Mount remoto, default /backup/remote. |
| `BACKUP_KEY_FILE` | Percorso file chiave di ripristino, default /run/secrets/xtrapec_backup_key. |
| `BACKUP_RCLONE_CONFIG` | Percorso configurazione rclone, default /run/backup-config/rclone.conf. |
| `BACKUP_RESTORE_URL_FILE` | File URL restore, default /run/secrets/xtrapec_restore_url. |
| `BACKUP_RESTORE_ROOT` | Root di restore isolato, default /recovery/mail. |
| `XTRAPEC_IMAGE_NAMESPACE` | Namespace d’esempio storico; usare riferimenti immagine approvati. |
| `XTRAPEC_TAG` | Tag d’esempio storico; non usare in produzione senza manifest. |
| `APP_VERSION` | Valore versione interno, non alterare per simulare una release. |


## Esempio `.env` completo (nuova installazione)

Non usare questi placeholder in produzione. Il file scaricabile è lo stesso riportato qui. Variabili esterne commentate; nella topologia esterna la password è letta dal file montato.

```dotenv
# XtraPEC 0.8.2 - new isolated installation / nuova installazione isolata
# Replace every CHANGE_ME. Keep existing DB identity and encryption key on upgrades.
XTRAPEC_API_IMAGE=CHANGE_ME_VERIFIED_LOCAL_API_IMAGE
XTRAPEC_WEB_IMAGE=CHANGE_ME_VERIFIED_LOCAL_WEB_IMAGE
XTRAPEC_POSTGRES_IMAGE=CHANGE_ME_VERIFIED_LOCAL_PG17_IMAGE
POSTGRES_DB=xtrapec
POSTGRES_USER=xtrapec
POSTGRES_PASSWORD=CHANGE_ME_RANDOM_PASSWORD
APP_ENCRYPTION_KEY=CHANGE_ME_FERNET_KEY
BOOTSTRAP_ADMIN_EMAIL=admin@example.invalid
BOOTSTRAP_ADMIN_PASSWORD=CHANGE_ME_UNIQUE_OWNER_PASSWORD
COOKIE_SECURE=true
APP_HTTP_PORT=8088
APP_WEBAUTHN_RP_ID=
APP_WEBAUTHN_ORIGIN=
APP_ANDROID_PASSKEY_PACKAGE=
APP_ANDROID_PASSKEY_CERT_SHA256=
MAX_MESSAGE_BYTES=150000000
WORKER_MODE=combined
WORKER_IMAP_CONCURRENCY=1
UPDATE_IMAGE_NAMESPACE=
UPDATE_AUTO_CHECK=false
UPDATE_CHANNEL=latest
BACKUP_ENABLED=false
BACKUP_RESTORE_ENABLED=false
HOST_STORAGE_MONITOR_ENABLED=false
# Only Portainer with a dedicated proxy network / solo Portainer con rete proxy dedicata
XTRAPEC_PROXY_NETWORK=CHANGE_ME_EXISTING_INGRESS_NETWORK
XTRAPEC_WEB_ALIAS=CHANGE_ME_UNIQUE_WEB_ALIAS
# External database ONLY / solo DB esterno: uncomment and fill these, remove POSTGRES_PASSWORD.
# EXTERNAL_POSTGRES_HOST=postgres.example.invalid
# EXTERNAL_POSTGRES_PORT=5432
# EXTERNAL_POSTGRES_PASSWORD_FILE=/secure/xtrapec/postgres.password
# EXTERNAL_POSTGRES_CA_FILE=/secure/xtrapec/postgres-ca.pem
```

## Riferimenti operativi

[Riferimento completo ambiente backend](environment-reference.md)

## Inventario della configurazione effettiva

Mantieni un inventario privato con tre livelli: variabili Compose per infrastruttura (immagini, database, porte, mount), Settings backend (ad esempio limiti e percorsi), impostazioni persistenti modificate dalla GUI (caselle, ruoli, provider e policy). Alcuni valori hanno un default nel modello API o in Settings e un valore diverso imposto nel Compose; il riferimento deve indicare quale è effettivo. Non modificare `APP_VERSION` per simulare aggiornamenti, né `APP_ENCRYPTION_KEY` per risolvere errori di decrittazione. Conserva chiave originale e copie protette indipendenti dal server.

Per cambiare un valore infrastrutturale, registra baseline, individua quali servizi lo consumano (migrate/API/worker), valuta effetto e downtime, controlla YAML con `config --quiet` senza stampare segreti, applica solo ai servizi previsti e rileggi health/schema. Riavvio di un container non acquisisce automaticamente un env cambiato: occorre ricreazione controllata se cambia la definizione. Un'impostazione GUI invece va salvata e riletta; può essere applicata al prossimo ciclo worker, non necessariamente subito. Verifica una funzionalità con dati sintetici e registra il risultato. Vedi [riferimento ambiente](environment-reference.md).

## Interruttore operatore retention provider (candidata privata)

`PROVIDER_RETENTION_ENABLED=false` (default sicuro); `PROVIDER_RECOVERY_ROOT=` (vuoto per default). Configurare lo stesso mount indipendente e la stessa chiave di recupero su API e worker. Il mount non deve coincidere con il filesystem EML. Questi parametri non sostituiscono le policy per casella gestite dalla GUI. Requisiti di backup, restore recente, permessi e marker: [IMAP](imap.md).
