# Backup e ripristino

## Definire il piano

Prima di configurare un backup, stabilisci RPO (perdita dati tollerata), RTO (tempo di recupero), capacità, retention e responsabile. Un esempio per un ufficio è RPO 24 ore con backup giornaliero, da adattare al rischio e da verificare con un restore cronometrato. Salva DB, EML, configurazione e chiavi; un dump SQL senza archivio o chiave non permette il recupero completo. Proteggi una copia indipendente e prova periodicamente l'accesso.

## Backup applicativo

Abilita `BACKUP_ENABLED` solo dopo aver predisposto mount, spazio, chiave dedicata e destinazione secondo [configurazione](configuration.md). `BACKUP_RESTORE_ENABLED` resta false sul sistema ordinario: abilitalo solo sulla recovery isolata dopo verifica dei target. In Amministrazione → Backup configura il piano, categorie, destinazione e retention; pianifica fuori picco, avvia un test, controlla esito, hash, dimensione e log. Le categorie selettive non sono una copia completa: verifica che il piano includa tutto quanto necessario per ripristinare l'istanza. Non affidarti al solo verde del job. Per backup nativo e ripristino vedi [disaster recovery](recovery.md).


## Strategia
Mantenere backup nativo coerente di PostgreSQL + EML/archivio e configurazioni/chiavi separatamente, non solo il database. Stabilire RPO/RTO, copie indipendenti, retention e prova di ripristino. Conservare chiave applicativa e chiave backup offline separate. Non includere segreti in repository. Nessun downgrade dello schema tramite soli tag immagine.

## Backup applicativo
Disabilitato per default. Predisporre storage privato `/data/backups`, chiave di recupero distinta in `/run/secrets/xtrapec_backup_key` (read-only, UID applicativo 10001), dimensione e riserva spazio; `BACKUP_ENABLED=true` solo dopo test. In Amministrazione > Backup e ripristino creare piano config-only, dati/archivio o completo, selezionare categorie e destinazione. Locale solo configurazione con retention breve, download manuale, NAS mount verificato con `.xtrapec-backup-target`, oppure provider remoto configurato tramite rclone. Per schedulato scegliere orario/fuso e retention. Controllare hash e stato completato, readback e restore; monitorare errori. Il formato logico `.xpb` cifrato/autenticato non è `pg_dump` né conservazione legale. Non contiene chiavi host, `.env`, trust/CA esterni o sessioni runtime; copiare separatamente. Backup incompleti o job incerti non vanno considerati validi.

## Ripristino isolato
Preparare clone PostgreSQL con nome database distinto, schema target esatto e volume EML separato, servizi fermi e rete senza egress provider. Creare marker UUID identico nella tabella `xtrapec_restore_target` e nel file `.xtrapec-isolated-restore` del volume clone; verifica del marker non dimostra da sola isolamento. Montare URL target nel solo worker a `/run/secrets/xtrapec_restore_url`, volume `/recovery/mail`, chiave originale e backup key; abilitare `BACKUP_RESTORE_ENABLED` solo in ambiente controllato. Usare prepara/importa archivio, selezionare categorie coerenti, conferma esplicita e sessione forte. Merge transazionale, nessuna cancellazione automatica PEC; conflitti di hash/PK/FK devono bloccare. Recovery revoca sessioni/token e disattiva sync e canali esterni: verificare manualmente prima del cutover. Mai ripristinare in-place il live. Verificare conteggi, ACL, byte EML/hash, audit, identità, modalità e riconciliare scritture/invii fuori snapshot.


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


## Procedura di recovery applicativa su clone

Non usare il DB live o un alias che lo risolve. Il clone deve avere schema target `036_rule_run_reports`, nome DB diverso, storage EML distinto e marker UUID coincidente. Il DBA crea nella sola recovery una tabella `xtrapec_restore_target (marker text NOT NULL)` e inserisce un unico UUID casuale; lo stesso valore va nel file `.xtrapec-isolated-restore` nella root EML del clone. Verificare separazione reti, volumi, destinazioni e assenza writer del clone prima di abilitare. Il marker non sostituisce l'isolamento.

Montare nel solo worker che esegue il job il file DSN protetto `/run/secrets/xtrapec_restore_url:ro` e la root clone `/recovery/mail`. Preservare chiavi originali. In Backup e ripristino selezionare Prepara ripristino per archivio remoto oppure Importa `.xpb`; attendere verifica, selezionare categorie coerenti, confermare con sessione forte e conferma esplicita. La procedura esegue merge logico per chiavi, rifiuta conflitti di hash/FK/unique e non cancella automaticamente dati esistenti. Le dipendenze delle categorie devono essere presenti; non è un point-in-time distruttivo. Sessioni/token revocati, canali esterni/sync disattivati in recovery: non riattivarli finché non completato collaudo. I job di invio incerti devono essere riconciliati, non riprodotti. Dopo verifica ripristinare `BACKUP_RESTORE_ENABLED=false`, rimuovere i mount di recovery con procedura controllata e non promuovere automaticamente il clone. Vedi [DR nativo](recovery.md).

