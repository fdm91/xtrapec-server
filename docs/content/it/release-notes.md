# 1.0.0 — prima stable in preparazione

## Candidata 1.2.0

Candidata locale con scansione ClamAV opzionale, anteprime passive, verifiche periodiche e promemoria di backup per gli amministratori.

## Candidata 1.1.0 — non pubblicata

In **Amministrazione → Antispam**, abilita il filtro e il punteggio. La soglia iniziale è 6. Per l'indirizzo originale scegli **Indirizzo del mittente** nelle regole. In **Amministrazione → Gateway push Android** configura l'origine HTTPS e il client Firebase, poi verifica il gateway. La cancellazione dal provider è sospesa se manca il monitoraggio disco, la misura è scaduta o l'uso supera il 95%.

Schema `041_admin_controls` (da 038): eseguire backup verificato e prova di ripristino isolata prima di migrare. Discussioni Enterprise su PEC in arrivo: anche utenti in sola lettura possono commentare le PEC accessibili, senza altri permessi. Testo cifrato, paginazione cronologica; i rifiuti storici derivano dall'audit finché conservato e mantengono le autorizzazioni della motivazione. Risposta singola/a tutti e inoltro hanno eventi SMTP distinti; l'identificatore operazione collega gli eventi senza esporre destinatari.

Il nuovo indicatore distingue posta ordinaria, trasporto anomalo, busta PEC riconosciuta e dati non classificati. Non costituisce prova di autenticità. I messaggi storici restano non classificati fino alla lettura del dettaglio o elaborazione locale verificata; `python -m app.cli.classify_transport --limit 100` è un comando candidato da eseguire in manutenzione, con paginazione `--after` usando il cursore restituito e nessuna modifica a EML o provider. Le liste consentite prevalgono sul blocco; un amministratore può aggiungere/rimuovere un singolo mittente di posta ordinaria a livello istanza, senza cancellazione o apprendimento globale implicito.

Nella lista PEC, il contatore Discussione interna indica i commenti altrui da leggere e apre la conversazione sul primo commento non letto. Per scrivere dalla lista usa Azioni → Aggiungi commento. Lo scudo verde identifica una busta PEC riconosciuta, quello rosso la posta ordinaria. Il colore indica il tipo di messaggio e non attesta la validità della firma. I trasporti anomali e i dati insufficienti mantengono un avviso testuale. Da Posta inviata, Rispondi e Rispondi a tutti partono dai destinatari originali e richiedono il permesso di invio. Le liste locali si configurano in Amministrazione → Antispam. La lettura non impedisce la correzione IMAP. Messaggi con collegamenti o modifiche operative richiedono una verifica manuale.

IMAP: cambio connessione o riattivazione richiedono LIST autenticato; le bozze remote rimangono escluse (non sono bozze locali), spam/cestino/cartelle ambigue esclusi per impostazione iniziale. I namespace con snapshot non possono essere ripuntati automaticamente.

Gateway Android: configurazione volontaria di deployment, senza fallback centrale. Variabili `MOBILE_PUSH_GATEWAY_ENABLED=false`, `MOBILE_PUSH_GATEWAY_URL` (origine HTTPS verificabile), `MOBILE_PUSH_GATEWAY_PROJECT`, `MOBILE_PUSH_GATEWAY_APP_ID`, `MOBILE_PUSH_GATEWAY_CLIENT_API_KEY` (configurazione client Firebase con restrizioni, mai credenziali service account). L'API autenticata restituisce configurazione solo se pronta e coerente. Il salvataggio in Amministrazione prevale sulle variabili di ambiente per API e worker. I vecchi grant non vengono riutilizzati su configurazioni differenti. Lasciare disabilitato finché non qualificati APK firmato, progetti indipendenti, gateway e immagini. Il gateway rimane esterno allo stack predefinito. Il payload provider è generico; l'app deve verificare sessione/ACL e consenso prima del preview privato.

Nginx candidato: 1.30.9, aggiornamento immagine da verificare con Trivy, SBOM, licenze e regressioni. Per generare il kit remoto prima di calcolare i checksum: `python release/publisher/remote_portainer.py local-installation.zip --installation-zip candidate-installation.zip`. Non alterare gli ZIP 1.0.0 pubblicati. Solo il web può pubblicare la porta privata; limitare via firewall Docker l'accesso al reverse proxy fidato, terminare TLS sul proxy.

Tutte le modifiche sono candidate: nessun rilascio, deploy o collaudo provider/Android implicito.


**Stato: candidata privata, non pubblicata.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Il codice funzionale deriva dalla candidata 0.8.3; la 1.0.0 richiede nuova qualificazione legata al commit e alle immagini esatte.

Correzione finale dell'interfaccia: versione 1.0.0 nel footer condiviso, in italiano e inglese, e collegamento Developed by FDM91 al profilo GitHub ufficiale. Nessuna modifica alle API, ai permessi, al database o alle dipendenze; qualificazione differenziale della nuova immagine web e identità del commit ancora obbligatorie.

QA della release: allineato il test di regressione della versione OpenAPI e health alla 1.0.0. Restano obbligatori i controlli sulla versione esatta della candidata in configurazione applicativa, OpenAPI e health. Nessuna modifica a runtime, schema, dipendenze o GUI; qualificazione completa ancora pendente.

Correzione interoperabilità IMAP: dopo il login sono ammesse al massimo otto risposte CAPABILITY complete, tutte byte per byte identiche; risposte discordanti o malformate bloccano l'operazione. Solo il flag transitorio `\Recent`, gestito dal server, è escluso dal confronto delle prove. UID, UIDVALIDITY, data, dimensione, byte EML, flag persistenti, quota, vault e ripristino completo recente restano vincolanti. Le prove diagnostiche su Aruba e PosteCert hanno completato cancellazione e ripristino del solo EML sintetico in cartelle nuove; non costituiscono accettazione del worker o della candidata modificata. Due nuove regressioni portano il gate backend atteso a 582 PASS e sei skip esclusivamente PostgreSQL da recuperare nel laboratorio TLS. Il verificatore offline accetta anche il suffisso temporale pytest in formato ore:minuti:secondi senza cambiare conteggi o requisiti. Nessuna modifica a schema, dipendenze, API o GUI; la retention resta disattivata per default e la pubblicazione bloccata.

