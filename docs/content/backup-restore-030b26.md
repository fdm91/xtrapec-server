> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

## Beta.27 — Leggibilità dei backup

Il nome del piano e il conteggio categorie sono separati; espandere Contenuto del backup per la lista completa. Destinazione/profilo e ora/fuso su righe distinte. Archivio operazioni: nome/data, operazione, stato e dimensione distinti. Dettaglio usa label/valori, lista categorie, hash ed errore a capo, durata e dimensione non disponibili mostrate con trattino. Nessun cambio a job, schema o retention.

---

# Backup e ripristino (0.3.0-beta.26)

Development preview, disabilitata per default. Solo amministratori; per scrittura, trasferimento, test e ripristino serve una sessione con MFA/passkey creata negli ultimi 10 minuti. Non è' un servizio di conservazione PEC a norma. Prima della produzione completare collaudo PostgreSQL, build, restore e ogni destinazione reale.

## Contenuto selettivo

In Amministrazione > Backup e ripristino, creare fino a 50 piani indipendenti. Preset Sola configurazione, Dati e archivio PEC, Completo; ogni voce resta deselezionabile. Le categorie rappresentano tabelle/dati interi, non singoli utenti o caselle.

| Selezione | Contenuto |
|---|---|
| Impostazioni amministrative | Policy sicurezza, IP, sessioni, audit/syslog, campagne, piani e profili backup |
| Utenti, gruppi e fattori | Account locali/LDAP, gruppi, appartenenze, hash password, TOTP/passkey |
| Ruoli, permessi e token | Ruoli PEC, grant utenti/gruppi, configurazioni token (revocati in recovery) |
| Caselle PEC e credenziali | IMAP/SMTP, archivi esterni, mapping e cursori |
| LDAP, SMTP, Graph e Web Push | Configurazioni e segreti cifrati |
| Tema, logo e personalizzazione | Impostazioni e logo |
| Regole, rubriche e preferenze | Etichette, automazioni, contatti, preferenze email |
| Messaggi PEC e ricevute | Record, stati, ricevute, assegnazioni, etichette, location IMAP |
| File EML originali e allegati PEC | Byte esatti dei file referenziati, allegati nel MIME |
| Registro audit e prove | Eventi, prove di scadenza e coda inoltro |
| Bozze e campagne | Bozze, relativi file, campagne, destinatari, allegati binari |
| Storico notifiche | Record in-app |

Le prime sette sono config-only. I backup logici DB non contengono sessioni, challenge, cache runtime di quota/health, sottoscrizioni e code push/email, catalogo job. Hash/verificatori e segreti cifrati degli account sono sensibili. Non esportare chiave applicativa nel backup. Snapshot DB PostgreSQL REPEATABLE READ, lettura a flusso; EML verificati per hash disponibile e dimensione. Una cancellazione concorrente o file mancante fa fallire il job, non produce un backup dichiarato valido. Il formato è logico, non `pg_dump`; mantenere anche il backup nativo e il piano DR. I mount di trust/TSR/CA/checkpoint, `.env`, segreti host, configurazioni rclone esterne, immagini, log proxy/OS/collector non sono nel backup logico: copiarli separatamente con procedure sicure. Il solo DB senza EML non ricostruisce la PEC originale.

## Prerequisiti Docker

Predisporre un filesystem privato per `/data/backups`, separato dai dati se possibile (il volume predefinito non garantisce separazione fisica); dimensionarlo per snapshot, cifratura, verifica e readback simultanei. Default `BACKUP_MAX_BYTES=107374182400` (100 GiB per archivio e payload); `BACKUP_MIN_FREE_BYTES=2147483648` (2 GiB riserva), adattare al carico. Lo spazio è verificato ripetutamente, non riservato contro altri processi. Il temporaneo in chiaro è privato ma il filesystem deve essere protetto/cifrato a riposo; un crash può lasciare temporanei fino a pulizia. Conservare offline entrambe le chiavi, separatamente dal backup. Generare UNA VOLTA una chiave di recupero indipendente, con `umask 077; python3 -c 'from secrets import token_bytes; from base64 import urlsafe_b64encode; print(urlsafe_b64encode(token_bytes(32)).decode())' > /percorso/privato/xtrapec-backup-key` (file nuovo, non sovrascrivere). Montare read-only in API e worker a `/run/secrets/xtrapec_backup_key`, leggibile UID 10001, non pubblicarla o inserirla nei log. Preservare `APP_ENCRYPTION_KEY` originale. Abilitare `BACKUP_ENABLED=true` solo dopo preflight e test. Recovery GUI resta `BACKUP_RESTORE_ENABLED=false` finché il clone non è' pronto. Il coordinatore gestisce job a intervalli di circa 15s; un solo coordinatore. Nginx interno prevede streaming, configurare separatamente i limiti dimensione, timeout e buffering del reverse proxy esterno.