## Parametri — PlanIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `groups` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=len(GROUPS)` | Categorie backup ammesse da contratto; selezionare dipendenze coerenti. |
| `destination` | `Literal['local', 'download', 'mount', 's3', 'sftp', 'sharepoint', 'gdrive']` | `'local'` | — | Destinazione backup; local/download/mount/s3/sftp/sharepoint/gdrive con vincoli diversi. |
| `remote` | `str` | `''` | `max_length=64` | Alias o identificativo target remoto configurato, richiesto per destinazioni remote. |
| `path` | `str` | `''` | `max_length=1024` | Percorso relativo sicuro sul target, non assoluto o traversal. |
| `retention_days` | `int \| None` | `7` | `ge=1` | Locale 1–7 giorni e solo config; remoto giorni >=1 o null senza scadenza; download null. |
| `scheduled` | `bool` | `False` | — | Attiva pianificazione giornaliera backup; download solo manuale. |
| `hour` | `str` | `'03:00'` | `pattern='^(?:[01][0-9]\|2[0-3]):[0-5][0-9]$'` | Orario locale HH:MM backup. |
| `timezone` | `str` | `'Europe/Rome'` | `max_length=100` | Timezone IANA, esempio Europe/Rome; verificare DST. |

## Riferimenti operativi

[Profili di destinazione backup](backup-profiles.md)

## Scheda di collaudo backup prima della schedulazione

Per ogni piano registra categorie incluse/escluse, destinazione, orario/fuso, retention, chiave recupero e spazio di staging. Esegui un backup di test autorizzato, osserva stato job, dimensione, SHA e destinazione; rileggi la copia indipendente senza modificare il catalogo. Non considerare ready equivalente a restore: in un ambiente isolato ripristina con le chiavi originali e verifica DB, EML, allegati, audit, grant, utenti, impostazioni incluse e ricevute. Misura durata effettiva e ultimo punto recuperabile. Per backup config-only descrivi chiaramente che non contiene tutto l'archivio PEC; per disaster recovery conserva copia coerente di DB, file, config e chiavi. Configura retention solo dopo avere verificato che non elimini l'unica copia recuperabile; applica un piano indipendente dal server. Un errore di backup non si risolve cancellando spool o job dal DB. Durante un ripristino mantieni worker e provider isolati, così un archivio storico non provoca invii duplicati.

## Esecuzioni storiche e backup 036

I backup applicativi non esportano `rule_runs`, `rule_run_items` e `rule_run_results`; al ripristino i job transitori vengono azzerati. Un backup fisico coerente include queste tabelle. Scaricare i report richiesti prima della scadenza di sette giorni, conservarli in area autorizzata secondo policy e terminare o annullare job prima del freeze. Il ripristino dei dati non ricostruisce i report applicativi scaduti. Il decoder supporta 035 e versioni precedenti compatibili, ma il target attuale deve usare schema 036 e chiave originale.

I mount di backup devono essere leggibili/scrivibili dall'UID/GID 10001 secondo lo scopo; verificare il ripristino di PostgreSQL non-root su clone prima di qualsiasi upgrade. Non cambiare chiavi o proprietari in massa.


## Android 0.8.3

Schema 037: i device/grant Android e i job di consegna sono transitori ed esclusi dall'archivio selettivo. Il ripristino isolato li elimina anche nel target; l'app deve associarsi di nuovo. Il decoder conserva compatibilità con archivi 036. Conservare separatamente chiavi e backup coerente; non ripristinare una sessione o un grant.

## Integrazione dipendenze 0.8.3 — candidata privata

Ripristinata la recipe completa rclone verificata sulla 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, lock del sorgente e controllo govulncheck) e Pydantic Settings 2.14.2 con hash della wheel. La compatibilità deve essere verificata sul commit esatto 0.8.3. Non cambia la migrazione 037 né il contratto push 2. Il laboratorio OpenSSL non equivale a pacchetti runtime approvati: rimangono il blocco esplicito della build candidata, la qualificazione delle librerie e la review del gateway. Nessun digest GHCR, release o deploy attestato. Usare esclusivamente un manifest verificato e le procedure di backup/restore prima di aggiornare.

## Remediation rclone 0.8.3 — candidata privata