Aggiornamento sicurezza rclone 1.0.0: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) usa Go 1.27.5, x/net 0.64.0 e x/crypto 0.60.0 per correggere CVE-2026-97044, 97047, 97048, 97049, 97050 e 97053. La qualifica privata del solo input ha verificato il delta esatto dei moduli, govulncheck sul sorgente e sul binario, Trivy e smoke isolato. Restano invariati i provider, il formato backup, le API, lo schema, la configurazione e le stringhe IT/EN. La build finale deve verificare il binario e la licenza installati, inventario Go, SBOM, scansioni complete e i percorsi backup/restore interessati. Conservare il precedente input e le evidenze; non distribuire candidate private. Licenze e sorgenti corrispondenti del nuovo input, inclusa la ricompilazione/ricombinazione ove richiesta, restano da riconciliare prima della pubblicazione.

## Funzionalità e compatibilità

- Modalità Personal con gestione semplificata ed Enterprise con utenti, gruppi, assegnazioni e ACL per casella.
- Motivi Aurora, Bubbles, Eclipse e Nessun motivo; temi chiaro, scuro e sistema; interfaccia IT/EN.
- Archivio PEC originale, sincronizzazione IMAP, invio SMTP, ricevute, ricerca, bozze, allegati e audit.
- MFA e passkey, notifiche email localizzate, Web Push e notifiche interne. Push native Android disabilitate nella 1.0.0; gateway opzionale self-hosted pianificato per la 1.1.0. Alcune passkey Bitwarden su Android richiedono verifica di interoperabilità.
- Retention e ripristino sul provider disattivati per impostazione predefinita. Non attivarli senza verifica provider, vault indipendente e ripristino completo verificato. Nessuna cancellazione automatica delle PEC locali.

## Installazione e aggiornamento

La prima release pubblica non ha ancora percorsi di aggiornamento pubblici certificati. Usare soltanto Compose, manifest e checksum della versione approvata; non utilizzare immagini private o tag mobili per il deploy. Conservare DB, archivio EML, configurazione e chiavi coerenti; verificare il ripristino in un ambiente isolato. Con PostgreSQL esterno è richiesto TLS verify-full. Non eseguire il downgrade del solo container dopo una migrazione.

## Limiti e gate

Qualificazione 1.0.0, collaudo Enterprise, benchmark, DR, verifica di sicurezza e licenze, pacchetto sorgenti, documentazione HTTPS e digest di registry ancora da completare. Nessuna promessa di disponibilità della release o conformità normativa. Storico azioni e audit di risposte/inoltri previsti dopo 1.0.0.

---

# 0.8.3 — predisposizione notifiche Android (candidata)

**Storico:** il prototipo di servizio centrale descritto nelle note 0.8.3 non è supportato dalla 1.0.0.

**Stato:** branch di sviluppo privato, nessuna pubblicazione o deploy. Migrazione additiva 036 → 037, nessuna modifica alle PEC. Il canale Android non dipende dall'interruttore amministrativo Web Push/VAPID; nessun Project ID o chiave Firebase da configurare nelle singole installazioni. Le preferenze personali e il consenso Android rimangono vincolanti. Il recapito reale non è ancora operativo: gateway ufficiale, nuovo client Android contract 2, progetto Firebase e QA end-to-end sono prerequisiti bloccanti.

## Backend
- `GET /api/v1/mobile/capabilities`: discovery pubblica locale, nessuna chiamata in rete; `push:false` per il vecchio contract 1, `push_contract:2` indica il nuovo protocollo. Le passkey native non sono abilitate da questa modifica.
- `GET /api/v1/mobile/push-status`: sessione autenticata valida, nessuna impersonificazione, MFA e cambio password completati. Restituisce contract 2 e disponibilità del gateway verificata via HTTPS, cache positiva 60 s/negativa 15 s, nessuna credenziale.
- `PUT /api/v1/mobile/devices/current`: sessione + CSRF; corpo JSON massimo 2048 byte, esattamente contract (2), grant opaco 43–128 caratteri e binding opaco 32–128 caratteri base64url. Il vecchio corpo token FCM è rifiutato. Verifica gateway prima dei lock; ricontrollo sessione/utente dopo la verifica. Un device per sessione, massimo cinque grant attivi per utente, idempotenza sullo stesso grant e binding, nessuna riassegnazione locale tra utenti/sessioni. Il grant è cifrato con APP_ENCRYPTION_KEY, hash per unicità, scadenza minima tra sessione e grant. Restituisce binding e expires_at. Audit senza grant/binding.
- `DELETE /api/v1/mobile/devices/current`: disiscrizione per la sola sessione corrente, CSRF, cascade della coda. La revoca della sessione o dell'utente elimina anche device/job. Il client deve annullare il binding e chiedere revoca del grant al gateway quando possibile.
- Eventi: nuova PEC, assegnazione, errore sync e quota casella, con stessi permessi e preferenze in-app/push correnti (incluse caselle controllate); non include ancora gli alert piattaforma senza casella. Coda in PostgreSQL, indice per stato/tempo e unicità device/notifica, claim con SKIP LOCKED, un job per ciclo worker di default, massimo tre se invocato esplicitamente; recheck ACL, utente attivo, sessione/MFA, assegnazione, preferenze, notifica non letta e scadenza prima dell'I/O. TTL coda 5 min, cleanup a 24h. Esito ambiguo non ritentato automaticamente, notifica in-app rimane. Una richiesta già in volo non è richiamabile: il dispositivo verifica binding e consenso. Accepted indica accettazione gateway, non recapito.
- Backup selettivi: escludere `mobile_push_devices` e `mobile_push_jobs`; cancellarli su ripristino isolato. Compatibilità decoder con schema 036 mantenuta. Nessun downgrade automatico: prima di migrare backup coerente DB/mail/config/chiave e test ripristino. Rollback documentato con ripristino coerente pre-upgrade, non cancellare tabelle o volumi in produzione.

