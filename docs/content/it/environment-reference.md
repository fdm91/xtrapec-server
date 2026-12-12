# Riferimento completo ambiente backend

I valori seguenti sono estratti dal modello `Settings` di questa versione. Il default del backend può essere sovrascritto dal Compose; non tutti i campi sono mappati dai template. Una variabile aggiunta in Portainer senza mapping `environment` non cambia il container. Non modificare variabili interne non previste senza valutare mount, rete e riavvio. I segreti devono essere locali e protetti.

## Parametri backend

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `APP_VERSION` | `str` | `'0.8.2'` | — | Versione applicativa incorporata; non cambiare a mano. La versione deve corrispondere alle immagini e allo schema. |
| `DATABASE_MODE` | `Literal['integrated', 'external']` | `'integrated'` | — | Scelta della topologia integrata o esterna fissata dal Compose, non della modalità personale/aziendale. |
| `POSTGRES_PORT` | `int` | `5432` | `ge=1, le=65535` | Porta TCP del server PostgreSQL; esterno: usare EXTERNAL_POSTGRES_PORT. |
| `POSTGRES_PASSWORD_FILE` | `str` | `''` | — | Percorso nel container del file password DB esterno. Non insieme a POSTGRES_PASSWORD o DATABASE_URL. |
| `POSTGRES_SSLROOTCERT` | `str` | `''` | — | CA PEM nel container per DB esterno; TLS verify-full obbligatorio. |
| `UPDATE_IMAGE_NAMESPACE` | `str` | `''` | — | Namespace Docker Hub del distributore verificato; vuoto = non configurato. Non è un token. |
| `UPDATE_AUTO_CHECK` | `bool` | `True` | — | Verifica in background degli aggiornamenti, non esegue installazioni. Nei template nuovi è false. |
| `UPDATE_CHANNEL` | `Literal['latest', 'stable']` | `'latest'` | — | Alias interrogato dal checker: latest o stable. Nessun supporto configurabile alpha/beta/rc in questa versione. |
| `HOST_STORAGE_MONITOR_ENABLED` | `bool` | `False` | — | Abilita lettura snapshot collector storage; richiede collector separato e mount, non Docker socket. |
| `HOST_STORAGE_SNAPSHOT` | `str` | `'/run/xtrapec-monitor/storage.json'` | — | Percorso interno JSON del collector; non un percorso host arbitrario. |
| `BACKUP_ROOT` | `str` | `'/data/backups'` | — | Directory di spool backup; volume persistente, distinta dalla root EML. Dimensionare spazio temporaneo. |
| `BACKUP_MOUNT_ROOT` | `str` | `'/backup/remote'` | — | Radice del mount NAS per backup, con marcatore destinazione e sottocartella dedicata. |
| `BACKUP_KEY_FILE` | `str` | `'/run/secrets/xtrapec_backup_key'` | — | File chiave recupero indipendente, montato read-only in API/worker. Conservare offline; non rigenerare. |
| `BACKUP_RCLONE_CONFIG` | `str` | `'/run/backup-config/rclone.conf'` | — | File configurazione rclone nel mount privato; refresh OAuth richiede scrittura controllata. |
| `BACKUP_MAX_BYTES` | `int` | `107374182400` | `ge=1048576` | Limite di archivio/payload backup in byte. Default 100 GiB; verificare spazio, proxy, tempo di restore. |
| `BACKUP_MIN_FREE_BYTES` | `int` | `2147483648` | `ge=1048576` | Riserva minima disco backup in byte. Default 2 GiB; non riserva fisica contro altri writer. |
| `BACKUP_ENABLED` | `bool` | `False` | — | Attiva servizio solo dopo mount, chiave separata e test destinazione. Non crea automaticamente un piano. |
| `BACKUP_RESTORE_ENABLED` | `bool` | `False` | — | Abilita ripristino su clone verificato, mai sul DB produttivo. |
| `BACKUP_RESTORE_URL_FILE` | `str` | `'/run/secrets/xtrapec_restore_url'` | — | File DSN del clone isolato, mount soltanto sul worker di ripristino. Segreto. |
| `BACKUP_RESTORE_ROOT` | `str` | `'/recovery/mail'` | — | Storage EML clone con marker verificato; non puntare a /data/mail reale. |
| `SYSLOG_CA_FILE` | `str` | `''` | — | CA del collector syslog TLS, file dentro container. Verificare hostname e catena. |
| `PEC_TRUST_BUNDLE` | `str` | `''` | — | Bundle PEM CA/CRL verificato per prove PEC correnti; opzionale, mount read-only. Non garantisce validità legale. |
| `PEC_HISTORICAL_BUNDLE` | `str` | `''` | — | Bundle attendibilità storica per analisi evidenze PEC; non sostituire con bundle corrente senza verifica. |
| `PEC_TSA_BUNDLE` | `str` | `''` | — | Bundle CA TSA per verifiche timestamp, non un servizio che produce marche. |
| `PEC_TIMESTAMP_DIR` | `str` | `''` | — | Directory evidenze timestamp esterne, mount read-only, mantenere integrità e provenienza. |
| `WORKER_MODE` | `Literal['combined', 'coordinator', 'imap']` | `'combined'` | — | combined: un worker completo; coordinator e imap per topologie avanzate da collaudare. Non duplicare il coordinatore. |
| `WORKER_IMAP_CONCURRENCY` | `int` | `1` | `ge=1, le=4` | Numero sincronizzazioni IMAP concorrenti per worker; partire da 1, alzare solo con quote e risorse misurate. |
| `AUDIT_CHECKPOINT_INTERVAL_HOURS` | `int` | `0` | `ge=0, le=168` | Intervallo ore checkpoint; 0 disabilita. Richiede destinazione protetta separata e collaudo. |
| `AUDIT_CHECKPOINT_DIR` | `str` | `''` | — | Directory checkpoint audit; copiarli su storage indipendente, non affidarsi allo stesso DB. |
| `DATABASE_URL` | `str \| None` | `None` | — | Override DSN storico per sviluppo/test; vietato con DATABASE_MODE=external. Non usare per aggirare preflight. |
| `POSTGRES_DB` | `str` | `'megapec'` | — | Nome del DB dedicato. Per upgrade preservare esattamente l'identità; nel template xtrapec, backend default megapec. |
| `POSTGRES_USER` | `str` | `'megapec'` | — | Ruolo proprietario schema non elevato; nel template xtrapec. Non usare un superuser per DB esterno. |
| `POSTGRES_PASSWORD` | `str` | `''` | — | Password casuale DB integrato; file per DB esterno. Non ruotare solo l'env del DB già inizializzato. |
| `POSTGRES_HOST` | `str` | `'db'` | — | db nella topologia integrata; hostname verificato e diverso da db per DB esterno. |
| `APP_ENCRYPTION_KEY` | `str` | `''` | — | Chiave Fernet persistente dell'istanza, indispensabile per segreti e archivio cifrato. Generare una sola volta; perdita = dati non decifrabili. |
| `COOKIE_SECURE` | `bool` | `True` | — | true in HTTPS, necessario in produzione; false soltanto in laboratorio HTTP loopback isolato. |
| `SESSION_HOURS` | `int` | `8` | `ge=1, le=168` | Fallback durata sessione in ore prima della policy GUI; non sostituisce impostazioni salvate. |
| `BOOTSTRAP_ADMIN_EMAIL` | `str` | `''` | — | Email del primo owner; usata se DB non inizializzato. Non resetta account esistenti. |
| `BOOTSTRAP_ADMIN_PASSWORD` | `str` | `''` | — | Password iniziale univoca conforme policy, da rimuovere dall'ambiente dopo bootstrap verificato. |
| `STORAGE_ROOT` | `str` | `'/data/mail'` | — | Radice dei file EML/allegati cifrati. API e worker devono condividere lo stesso volume. |
| `PST_IMPORT_ROOT` | `str` | `''` | — | Directory opzionale PST import, separata e protetta; usare procedura dedicata e file autorizzati. |
| `WORKER_POLL_SECONDS` | `int` | `15` | `ge=5` | Attesa fra cicli worker in secondi, distinta da poll_seconds di ciascuna casella. |
| `MAX_MESSAGE_BYTES` | `int` | `150000000` | `ge=1048576` | Limite applicativo messaggio in byte; distinto da limiti HTTP e provider. Verificare RAM e EML completo. |
| `APP_WEBAUTHN_RP_ID` | `str` | `''` | — | Dominio RP senza schema o porta, coerente con origin e certificato. Cambiarlo può rendere inutilizzabili passkey esistenti. |
| `APP_WEBAUTHN_ORIGIN` | `str` | `''` | — | Origin HTTPS esatta, senza path; includere porta non standard se presente. Vuoto: non abilitare passkey senza configurazione. |
| `APP_ANDROID_PASSKEY_PACKAGE` | `str` | `''` | — | Vuoto disabilita; `it.xtrapec.android` per app ufficiale, `it.xtrapec.android.test` solo laboratorio. Richiede anche fingerprint, HTTPS canonico e cookie Secure. |
| `APP_ANDROID_PASSKEY_CERT_SHA256` | `str` | `''` | — | Impronta pubblica SHA-256 del certificato di firma APK, 64 caratteri hex oppure 32 ottetti separati da `:`. Non usare il certificato TLS o la chiave di upload Play. |