Il binario di backup conserva rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 e tutti i provider. La patch e i lock verificati nel laboratorio privato aggiornano x/crypto a 0.59.0, x/sys a 0.50.0, x/term a 0.48.0, x/text a 0.44.0 e x/sync a 0.25.0; il modulo OpenPGP legacy non è ammesso. La build integrata verifica hash, grafo, binario e govulncheck senza risolvere nuove versioni; la CI confronta il binario dell'immagine API e ripete smoke, Trivy raw e SBOM. Nessun campo GUI, API, schema, permesso, configurazione o formato backup cambia; le traduzioni IT/EN restano invariate. Prima di un upgrade usare esclusivamente immagini approvate e manifest digest, verificare backup coerente e restore isolato e collaudare i provider effettivi. In caso di errore non promuovere la candidata; mantenere immagine e configurazione precedenti. Il laboratorio è passato, la nuova CI integrata è ancora da verificare. Le librerie OpenSSL incorporate, QA/DR, documentazione HTTPS e approvazioni rimangono gate obbligatori; nessun rilascio o deploy autorizzato.


### Preparazione sicurezza retention IMAP (issue #7, non attiva)

Il nucleo privato verifica UIDVALIDITY, UID, data del provider, dimensione e byte identici all'EML locale; non usa mai EXPUNGE globale o CLOSE. Richiede UIDPLUS o IMAP4rev2 e un callback obbligatorio per registrare durevolmente il tentativo e la copia di recupero prima di STORE/APPEND. Il ripristino di un'origine rimossa verifica tutti i quota root riportati e STORAGE/MESSAGE applicabili, margine prudenziale, assenza di copie byte-identiche e conferma APPENDUID con rilettura; nessuna ripetizione automatica dopo esito ambiguo. STORAGE è una stima, non una prenotazione (RFC 9208); eventuali risposte non supportate bloccano l'operazione. Le capsule sperimentali `.xpr` conservano EML originale e metadati autenticati AES-256-GCM su directory separata sotto la radice backup; scrittura esclusiva, fsync e rilettura completa, nessuna pulizia automatica. La separazione dei percorsi non prova indipendenza fisica dei dispositivi: il piano DR deve proteggere anche le capsule e la chiave di recupero indipendente. Nessun collegamento a worker/API/UI e nessun nuovo schema in questa fase; non è possibile attivare queste operazioni. Prima dell'attivazione servono registro persistente, isolamento, backup/DR, migrazione, configurazione per casella, controlli di autorizzazione, riconciliazione dei tentativi e UID ripristinati, test provider e PostgreSQL, QA visivo e nuova candidata. Nessun cambiamento runtime. Riferimenti: https://www.rfc-editor.org/rfc/rfc4315.html e https://www.rfc-editor.org/rfc/rfc9208.html.


### Registro retention IMAP (issue #7, candidata privata)

Migrazione additiva `038_provider_retention` da `037_mobile_push`: policy assente/disattivata per le caselle esistenti, generazione della configurazione, registro per posizione con UID/UIDVALIDITY, prova EML, stato tentativo e UID ripristinato. La prova e il tentativo sono impegnati nel DB prima della scrittura IMAP; esiti ambigui si riconciliano esclusivamente in lettura. Il backup logico include policy e registro nelle categorie caselle e messaggi; gli archivi precedenti rimangono leggibili secondo il nuovo decoder, con regressione integrata ancora da eseguire. In un clone ripristinato le policy sono disattivate, i lavori non tentati annullati, gli esiti tentati non confermati restano incerti, le sessioni non riutilizzabili. Conservare separatamente il vault cifrato `.xpr` e la chiave di recupero su storage e backup indipendenti; il solo archivio logico non include il vault. Rollback mediante backup coerente e riconciliazione dello stato remoto, non downgrade automatico. Orchestrazione verificata con DB SQLite e IMAP sintetici; integrazione runtime, API, UI, PostgreSQL e QA provider ancora pendenti. Nessuna cancellazione attivabile.

## Recuperabilità retention provider (schema 038)

Il backup logico include policy e registro delle posizioni provider. Prima di cancellazioni remote serve un archivio completo autentico con ripristino isolato riuscito nelle 24 ore precedenti, chiave indipendente e vault `.xpr` separato e disponibile. La capsula contiene l'EML corrente verificato, mentre il ripristino completo qualifica la procedura DR. Le capsule non sono incluse nel backup logico: conservarle e proteggerle separatamente insieme alla chiave di recupero. Un clone disabilita caselle e policy, cancella code non tentate, conserva tentativi incerti e invalida le sessioni; non riattivare finché non è stata riconciliata l'identità remota. Vedi [IMAP](imap.md).