## Gateway centrale: contratto da implementare e verificare
L'URL pubblico costante nel container è https://push.xtrapec.it (servizio da predisporre, non attestato attivo). Non contiene una chiave FCM. La chiave privata del service account deve esistere esclusivamente nel runtime del gateway gestito dal manutentore, mai nel repository, APK, immagine o build args di qualunque installazione pubblica. Configurazione Firebase ufficiale solo del manutentore. Il gateway non è un proxy FCM aperto e non accetta token destinazione o payload arbitrari dall'istanza. Prima di abilitare status:
1. App ufficiale → gateway: opt-in, Firebase App Check con allowlist esatta app ID e token consumabili per enrollment (provider Play Integrity per produzione; progetto/identità separata di test), prova di possesso del token FCM con challenge one-use, legata a binding casuale e consenso locale. Un challenge valido e atteso è l'unico percorso di rilascio del grant. Nessuna PEC/origin/account viene inviato.
2. Gateway → app: grant casuale per singolo dispositivo/binding, revocabile, massimo 7 giorni; rinnovo con prova, revoca su cambio token/istanza/logout. Il gateway conserva hash grant e token FCM cifrato, binding e scadenza; applica rate limit per dispositivo e globale, limiti enrollment, coalescing, quota, protezione replay. Nessuna API pubblica di invio arbitrario. Non fidarsi di header di IP non validati.
3. App → istanza XtraPEC: registra solo grant e binding in HTTPS; mai un token FCM raw nell'istanza. Grant limitato a un solo destinatario, nessun accesso alle API Google. Una copia del container non consente di inviare ad altri device. Proteggere anche il grant, non registrarlo nei log.
4. Istanza → gateway: GET /v1/status → HTTP 200 JSON esatto {contract:2,ready:true} soltanto dopo configurazione, preflight credenziali e readiness; POST /v1/grants/verify con Authorization Bearer grant, corpo {contract:2,binding} → HTTP 200 {contract:2,valid:true,expires_at:epoch_seconds}; POST /v1/deliver con identici header/corpo → HTTP 202 {contract:2,accepted:true}; HTTP 410 {contract:2,code:"grant_revoked"} soltanto per revoca certa. 429/5xx/risposte ambigue non autorizzano resend cieco. TLS verificato, nessun redirect/proxy ambientale, endpoint fisso, timeout (2,4) e risposta <=2 KiB. Non esporre credenziali nei log.
5. Gateway → FCM HTTP v1 con Google Auth/Admin SDK e credenziali a minimo privilegio: solo data-only {type:"xtrapec",binding}, TTL 60s, collapse key, testo generico creato localmente su Android. Separare errori temporanei da revoca certa del token. Il gateway è una dipendenza di disponibilità esclusivamente delle push: un suo guasto non blocca posta, Web Push, email o accesso. Nessun dato PEC, nomi, mittenti, oggetti, identificativi messaggio/casella o URL istanze oltre il confine.
6. Verifiche obbligatorie gateway/app: prova attestation e challenge reale, negative test per grant falsi/scaduti/replay/abusi, rate limiting, disiscrizione e rotazione token, interruzione gateway/FCM, revoca locale e remota, app chiusa/Doze/permesso OS, isolamento tra utenti/istanze, backup e migrazione reale PG, scansioni immagini e QA. FCM accettato non implica consegna.

Il costo del solo FCM è attualmente nullo sul piano Spark o Blaze (quote tecniche applicabili); gateway/hosting e altri prodotti Google possono avere costi. Fonti ufficiali: https://firebase.google.com/pricing ; https://firebase.google.com/docs/cloud-messaging/send/v1-api ; https://firebase.google.com/docs/app-check/custom-resource-backend ; https://firebase.google.com/docs/cloud-messaging/throttling-and-quotas . La 0.9.1 Android usa contract 1: richiede un nuovo APK e non può attivarsi con la sola configurazione Firebase. Nessuna credenziale, relay operativo o recapito reale attestati.

---

# 0.8.2 — Evidenza delle assegnazioni rifiutate

Candidata di sviluppo; schema invariato `036_rule_run_reports`. Nessun nuovo parametro, dipendenza, volume o modifica dei messaggi.

## Operatore e amministratore
In modalità aziendale, dopo il rifiuto di un'assegnazione, la PEC rimane non gestita e da assegnare. Nella lista In arrivo (anche Da assegnare) e nel dettaglio Admin e utenti con permesso effettivo di gestione della casella controllata vedono il badge rosso **Rifiutata** al posto di Non assegnata. Passare il mouse, usare Tab o toccare il badge per leggere il nome dell'operatore (nome visualizzato attuale, altrimenti username storico) e il motivo. Lo storico azioni resta disponibile anche per motivazioni lunghe. Il nome e la motivazione sono testo, non HTML. Gli operatori ordinari non ricevono il campo, neppure via API; valgono i permessi effettivi dell'identità impersonata in consultazione. Caselle condivise, modalità privata, ricevute tecniche, inviate, PEC già gestite/spam e assegnazioni presenti non mostrano il badge. Una nuova assegnazione, presa in carico o modifica esplicita degli assegnatari lo rimuove; regole di sola etichetta/stato non invalidano il rifiuto. Un nuovo rifiuto visualizza il motivo più recente. Se si torna allo stato non gestita senza riassegnazione, può ricomparire. Non è uno stato workflow aggiuntivo; i filtri e i contatori Da assegnare non cambiano. Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