## Variabili di orchestrazione (non sono Settings backend)

| Nome | Impostare quando | Esempio/limite |
|---|---|---|
| XTRAPEC_API_IMAGE | sempre | digest API approvato, condiviso da migrator/API/worker |
| XTRAPEC_WEB_IMAGE | sempre | digest web della stessa release |
| XTRAPEC_POSTGRES_IMAGE | DB integrato | digest PG17 collaudato; non per DB esterno |
| APP_HTTP_PORT | CLI | 8088 default, mapping solo 127.0.0.1, verificare porta libera |
| XTRAPEC_PROXY_NETWORK | Portainer | rete bridge esterna dedicata già esistente |
| XTRAPEC_WEB_ALIAS | Portainer | alias univoco web, upstream NPM:8080 |
| EXTERNAL_POSTGRES_HOST | DB esterno | hostname con SAN TLS verificabile |
| EXTERNAL_POSTGRES_PORT | DB esterno | 5432 default |
| EXTERNAL_POSTGRES_PASSWORD_FILE | DB esterno | percorso assoluto host a file password privato |
| EXTERNAL_POSTGRES_CA_FILE | DB esterno | percorso assoluto host a CA PEM |

## Applicare una modifica

Salvare YAML/env precedenti privatamente, confrontare diff, validare `docker compose config --quiet` (non stampare config risolta), pianificare ricreazione dei soli servizi interessati. La modifica di `.env` o Portainer non si applica a un semplice restart: ricreare i container secondo piano. Mai cambiare chiave, root storage, nome DB o volumi per correggere errore avvio. Dopo modifica verificare health, schema, mount, provider e audit. Per backup, collector o trust bundle aggiungere mount esplicitamente; il valore stringa da solo non crea file.

## Come usare i default del riferimento

Le 45 impostazioni derivano da `Settings` della versione indicata. Non tutte sono incluse nelle variabili minimali dei template. Ad esempio `WORKER_POLL_SECONDS` ha default backend 15 e minimo 5, `WORKER_IMAP_CONCURRENCY` default 1 e massimo 4, mentre `UPDATE_AUTO_CHECK` è true nel modello ma false nel template candidato. `POSTGRES_DB` e `POSTGRES_USER` hanno default storici `megapec` nel backend, ma nei template nuovi sono espliciti `xtrapec`; non rinominare un DB esistente per adeguarlo. I percorsi dei file sono interni ai container: un file esistente sull'host non è leggibile senza mount appropriato. Per `APP_ENCRYPTION_KEY`, password e token non riportare mai il valore reale in un report. Registra soltanto presenza, riferimento a vault e verifica di utilizzo. Dopo modifica di env testare il servizio consumatore e conservare l'insieme precedente, specialmente per DB e chiavi.