## Destinazioni

- Locale: solo config-only, retention obbligatoria 1-7 giorni; elenco e download. Nessun DB/EML persistente locale. Scadenza effettuata dal worker attivo.
- Download: manuale, archivio cifrato temporaneo, trasferimento streaming, cancellato dopo completamento lato server o TTL 24h. Non prova che il browser abbia scritto su disco; verificare SHA256 dopo download. Niente scheduler su browser assente.
- Volume NFS/SMB/NAS: montarlo sull'host Docker, poi in API e worker a `/backup/remote`. Creare sul NAS `.xtrapec-backup-target` contenente un identificativo univoco e una sottocartella dedicata esistente e scrivibile. Se mount/marcatore assente il job fallisce; non scrive nel fallback locale. Indicare identificativo e percorso relativo.
- S3-compatible: profilo GUI con provider AWS o Other, regione, endpoint HTTPS (obbligatorio Other), access e secret key, piano con bucket/prefisso relativo. MinIO, Wasabi e B2 S3 richiedono endpoint e permessi appropriati; collaudare.
- SFTP: host, porta, utente, password o file chiave privata, `known_hosts` verificato. File relativi sotto mount privato `/run/backup-config`; non accettare fingerprint non verificati. Piano con percorso remoto relativo. Shell remoto disabilitato.
- SharePoint: profilo rclone `onedrive`, `drive_type=documentLibrary`, ID raccolta documenti e ID cartella radice, autorizzazione OAuth, client ID/secret ove necessari; sottocartella dedicata. Usare Microsoft Graph e autorizzazioni minime.
- Google Drive: profilo `drive`, ID cartella radice, eventuale shared drive ID e OAuth, client ID/secret ove necessari; percorso relativo. Non usare il Drive del progetto per backup delle installazioni.