## API, riservatezza e prestazioni
`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.

## Verifica e aggiornamento
Verificare su dati sintetici rifiuto, accesso Admin/Manager diretto e tramite gruppo, negazione operatore/Read Only, nuova assegnazione/annullamento, retention, lista e dettaglio IT/EN, hover/focus/touch, nessun HTML eseguibile. Conservare immagini 0.8.1 e backup coerente; non modificare database, rete, env o chiavi. Eseguire build e QA isolate dal nuovo SOURCE; non aggiornare Portainer o pubblicare prima dei gate previsti. Il rollback applicativo 0.8.1 non richiede downgrade di schema se la configurazione e i dati sono rimasti compatibili; in caso di incidente valutare backup e scritture successive. Nessun intervento su Personal, website, demo o NPM. Pubblicazione e produzione bloccate fino a tutti i gate, inclusa documentazione HTTPS approvata per commit/digest esatti.

## Modifiche introdotte nella 0.8.1 e presenti nella REV2

Le modifiche alle regole e ai report sono cumulative. Per il rifiuto vale esclusivamente la procedura REV2 sopra e nel [manuale dedicato](assignment-rejection.md).

## Regole: creazione e modifica
In Regole, selezionare la casella controllata gestita dall'operatore. Azioni → Modifica compila la stessa card di creazione, intitolata Modifica regola, e porta il focus alla sezione. Aggiungi condizione AND/OR, negazione, gruppi, priorità e azioni sono disponibili anche in modifica. Salva modifiche conserva l'identità della regola; Annulla esce dalla modifica. I campi obbligatori e la validazione server rimangono invariati. La descrizione testuale in anteprima e nella lista usa gli articoli e gli operatori localizzati, con parentesi solo per rendere evidente la logica. Una regola con NOT(AND) significa che non tutte le condizioni devono essere vere, non che tutte devono essere false.

La condizione Dimensione messaggio accetta valore e unità B, KB, MB o GB. Il valore viene convertito in un numero intero di byte; 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Gli operatori sono uguale (`equals`), maggiore (`gt`), inferiore (`lt`), maggiore o uguale (`gte`) e inferiore o uguale (`lte`). Le soglie e gli operatori già salvati non cambiano significato; i dati API restano byte, senza unità UI. L'Admin attivo e autorizzato è un destinatario valido delle regole storiche; la policy delle assegnazioni manuali non cambia.

## Esegui ora
1. In Azioni della regola selezionare Esegui ora. Per impostazione predefinita le PEC già assegnate, gestite, spam o risposte sono protette; l'opzione di inclusione è esplicita. Ricevute tecniche e risposta in corso restano escluse. Il worker combinato deve essere attivo.
2. Calcola anteprima esamina solo l'archivio inbound della casella selezionata. La progress bar indica esaminate/totale iniziale; il numero interessate cresce durante la scansione. Il totale è una fotografia iniziale: eliminazioni concorrenti possono ridurre le PEC esaminate. Non vengono modificate PEC, assegnazioni o stati durante l'anteprima. Nessun impatto: completamento automatico, avviso e nessuna conferma. Un'anteprima con risultati è in attesa di conferma, con scadenza di 30 minuti.
3. Conferma applicazione richiede il conteggio esatto e mantiene i controlli ACL, regola e stato di ciascuna PEC. L'esecuzione mostra modificate, saltate, fallite, avanzamento sul totale interessato. Le modifiche già confermate restano valide se si annulla l'esecuzione. Gli errori attesi su una PEC sono isolati mediante savepoint; gli errori globali interrompono il job. Le PEC cambiate o mancanti vengono saltate. Non si inviano PEC o notifiche massive.
4. Stato in fondo a destra: in corso (blu), completata (verde), con avvisi/errori (ambra), fallita (rosso), in attesa, in coda, annullata o scaduta. Il badge contiene sempre testo. L'annullamento dell'anteprima non modifica le PEC. Il worker ripara anche le anteprime 035 rimaste pronte a zero risultati; un job già confermato legacy non riceve un report ricostruito.
5. Scarica report Excel compare per le nuove esecuzioni confermate e terminate. File XLSX nativo con Riepilogo ed Esiti, ID esecuzione/regola/casella, contatori, orari UTC, ID PEC, esito, motivazione e codice. Comprende le PEC non elaborate dopo annullamento/arresto. Nessun corpo, allegato, oggetto o indirizzo mittente/destinatario. Le stringhe sono celle di testo, non formule. I report sono generati su richiesta, non condivisi tramite URL pubblico, accessibili solo all'autore del job con i permessi correnti richiesti sulla casella. Download registrato in audit. Scadenza dei job terminali dopo sette giorni; nessun nuovo archivio permanente dei report. Scaricare prima della scadenza e trattare il file come dato riservato.


## Stato del collaudo

Il manutentore riferisce collaudo della 0.8.2 REV2. Questa indicazione non equivale a pubblicazione stable: consultare [collaudo e limiti](acceptance.md) e [aggiornamenti](upgrade.md). Il portale identifica la versione applicativa 0.8.2 e la revisione sorgente REV2 separatamente.

## Preparazione release

Aggiornati i controlli PWA IT/EN e l’avvio manuale CI; comportamento applicativo invariato.

La CI risolve ora TypeScript dal lockfile frontend anche per i controlli avviati dalla root; nessuna modifica applicativa.

Corretto inoltre lo smoke test PostgreSQL della CI: genera una chiave temporanea valida per la migrazione 032 senza modificare la catena delle migrazioni.

Reso indipendente dalla serializzazione CSS del browser il controllo del footer: verifica geometrica su desktop/mobile e prova negativa. Nessuna modifica al layout applicativo.

Corretto anche il collaudo PWA in un profilo Chromium temporaneo non in incognito; il controllo di installabilità resta obbligatorio e nessuna protezione applicativa cambia.

Packaging candidato: Python 3.13 Alpine con dipendenze vincolate; Web non-root 8080; PostgreSQL 17 non-root senza gosu. Nessuna modifica funzionale, schema 036 invariato. Test separati dall'immagine finale; nuova CI e scansioni sulle immagini definitive obbligatorie.


## Gateway centrale 0.1.0 — implementazione candidata

Il servizio è nel repository server, directory `push-gateway/`, indipendente dalle installazioni cliente; usa FastAPI, SQLite WAL, Firebase Admin Python 7.8.0 (App Check consumabile) e invio HTTPS FCM HTTP v1. Non è stato esposto né configurato su Firebase. La build privata e la CI verificano il protocollo con provider sintetico; non attestano consegna FCM reale. Nessuna chiave di invio è inclusa nelle immagini o nel repository.

Il client ufficiale dovrà usare App Check con token monouso nuovo per ogni richiesta di enrollment; `POST /v1/enroll/start` e `POST /v1/enroll/confirm` richiedono `X-Firebase-AppCheck` verificato e consumato, App ID esatto del progetto e prova di possesso del token FCM. La challenge vale 120 s; il nonce viaggia solo via FCM. Il grant casuale dura al massimo sette giorni, è vincolato a un solo binding e token, e sostituisce quello precedente solo dopo prova riuscita. Il backend riceve solo grant e binding. La revoca è disponibile anche durante un guasto Firebase. I limiti persistono al riavvio (coalescing 15 s, 4/min e 240/giorno per token, 120/min e 20.000/giorno globali includendo challenge); gli eccessi sono rifiutati, le notifiche nel centro in-app rimangono. Il gateway invia esclusivamente segnali data-only, senza payload PEC né destinazioni arbitrarie. Un segnale in volo non può essere richiamato.

Configurazione solo del manutentore e istruzioni di laboratorio: [Gateway push](push-gateway.md). L'app Android contract 1 non è ancora compatibile. Le flag centrali di provisioning/readiness rimangono false fino alle verifiche; non esiste un interruttore globale Android nelle installazioni clienti. I volumi del gateway sono separati da PostgreSQL/PEC. Nessuna pubblicazione prima di scansioni, test con App Check/FCM reali, test Android e approvazione.

## Remediation rclone 0.8.3 — candidata privata

Il binario di backup conserva rclone 1.76.0, Go 1.27.4, OpenTelemetry 1.47.0 e tutti i provider. La patch e i lock verificati nel laboratorio privato aggiornano x/crypto a 0.59.0, x/sys a 0.50.0, x/term a 0.48.0, x/text a 0.44.0 e x/sync a 0.25.0; il modulo OpenPGP legacy non è ammesso. La build integrata verifica hash, grafo, binario e govulncheck senza risolvere nuove versioni; la CI confronta il binario dell'immagine API e ripete smoke, Trivy raw e SBOM. Nessun campo GUI, API, schema, permesso, configurazione o formato backup cambia; le traduzioni IT/EN restano invariate. Prima di un upgrade usare esclusivamente immagini approvate e manifest digest, verificare backup coerente e restore isolato e collaudare i provider effettivi. In caso di errore non promuovere la candidata; mantenere immagine e configurazione precedenti. Il laboratorio è passato, la nuova CI integrata è ancora da verificare. Le librerie OpenSSL incorporate, QA/DR, documentazione HTTPS e approvazioni rimangono gate obbligatori; nessun rilascio o deploy autorizzato.

## Passkey Android — integrazione privata 0.8.3

Recuperata selettivamente l'associazione DAL e WebAuthn nativa dal laboratorio precedente, senza il trasporto FCM legacy. Due parametri ambiente opzionali, default vuoti; nessuna migrazione o nuova dipendenza, nessuna modifica GUI. Origin Android derivata solo dal certificato di firma configurato, HTTPS/RP esatti e cookie Secure; verifica firma, UV, challenge, CSRF, MFA e contatore invariate. Discovery pubblica no-store e 404 senza associazione; Nginx inoltra il percorso esatto. Push contract 2 invariato. Aggiunti test HTTP con ES256 e attestation sintetiche, casi negativi e policy entrambi i fattori; esito da CI esatta. Collaudo fisico, proxy HTTPS, review e tutti i gate di release restano obbligatori. Per disattivare svuotare i due parametri dopo aver verificato fattori alternativi; nessuna cancellazione automatica delle passkey.


### Lock nativo API — preparazione privata 0.8.3

La ricetta AMD64 API usa la base Python fissata e la chiusura esatta di 31 APK firmati Alpine e quattro file Python per la compilazione di psycopg C 3.3.2. Acquisizione per URL, dimensione e SHA256 esatti, oppure riuso degli stessi byte da un archivio verificato; nessun aggiornamento APK dinamico, risoluzione alternativa o fallback. Stage builder (56 pacchetti) e runtime (33 pacchetti) separati, firma vendor e inventari completi verificati offline, compilazione wheel senza rete, libpq 18.7 e controllo versione build/runtime, timezone e CA della base invariati. Il normale build sorgente conserva rclone; la sola CI privata mirata riusa il binario esatto già qualificato e ne ripete smoke, QA API/PG TLS e scansioni raw/SBOM. Non è una qualificazione OpenSSL definitiva: il blocco della candidata e tutti i gate restano attivi. Nessun campo UI, stringa IT/EN, API, schema, configurazione o permesso cambia. Se un input ufficiale non è più disponibile, fermare la build e recuperare gli stessi byte verificati, senza cambiare versione o hash. Non distribuire questa build di test; usare solo immagini approvate e backup/rollback verificati.

### Candidata privata 0.8.3 — integrazione nativa

Il percorso privato rootless integra gli input firmati OpenSSL 3.5.9-r9000, Cryptography 50.0.2 con OpenSSL 4.0.3 e gRPC 1.85.4 con backport BoringSSL, preservando il lock libpq 18.7-r0 e il binario rclone qualificato. Le ricette effettive sono generate dal sorgente esatto, non dalle immagini sperimentali; tutti gli hash, le prove native, TLS/CMS/CRL, QA, Compose, scan e SBOM sono obbligatori. La build effettiva non è ancora attestata. Il publisher resta bloccato; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` e `fdm91/xtrapec:X.X.X` sono il contratto richiesto per un alias API da qualificare, non immagini monolitiche o tag già pubblicati. Il Compose approvato conserva API/Web/PostgreSQL distinti e digest esatti. Documentazione completa: [docs.xtrapec.it](https://docs.xtrapec.it/).

### Avvio e cifratura archivio PEC — schema 037

La versione 0.8.3 richiede lo schema PostgreSQL `037_mobile_push` per l'avvio. Il controllo dell'archivio riconosce questa revisione, mantenendo la verifica autenticata del marker e il rifiuto di archivi non verificati, schema obsoleto o sconosciuto. La conversione offline `python -m app.cli.encrypt_pec_archive` riconosce anche la revisione 037, oltre alle revisioni cifrate precedenti esplicitamente supportate. Non modificare manualmente `alembic_version`, non creare o cancellare il marker e non aggirare i controlli. Se serve la conversione, prima verificare un backup coerente, fermare tutti i writer, eseguire il dry-run e solo dopo la procedura documentata con conferma del backup. Verificare migrazione, avvio, healthcheck, integrità e rollback su clone prima della produzione.

## Aggiornamento input runtime

**Aggiornamento sicurezza 3 dicembre 2026 (candidata privata):** input ufficiali Alpine 3.24 firmati, OpenSSL 3.5.10-r0 e BusyBox 1.37.0-r32; Cryptography 51.0.0 con OpenSSL 4.1.1 e pyOpenSSL 26.5.1. Replay offline sui quattro runtime precedenti e probe di compatibilità Python superati. Il nuovo percorso privato congela SHA256, firme APK e payload nativi, riutilizza gRPC/BoringSSL, libpq e rclone qualificati; non riusa le vecchie librerie custom. Build completa, test CMS/CRL/legacy, PostgreSQL, scansione raw e QA della nuova candidata obbligatori; non ancora eseguiti. Nessun cambiamento delle funzionalità, schema 037, configurazione o dati. Nessuna pubblicazione o aggiornamento live. Le versioni custom citate nello storico sono quelle della precedente candidata bloccata dal refresh del 3 dicembre.

## Chiarimento legale (documentazione, 03/12/2026)

Precisati l'indipendenza del progetto, l'assenza di affiliazione con marchi terzi, la fornitura senza garanzie nei limiti di legge e la distinzione tra licenza MIT del codice originale e licenze dei componenti terzi. Nessuna modifica funzionale, di schema, di dipendenze o di licenza; verifica delle condizioni di redistribuzione ancora necessaria prima della pubblicazione.

## Raccolta licenze (documentazione, 03/12/2026)

Predisposti testi upstream e avvisi preliminari in `LICENSES/` e `THIRD_PARTY_NOTICES.md` per la futura 0.8.3; licenza MIT originale invariata. Restano da verificare i testi delle dipendenze transitive e gli obblighi di redistribuzione e sorgenti corrispondenti. Nessuna modifica runtime o autorizzazione al rilascio.

### Raccolta per 0.8.3 (03/12/2026)

Acquisiti i testi root dei 238 moduli Go, le licenze dei sei pacchetti npm runtime e gli avvisi installati Python/Nginx. La raccolta versionata conserva 328 testi distinti e inventari con mapping a componenti/versioni. Il modulo LGPL-3.0 `cloudsoda/sddl` incorporato staticamente in rclone richiede sorgenti e istruzioni di ricompilazione/ricombinazione. La verifica di altri sorgenti corrispondenti e delle licenze native/di sistema resta da completare; raccolta non equivalente a conformità di redistribuzione. Nessuna modifica runtime.

### Aggiornamento raccolta sorgenti e avvisi (04/12/2026)

Per la candidata privata server 0.8.3 sono stati predisposti quattro archivi locali di sorgenti, relativi a 82 revisioni Alpine runtime/ereditate, 238 moduli Go collegati, ulteriori input Go di build e sorgenti Python/nativi selezionati. Superata la ricompilazione isolata di rclone con libreria LGPL-3.0 modificata. Un supplemento versionato conserva 504 testi originali (728 riferimenti) byte per byte; il testo MIT upstream esatto di http_ece 1.2.1 è incluso separatamente, gli avvisi et_xmlfile/openpyxl nel supplemento. Nessuna modifica runtime o release pubblica. Gli archivi e gli avvisi devono essere riconciliati con gli artefatti esatti della prima stable 1.0.0 e resi effettivamente accessibili ai destinatari ove richiesto; revisione degli avvisi nativi/embedded e consegna finale ancora aperte.

## Modalità Personal — semplificazione in sviluppo per 1.0.0

In Personal si può segnare una PEC ricevuta come gestita/non gestita dalla lista, dalla selezione multipla o dal dettaglio senza conferma operatore e senza nota obbligatoria. La risposta SMTP non cambia automaticamente lo stato e non apre una richiesta di gestione: la PEC può essere marcata manualmente. Le bozze sono personali, senza condivisione a gruppi; assegnazione, presa in carico e relativo filtro non si applicano. Rimangono audit, ACL, protezione delle ricevute, permessi di modifica e blocchi di risposta contro invii concorrenti. In Enterprise conferme e note operatore restano obbligatorie per le normali azioni di gestione; il flusso post-risposta esistente non cambia. Nessuna modifica di schema.

### Affidabilità IMAP e invio SMTP

- Un FETCH incompleto, ambiguo o con dimensione EML diversa da RFC822.SIZE non avanza il cursore IMAP; l'importazione riprende dallo stesso UID. Un UID mancante viene saltato solo dopo una ricerca esatta che ne conferma l'assenza. Vale anche per cartelle aggiuntive e archivio.
- La risposta di invio include `smtp_refused_count`, numero di destinatari rifiutati dal server SMTP; non rappresenta una ricevuta PEC. L'interfaccia distingue l'invio parziale dal completo e invita a verificare gli esiti prima di ritentare, senza reinvii automatici.

### Concorrenza bozze

Modifica, eliminazione, allegati e invio serializzano le operazioni sulla riga della bozza dopo il controllo del blocco risposta. Una revisione cambiata durante la richiesta restituisce HTTP 409 senza invio SMTP; ricaricare la bozza. Aggiunta e rimozione allegati aggiornano la revisione. Un errore dopo la prenotazione dell'invio mantiene l'esito prudenziale `uncertain`, senza ritentare automaticamente.


### Revisione pre-stable — autenticazione forte (04/12/2026)

Le modifiche ai fattori sono serializzate per utente. Dopo la prima registrazione, una sessione precedente priva di un fattore forte verificato deve effettuare nuovamente l'accesso prima di modificare MFA o passkey. È possibile completare l'iscrizione di un fattore obbligatorio realmente mancante; la conferma TOTP invalida le altre richieste TOTP di configurazione. La rimozione invalida le richieste di iscrizione ancora aperte e verifica nuovamente la policy effettiva. Nessuna migrazione dello schema. Test di regressione HTTP e PostgreSQL concorrente aggiunti; esito da confermare in CI.


### Revisione pre-stable — LDAP, ricevute e push (04/12/2026)

La sincronizzazione richiede una ricerca LDAP paginata completa, con esito positivo e controllo di paginazione su ogni pagina. Referral, risultati incompleti, DN duplicati e risposte senza controllo bloccano la riconciliazione senza applicare modifiche. I referral automatici sono disabilitati anche durante il bind: nessuna credenziale viene inoltrata a host non configurati. Se la directory restituisce riferimenti ad altri naming context, restringere BaseDN e filtri a un ambito servito dal primario/secondario. Verificare anche la paginazione dei gruppi numerosi su una directory di prova.

Il parser di daticert.xml rifiuta DTD ed entità dichiarate a livello XML indipendentemente dalla codifica, mantenendo il limite di 256 kB; non modifica gli EML originali. La corrispondenza tra ricevuta firmata ed evidenza attesa richiede riferimenti e destinatario non ambigui: valori assenti non sono attestazioni valide. La registrazione push Android rifiuta campi JSON duplicati e strutture malformate prima di contattare il gateway. Nessuna modifica alle dipendenze, alla migrazione o al contratto dei client validi.

Test sintetici aggiunti, risultati CI da verificare; collaudo con directory e provider reali ancora necessario.


## Review pre-stable: invio push

Hardening push pre-stable: Web Push e Android condividono la policy della sessione corrente (inclusi cambio password, policy Ricordami, impersonificazione e ritiro utente). Web Push acquisisce un job limitato alla volta con lock PostgreSQL e ricontrolla autorizzazioni, visibilità e scadenza dopo il commit del claim, rilasciando la transazione prima dell'invio. Un segnale generico già in volo non può essere richiamato. Risposte gateway malformate o interrotte sono trattate come non disponibili/incerte, senza retry. Restano necessari i test con provider reali.


## Review pre-stable concorrenza

Ulteriore review pre-stable della concorrenza: registrazioni Web Push serializzate rispetto alla configurazione centrale e alle altre registrazioni; la sostituzione del binding sessione/chiavi scarta i job pendenti/in tentativo precedenti. LDAP riconcilia soltanto uno snapshot di configurazione e sync ancora corrente sotto lock di riga; una sync più recente o modifica della configurazione invalida i risultati remoti obsoleti. Un errore SMTP o database dopo il commit del tentativo restituisce l'identificatore persistito e un esito incerto, senza reinvio automatico; le evidenze confermate sono conservate, lo stato viene persistito quando il database è disponibile.


## Qualificazione privata precedente alla 1.0.0

Qualificazione privata pre-1.0.0: il sorgente di sviluppo conserva la versione interna 0.8.3. La suite corrente richiede 449 test backend superati, esattamente cinque skip riservati a PostgreSQL; il laboratorio nativo deve recuperare tutti e cinque (tre test lock/concorrenza MFA/passkey e due test applicativi), oltre a migrazioni, gateway, verifiche TLS/CMS/CRL, smoke Compose e scansioni/SBOM delle quattro immagini. Nessuna modifica applicativa, delle dipendenze o dello schema. Questo e un collaudo interno, non una release 1.0.0; la candidata versionata e tutti i gate di pubblicazione, backup/restore, performance, browser e provider reali restano obbligatori.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.

### Correzione del runner di qualificazione privata (05/12/2026)

Qualificazione build privata: consumare integralmente l'output dell'ispezione del builder Docker default prima di accettarne il driver, mantenendo `pipefail` e il rifiuto di un driver inatteso o di un'ispezione fallita. Allineare il test di packaging ai 451 test backend superati e ai cinque skip riservati a PostgreSQL già richiesti; il gate runtime resta invariato. Nessuna modifica applicativa, di schema, dipendenze, UI, release o produzione. Build privata completa, PostgreSQL, performance e accettazione del rilascio ancora pendenti.

### Fixture di qualificazione privata non-root (05/12/2026)

Qualificazione build privata: predisporre solo fixture di test verificate tramite il manifest sorgente nella directory privata del run, con permessi di lettura esclusivamente sulla copia isolata. QA non-root e mount in sola lettura invariati; non modificare i permessi del checkout o delle chiavi private. L'helper di proprietà delle chiavi TLS sintetiche accetta solo il socket rootless esatto del profilo di laboratorio approvato. Nessuna modifica applicativa, delle dipendenze, dello schema, della UI o della produzione; qualificazione runtime completa e pubblicazione ancora bloccate.

### Filesystem temporaneo QA PostgreSQL (05/12/2026)

Qualificazione privata: predisporre una `/tmp` effimera, limitata e non eseguibile nel container QA PostgreSQL delle query, per consentire la cattura dei descrittori di pytest e le fixture di storage sintetiche. Filesystem radice e mount di test in sola lettura, utente non-root, restrizioni delle capability e TLS verificato restano invariati. Nessuna modifica applicativa, di schema, dipendenze, UI, produzione o rilascio. Entrambi i test PostgreSQL per modalità e tutti i gate residui devono ancora superare il collaudo.


Notifiche nuova PEC: email localizzata con mittente/oggetto, preview Android autenticata `GET /api/v1/mobile/notification-previews` (nessun metadato PEC nel gateway). Vedere [Notifiche](notifications.md) e [Mobile](mobile.md); client Android e QA runtime ancora pendenti.


### Grafica delle schede

Aurora è la grafica predefinita delle schede riepilogative e delle caselle PEC: cinque curve statiche riprese dalla geometria Android. In Personalizzazione → Tema personale scegliere Aurora, Bubbles, Nessun tema (grafica precedente) oppure Eclipse, quindi Salva grafica. La scelta personale è indipendente dai colori e dall'aspetto chiaro/scuro/sistema; se l'amministratore impone il tema viene utilizzata Aurora. L'anteprima è isolata. La preferenza non modifica dati PEC, schema o permessi. API autenticata `GET/PUT /api/v1/branding/card-motif` (PUT con `motif`: `aurora`, `bubbles`, `none`, `eclipse`; risposta `motif`, `forced`). Scrittura CSRF, 403 se tema imposto, 422 per valori non validi. Nessun cambiamento al contratto precedente delle palette.


### Ottimizzazione paginazione profonda

Con PostgreSQL e offset da 10.000 senza cursore, il conteggio esatto e la pagina condividono una CTE materializzata delle sole chiavi autorizzate (ID e timestamp). ACL, filtri, ordinamento, conteggio anche oltre l'ultima pagina e limite rimangono invariati. Prime pagine, cursori e SQLite mantengono il percorso precedente. La nuova latenza va verificata sulla candidata con il benchmark canonico da 500.000 PEC; nessuna soglia è stata ridotta.

### Retention e ripristino PEC sul provider (0.8.3, candidata privata)

La migrazione additiva `038_provider_retention` conserva la policy per casella, la generazione e il registro per posizione con UID/UIDVALIDITY, prova EML, stato tentativo e UID ripristinato. La policy iniziale è disattivata. Il worker usa il lock di sessione della casella, riconcilia tentativi incerti esclusivamente in lettura prima di importare, e dopo una sync riuscita tratta al massimo una richiesta/candidata per ciclo. Un APPEND incerto ferma l'importazione della casella; un UID ripristinato è riconosciuto solo tramite prova esatta, senza nuovo messaggio, notifica o regola. Gli archivi esterni non sono coinvolti.

**Prerequisiti e attivazione:** lasciare `PROVIDER_RETENTION_ENABLED=false` finché la candidata non supera tutti i gate di QA. PostgreSQL obbligatorio per scritture IMAP. Predisporre chiave backup indipendente e `BACKUP_ENABLED=true`. Montare uno storage indipendente su API e worker (es. `/recovery/provider-vault`), impostare `PROVIDER_RECOVERY_ROOT` a tale percorso; mount su device distinto dallo storage EML, proprietario UID applicativo, directory 0700 e file marker `.xtrapec-provider-vault` 0600 contenente `XTRAPEC-PROVIDER-VAULT-1` seguito da newline. Un mount distinto non prova da solo indipendenza fisica: proteggere separatamente chiave e vault. Per cancellare occorrono inoltre `BACKUP_RESTORE_ENABLED=true` e un ripristino isolato completo schema 038 verificato nelle 24 ore precedenti, da archivio autentico recente. La vecchia istanza di laboratorio può essere ricreata ma questi controlli restano obbligatori prima di cancellare PEC remote. Non disattivare backup o vault con operazioni incerte o PEC da ripristinare.

In Caselle PEC → Impostazioni → Conservazione PEC sul provider, l'amministratore può selezionare **Cancella PEC dal server**, impostare un intero 0–36500 (0: tutte le PEC già sincronizzate; N: più vecchie di N giorni), esaminare il campione delle prime 25 posizioni e confermare con TOTP/passkey. La policy riguarda anche le future PEC idonee. Dal pannello o dal dettaglio PEC si possono richiedere cancellazioni individuali (policy attiva) o ripristini di posizioni eliminate, con anteprima e nuova verifica forte monouso. Le anteprime scadono dopo cinque minuti, la prova MFA dopo massimo 90 secondi; le richieste sono accodate, non ancora completate. Il registro indica lo stato reale, gli esiti incerti e gli errori. Disattivare annulla solo le cancellazioni non iniziate. Non ripetere operazioni incerte né modificare cursori o journal manualmente.

Prima di STORE/UID EXPUNGE il worker verifica UIDPLUS/IMAP4rev2, identità, UID/UIDVALIDITY, INTERNALDATE, byte esatti BODY.PEEK e copia EML locale autenticata, salva e rilegge una capsula AES-256-GCM .xpr, registra il tentativo prima dell'I/O e ri-verifica permessi/configurazione. Mai EXPUNGE globale/CLOSE o cancellazione locale. Il ripristino usa APPEND (non SMTP), quota fresca di tutti i root STORAGE/MESSAGE applicabili, margine prudenziale, assenza di copia identica, APPENDUID e rilettura. La quota è una stima, non una prenotazione; incompatibilità, esito ambiguo o quota insufficiente bloccano l'operazione. Le posizioni ripristinate non sono ricancellate automaticamente.

Il backup logico include policy e registro nelle categorie caselle e messaggi; i backup precedenti sono gestiti dal decoder compatibile. Le capsule .xpr non fanno parte del backup logico. In un clone le policy sono disattivate, i lavori non tentati annullati, i tentativi irrisolti conservati come incerti, sessioni invalidate e caselle disabilitate. Rollback con backup coerente e riconciliazione remota, mai downgrade automatico.

**Qualifica privata:** 119 test sintetici protocollo, recupero, journal, selector e runtime rieseguiti PASS. Le nuove regressioni HTTP/worker e PostgreSQL con due DB separati e TLS, full restore, lock e FK sono da eseguire sull'OMEN. Gate atteso: 580 PASS SQLite + sei skip esclusivamente PG (tutti recuperati sui test PG dedicati), senza derogare agli altri gate. QA visivo e test provider autorizzato ancora pendenti; nessuna pubblicazione o attivazione reale autorizzata. Riferimenti: https://www.rfc-editor.org/rfc/rfc4315.html e https://www.rfc-editor.org/rfc/rfc9208.html.
