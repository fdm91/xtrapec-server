> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

# Novità beta.30 — configurazione e monitoraggio

Candidata di sviluppo, non autorizzata alla distribuzione. Il gate HIGH/CRITICAL resta bloccato fino a nuove evidenze e revisione.

## Database esterno (PostgreSQL 17)

Il database integrato rimane la configurazione predefinita. Per una nuova installazione con PostgreSQL esterno scegliere **solo** `compose.external.yaml` (build locale) oppure `compose.external.prod.yaml` (immagini pubblicate quando disponibili), non sovrapporli al Compose integrato. Il servizio `db` e la dipendenza da esso non sono presenti. Il DBA deve creare un database dedicato vuoto e un utente proprietario non superuser, senza CREATEROLE, CREATEDB, REPLICATION o BYPASSRLS; consentire USAGE/CREATE nello schema public. PostgreSQL 17 scrivibile, autenticazione e TLS con CA fidata e verifica hostname obbligatori. Configurare firewall e `pg_hba.conf` limitati al client, senza esporre il DB su Internet.

| Impostazione `.env` / Portainer | Valore |
|---|---|
| `EXTERNAL_POSTGRES_HOST` | FQDN corrispondente al certificato |
| `EXTERNAL_POSTGRES_PORT` | 5432 o porta dedicata |
| `POSTGRES_DB`, `POSTGRES_USER` | Database e ruolo dedicati |
| `EXTERNAL_POSTGRES_PASSWORD_FILE` | Percorso assoluto host del file password |
| `EXTERNAL_POSTGRES_CA_FILE` | Percorso assoluto host della CA PEM |

File password leggibile solo dall'UID/GID applicativo 10001 (0400), CA leggibile dall'app, mount read-only su migrate/API/worker; non inserire la password nell'URL, nei log o nei sorgenti. Conservare `APP_ENCRYPTION_KEY`. La modalità external rifiuta `DATABASE_URL`, password inline, host `db` e configurazioni incomplete. Verifiche di ruolo, DB, versione, TLS, permessi e primaria scrivibile prima delle migrazioni e all'avvio. Nessun fallback. `docker compose -f compose.external.yaml config --quiet` verifica la configurazione, non la connessione. Il servizio migrate esegue Alembic; l'API e il worker attendono esito positivo. Un DB già popolato richiede una migrazione assistita separata: non cambiare database per semplice modifica delle variabili. Prima del passaggio congelare invii e sync, backup DB+EML coerente, verificare restore su clone, preservare proprietari, chiave, UID/cursori e ACL; validare il DB destinazione e cutover/rollback. Non riprendere il vecchio worker contemporaneamente al nuovo. In caso di errore non inizializzare un database alternativo. PostgreSQL 16/18 e motori non PostgreSQL non sono supportati da questo nuovo profilo.

## Informazioni versione

Dopo l'autenticazione completa, clic sulla versione del footer: dialog condiviso, versione applicativa, note locali IT/EN, canale `latest`, architettura e ultima verifica. La verifica è esplicita tramite il pulsante; non effettua pull, aggiornamenti o installazioni. `UPDATE_IMAGE_NAMESPACE` è il namespace pubblico ufficiale Docker Hub; lasciarlo vuoto finché i repository `xtrapec-api` e `xtrapec-web` non sono pubblicati. Il backend interroga soltanto Docker Hub via HTTPS, associa per architettura i digest di `latest` di entrambe le immagini a un tag versione comune; non seleziona versioni più alte non promosse. Cache per processo 15 min per risposta valida e 2 min per errore; limita il numero di richieste e distingue indisponibilità, pubblicazione mancante, risposta incoerente e dati scaduti. La corrispondenza della versione non attesta il digest installato. Le pagine dei tag sono limitate alle prime due (200 per repository); nessun falso "aggiornato" se non si identifica un tag comune. `latest` comprende la RC pubblica approvata; `stable` separato. Il footer login/MFA rimane testo.