La GUI crea profili remoti con i campi di cui sopra; per OAuth ottenere inizialmente un token JSON con refresh token tramite `rclone config`/`rclone authorize` su postazione autorizzata (provider e app OAuth dell'azienda). Non incollare token in chat. Montare in alternativa profili esistenti `rclone.conf` in `/run/backup-config`, privato e scrivibile per refresh, con gli stessi vincoli TLS/host key/cartella. Le credenziali dei profili GUI sono cifrate in DB e non restituite; configurazione rclone transitoria in `/dev/shm`, refresh persistito cifrato. Per sostituire un profilo crearne uno nuovo; i backup precedenti restano legati al precedente. Nessun wizard di consenso OAuth integrato. Test destinazione scrive, rilegge e rimuove un oggetto di prova, non certifica il ripristino. Il backup remoto è verificato rilegendo l'intero archivio e confrontando SHA256; possibili costi di traffico. Una risposta del provider non dimostra immutabilità o durata della conservazione. Configurare ACL minimi, Object Lock/WORM e copie indipendenti se richiesti; la retention applicativa non supera policy WORM o cestino del provider.

## Piani, retention e monitoraggio

Impostare nome, categorie, destinazione, percorso e retention; scheduler giornaliero ora HH:MM e fuso IANA, es. Europe/Rome. Un job per giorno locale per piano: al riavvio recupera la giornata corrente se dovuta, non tutte le giornate perse; cambio ora legale gestito con data locale. Download solo manuale. Retention remota giorni o senza scadenza, nessun tetto applicativo prefissato (limiti numerici della piattaforma); scadenza solo dei propri oggetti identificati, secondo policy del job, preservando l'ultima copia remota registrata valida per piano/destinazione. Non è' garanzia che la copia rimanga accessibile: monitorare e testare periodicamente. Se credenziali/destinazione cambiano, nessuna cancellazione cieca. Job interrotti segnati falliti, nessun retry ambiguo; eventuali oggetti orfani non sono dichiarati validi, ispezionare manualmente. Catalogo server-side paginato, stati, data/ora, dimensione, hash, durata, esito, scadenza; monitoraggio ultimo/prossimo/ultima verifica/ultimo restore su clone e coda. Fallimento automatico: notifica in-app per admin e email tramite SMTP/Graph di sistema se configurati. Nessun invio reale nel collaudo locale. La chiusura del browser non interrompe job schedulato.

## Ripristino selettivo sicuro

1. Elenco backup > Prepara ripristino (recupero e verifica autenticata) oppure Importa archivio `.xpb`. Attendere Completato; selezionare le categorie contenute nell'archivio. Manifest e hash verificano formato, schema, file e chiave. Cifratura a blocchi AES-256-GCM con EOF autenticato, tar compresso interno; non esegue SQL fornito dall'archivio. Formato v1 compatibile con schema `023_backups` e stessa chiave applicativa. Non è' un formato pubblico stabile o uno standard di conservazione.
2. DBA predispone un database PostgreSQL **diverso per nome** con schema 023 (clone coerente o nuova istanza migrata) e volume EML distinto. Ferma ogni applicazione/worker del clone, blocca egress verso provider, preserva snapshot del clone. Creare nella DB di recupero `CREATE TABLE xtrapec_restore_target (marker text NOT NULL);` e inserire una sola UUID casuale generata dal DBA. Scrivere la stessa UUID nel file `.xtrapec-isolated-restore` della radice del volume di recupero. Non usare database o volume live, alias, mount annidati o symlink.
3. Montare solo nel worker URL DB target in `/run/secrets/xtrapec_restore_url:ro` (file privato), e volume `/recovery/mail`. Abilitare `BACKUP_RESTORE_ENABLED=true`. La UI permette la selezione delle categorie e conferma esplicita; nuovo login MFA/passkey necessario. Il server verifica nome database effettivo, schema, marker DB/volume e separazione dai percorsi protetti. Il marcatore è una dichiarazione operativa, non certifica che il clone sia offline: isolamento a carico del DBA.
4. Applicazione transazionale per PK senza cancellare record esistenti, verifica FK/unique; conflitti su PEC/prove o EML rifiutati, non forza overwrite. Config-only conserva cursori esistenti e inizia da 1 per nuove cartelle. Le dipendenze devono esistere nel clone o essere selezionate: ad es. messaggi richiedono caselle/identità e EML corrispondenti, permessi richiedono caselle/utenti/gruppi, audit può richiedere record storici. Su target non vuoto non è' un ripristino distruttivo point-in-time. Il restore revoca sessioni/token e cache, disabilita sync caselle/archivi, SMTP, LDAP, push, campagne, syslog/prune e scheduler backup; code di invio non riattivate, esiti incerti da riconciliare. Non sovrascrive la produzione. Un conflitto o commit incerto impone verifica/scarto del clone, non retry automatico.
5. Verificare ACL, hash EML, credenziali, MFA/passkey, account owner, eventi audit, riferimenti e completezza. Conservare e confrontare log di invio successivi allo snapshot. RPO/RTO, recovery drill, runbook cutover/rollback e verifica restore PostgreSQL reale sono gate successivi. Non attivare il clone su rete PEC o promuoverlo automaticamente. Per CLI offline stessa validazione: `python -m app.cli.restore_backup --archive /path/archive.xpb --target-url-env XTRAPEC_RESTORE_DATABASE_URL --mail-root /recovery/mail --groups admin appearance --confirm-isolated ISOLATED-OFFLINE-CLONE` (target URL in ambiente privato, stessa chiave). Omettere --groups per tutte le categorie presenti. Il ripristino completo della produzione resta processo autorizzato separato.

## API

Base `/api/v1/backups`: GET catalogo offset/limit; POST `/remotes`, POST `/plans`, PUT `/plans/{id}`, POST `/plans/{id}/run` e `/test`; POST `/jobs/{id}/stage`, POST `/import` (application/octet-stream e Content-Length), GET `/jobs/{id}/download`, POST `/jobs/{id}/restore` con `groups` e `confirmation=ISOLATED-OFFLINE-CLONE`. Tutte admin; mutazioni CSRF esistente e sessione forte recente, download no range/cross-site. Non passare URL DB o segreti di recovery nel JSON. Job pending/running/ready/failed/expired/consumed. Test/backup/stage/import/restore sono operazioni distinte. Nessun token API generico ha privilegi backup. Consultare OpenAPI dell'istanza isolata.


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.
I backup logici formato 1 schema 023 sono leggibili in 024; restore solo su clone già migrato a 024. Escluso stato runtime storage.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

Gli archivi 033 includono le distribuzioni, 032 rimangono cifrati e leggibili. Merge di firme con destinatari divergenti viene rifiutato. Per i dettagli vedi [Novità 0.7.0](novita-070.md).