## Monitoraggio dello spazio host

Collector Python opzionale e timer systemd Linux: rileva con statvfs la root reale, e facoltativamente le directory **locali** di Docker, EML, backup e PostgreSQL integrato. Raggruppa per device; non legge contenuti, non usa Docker socket o mount della root nel container. Non inserire mount di rete che potrebbero bloccare la raccolta, né misurare il PostgreSQL remoto come locale. Prima di installarlo individuare i percorsi reali dal proprio host; la root è sempre rilevata, gli altri percorsi sono opzionali.

```bash
# Solo dopo approvazione dell'operatore, non durante il runner QA.
install -d -m 0755 /opt/xtrapec-monitor /var/lib/xtrapec-monitor
install -m 0755 scripts/collect_host_storage.py /opt/xtrapec-monitor/collect_host_storage.py
install -m 0644 config/xtrapec-host-storage.service config/xtrapec-host-storage.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now xtrapec-host-storage.timer
systemctl start xtrapec-host-storage.service
systemctl status xtrapec-host-storage.service --no-pager
```

Per aggiungere percorsi usare `systemctl edit xtrapec-host-storage.service`, azzerare `ExecStart=` e sostituirlo con `/usr/bin/python3 /opt/xtrapec-monitor/collect_host_storage.py --docker /percorso/reale/docker --mail /percorso/reale/eml` (aggiungere `--backup`, `--postgres` solo se locali e pertinenti). L'esempio non contiene percorsi reali; adattarli. Conservare directory snapshot root-owned non scrivibile da altri, il file JSON contiene solo statistiche. Il servizio gira root per attraversare directory protette, con protezioni systemd e senza rete. Solo la directory `/var/lib/xtrapec-monitor` è montata read-only in `/run/xtrapec-monitor` su API e worker. Con Compose, aggiungere `-f compose.storage.yaml` al file della topologia scelta; con Portainer integrare quel mount e `HOST_STORAGE_MONITOR_ENABLED=true` in entrambi i servizi, preservando tutti i mount esistenti. Non montare `/` o socket Docker. Non attivare se non esiste lo snapshot valido. Il collector non modifica dati PEC e il runner non installa il timer.

In Amministrazione > Monitoraggio: totale, occupato e disponibile (GiB), percentuale stile df `used/(used+available)`, data e stato. I blocchi riservati spiegano eventuale differenza tra totale e somma di usato/disponibile. Fino a 80% normale; >80% e <=90% arancione; >90% rosso. Comparazione su valori non arrotondati. Un campione più vecchio di 180 secondi è scaduto, assente/invalido è indisponibile, nessuno dei due genera falso rientro. Il worker coordinatore registra nel DB le transizioni, notifica gli admin attivi nel centro notifiche e, se abilitate le notifiche email per errori di sincronizzazione, nella coda mail con controllo destinatari. Una variazione nella stessa fascia non genera duplicati; rientro sotto soglia normale genera un avviso di recupero. Cambio della composizione dei filesystem/ruoli può generare un nuovo stato. I tempi di avviso dipendono dai cicli effettivi del worker. Spazio DB remoto non misurato: usare monitoring del server DB. Per rollback disabilitare timer e configurazione/mount dopo verifiche, non eliminare dati.

## QA e sicurezza

Migrazione additiva `024_storage_monitor`: unica tabella di stato, nessuna riscrittura delle PEC. Backup logici formato 1 schema 023 leggibili da 024, ripristino solo su clone isolato già migrato a 024. I nuovi stati runtime non sono archiviati e vengono azzerati sul clone. Non ripristinare a ritroso. Eseguire `QA_LOW_MEMORY=1 bash scripts/check_candidate_030b30.sh` su host Docker autorizzato. Include nuove prove PostgreSQL TLS (certificato sintetico valido e hostname errato), immagini e scansioni correlate. Il test reale è ancora da eseguire. Nessuna pubblicazione o modifica Portainer autorizzata.
