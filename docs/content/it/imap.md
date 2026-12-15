# Cartelle IMAP e archivio

## Importazione iniziale

Prima di attivare il worker, scegli lo stato dei messaggi storici: tutti gestiti, gestiti fino a una data (inclusiva), oppure nessuno gestito. La scelta non si riapplica alle PEC nuove. La prima sincronizzazione usa UIDVALIDITY e confine UID del provider, non l'header Date del mittente. Un riavvio riprende dal cursore salvato. Stato gestita è interno, non modifica IMAP Seen. Vedi [configurazione casella](mailboxes.md).

## Cartelle e archivio

Usa il rilevamento LIST, verifica nomi completi e mappature, quindi salva. Prova su una casella senza dati sensibili. L'archivio esterno è una seconda connessione; verifica credenziali, TLS e che non punti alla stessa sorgente già importata. Non cambiare identificativo della cartella già indicizzata senza procedura di migrazione. Verifica UID, conteggi e un EML campione dopo il primo ciclo.

## Configurazione casella e cartelle
Alla creazione di una PEC, nella sezione **Cartelle IMAP**, con host/porta/protezione TLS/username/password disponibili, il tasto **Rileva cartelle** esegue `LIST` in sola lettura. Per ciascuna cartella scegliere *Posta in arrivo principale*, *Posta inviata*, *Posta in arrivo con etichetta*, *Non sincronizzare*. È possibile creare un'etichetta personale della casella con il nome della cartella remota; le etichette non sostituiscono gli EML. Dopo la prima importazione non si cambia la cartella primaria in autonomia, per proteggere il cursore INBOX: la riconfigurazione richiede migrazione assistita.

La cartella Sent è sempre posta inviata: nessuno stato `gestita/non gestita`, nessuna assegnazione agli operatori come posta inbound. Lo storico importato non ha un autore noto. Solo gli invii effettuati dall'app conservano l'utente realmente autenticato che ha inviato. La direzione e gli identificativi originali sono conservati; non cambiare mai UIDVALIDITY alla cieca.

## Archivio PEC separato dal provider
L'**Archivio PEC esterno** non è una cartella IMAP del server principale: è un accesso **separato**, al massimo uno per casella principale, con hostname, TLS/porta (tipicamente IMAPS 993), username, password e cartelle selezionate. Non c'è SMTP nell'archivio. La password è cifrata a riposo e nascosta nelle risposte API. Ogni cartella dell'archivio usa namespace UID, snapshot e percorso EML dedicati. Non attivare fino a selezione delle cartelle e test di credenziali validi. La modifica dell'identità IMAP con dati storici è bloccata in sicurezza per evitare di interpretare UID di account diversi come identici.

Le precedenti cartelle denominate “Archivio” sono conservate e rimangono *sottocartelle IMAP della PEC principale*; per collegare un archivio esterno serve creare la configurazione separata. Non viene spostata, cancellata o rietichettata automaticamente posta preesistente.

## Occupazione e QUOTA
Dopo una richiesta quota, l'API interroga `GETQUOTAROOT`/`QUOTA` e, se necessario, `GETQUOTA` su root segnalate dal server. Se il provider non restituisce un valore valido, compare “Quota non disponibile via IMAP”. Un altro client potrebbe ottenere il dato da un endpoint proprietario non ancora integrato; **nessuna percentuale è inventata**. Il valore effettivo va confermato su `@pec.it` con un account di prova e un confronto con il provider.

## Parametri — FolderMappingIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `remote_name` | `str` | `Obbligatorio` | `min_length=1, max_length=250` | Nome cartella IMAP esatto, non aggiungere spazi o newline. |
| `kind` | `Literal['sent', 'inbound']` | `Obbligatorio` | — | Tipo di cartella/risorsa ammesso dal modello; scegliere in base al contesto. |
| `create_label` | `bool` | `True` | — | Crea etichetta associata al mapping. |

## Parametri — FolderIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `kind` | `Literal['sent', 'inbound', 'archive']` | `Obbligatorio` | — | Tipo di cartella/risorsa ammesso dal modello; scegliere in base al contesto. |
| `enabled` | `bool` | `True` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `'none'` | — | Stato iniziale storico: all = gestita, until_date = gestita fino a data, none = non pre-marcata. Non elimina mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Data inclusiva richiesta solo per until_date, confrontata con INTERNALDATE. |

## Parametri — FolderToggle

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |

## Parametri — ImapDiscoveryIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `imap_host` | `str` | `Obbligatorio` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_password` | `str` | `Obbligatorio` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |

## Parametri — MailboxArchiveIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `folder_mappings` | `list[FolderMappingIn]` | `factory: list` | `max_length=200` | Cartelle aggiuntive non duplicate con tipo e mapping. |

## Parametri — MailboxArchiveUpdate

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool \| None` | `None` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |

## Pianificare lo storico e riconciliare le cartelle

Prima di abilitare worker, rileva cartelle dal provider e scegli primaria, Sent e cartelle aggiuntive secondo i dati che vuoi acquisire. Non presumere che Sent abbia lo stesso nome su ogni gestore. Evita di mappare due volte la stessa cartella. La decisione sullo stato storico influenza la coda di lavoro: se vuoi distinguere messaggi già trattati prima dell'installazione, scegli il criterio storico previsto prima del primo sync; usa date coerenti con INTERNALDATE e verifica con campione al confine. Non usare la marcatura massiva di tutto l'archivio come correzione rapida di una mappatura sbagliata. Dopo ogni nuova cartella verifica numero acquisito, campioni EML, direzione, duplicati e ricevute. Se il provider cambia UIDVALIDITY o cartella, non cancellare cursori manualmente; acquisisci evidenza e applica una procedura di riconciliazione. Un archivio separato richiede pianificazione capacità e protezione del mount; non cancellare originali provider per ridurre quota senza processo autorizzato.

### Retention e ripristino PEC sul provider (1.0.0, candidata privata)

La migrazione additiva `038_provider_retention` conserva la policy per casella, la generazione e il registro per posizione con UID/UIDVALIDITY, prova EML, stato tentativo e UID ripristinato. La policy iniziale è disattivata. Il worker usa il lock di sessione della casella, riconcilia tentativi incerti esclusivamente in lettura prima di importare, e dopo una sync riuscita tratta al massimo una richiesta/candidata per ciclo. Un APPEND incerto ferma l'importazione della casella; un UID ripristinato è riconosciuto solo tramite prova esatta, senza nuovo messaggio, notifica o regola. Gli archivi esterni non sono coinvolti.

**Prerequisiti e attivazione:** lasciare `PROVIDER_RETENTION_ENABLED=false` finché la candidata non supera tutti i gate di QA. PostgreSQL obbligatorio per scritture IMAP. Predisporre chiave backup indipendente e `BACKUP_ENABLED=true`. Montare uno storage indipendente su API e worker (es. `/recovery/provider-vault`), impostare `PROVIDER_RECOVERY_ROOT` a tale percorso; mount su device distinto dallo storage EML, proprietario UID applicativo, directory 0700 e file marker `.xtrapec-provider-vault` 0600 contenente `XTRAPEC-PROVIDER-VAULT-1` seguito da newline. Un mount distinto non prova da solo indipendenza fisica: proteggere separatamente chiave e vault. Per cancellare occorrono inoltre `BACKUP_RESTORE_ENABLED=true` e un ripristino isolato completo schema 038 verificato nelle 24 ore precedenti, da archivio autentico recente. La vecchia istanza di laboratorio può essere ricreata ma questi controlli restano obbligatori prima di cancellare PEC remote. Non disattivare backup o vault con operazioni incerte o PEC da ripristinare.

In Caselle PEC → Impostazioni → Conservazione PEC sul provider, l'amministratore può selezionare **Cancella PEC dal server**, impostare un intero 0–36500 (0: tutte le PEC già sincronizzate; N: più vecchie di N giorni), esaminare il campione delle prime 25 posizioni e confermare con TOTP/passkey. La policy riguarda anche le future PEC idonee. Dal pannello o dal dettaglio PEC si possono richiedere cancellazioni individuali (policy attiva) o ripristini di posizioni eliminate, con anteprima e nuova verifica forte monouso. Le anteprime scadono dopo cinque minuti, la prova MFA dopo massimo 90 secondi; le richieste sono accodate, non ancora completate. Il registro indica lo stato reale, gli esiti incerti e gli errori. Disattivare annulla solo le cancellazioni non iniziate. Non ripetere operazioni incerte né modificare cursori o journal manualmente.

Prima di STORE/UID EXPUNGE il worker verifica UIDPLUS/IMAP4rev2, identità, UID/UIDVALIDITY, INTERNALDATE, byte esatti BODY.PEEK e copia EML locale autenticata, salva e rilegge una capsula AES-256-GCM .xpr, registra il tentativo prima dell'I/O e ri-verifica permessi/configurazione. Mai EXPUNGE globale/CLOSE o cancellazione locale. Il ripristino usa APPEND (non SMTP), quota fresca di tutti i root STORAGE/MESSAGE applicabili, margine prudenziale, assenza di copia identica, APPENDUID e rilettura. La quota è una stima, non una prenotazione; incompatibilità, esito ambiguo o quota insufficiente bloccano l'operazione. Le posizioni ripristinate non sono ricancellate automaticamente.

Il backup logico include policy e registro nelle categorie caselle e messaggi; i backup precedenti sono gestiti dal decoder compatibile. Le capsule .xpr non fanno parte del backup logico. In un clone le policy sono disattivate, i lavori non tentati annullati, i tentativi irrisolti conservati come incerti, sessioni invalidate e caselle disabilitate. Rollback con backup coerente e riconciliazione remota, mai downgrade automatico.

**Qualifica privata 1.0.0:** Correzione interoperabilità IMAP: dopo il login sono ammesse al massimo otto risposte CAPABILITY complete, tutte byte per byte identiche; risposte discordanti o malformate bloccano l'operazione. Solo il flag transitorio `\Recent`, gestito dal server, è escluso dal confronto delle prove. UID, UIDVALIDITY, data, dimensione, byte EML, flag persistenti, quota, vault e ripristino completo recente restano vincolanti. Le prove diagnostiche su Aruba e PosteCert hanno completato cancellazione e ripristino del solo EML sintetico in cartelle nuove; non costituiscono accettazione del worker o della candidata modificata. Due nuove regressioni portano il gate backend atteso a 582 PASS e sei skip esclusivamente PostgreSQL da recuperare nel laboratorio TLS. Il verificatore offline accetta anche il suffisso temporale pytest in formato ore:minuti:secondi senza cambiare conteggi o requisiti. Nessuna modifica a schema, dipendenze, API o GUI; la retention resta disattivata per default e la pubblicazione bloccata.

Riferimenti: https://www.rfc-editor.org/rfc/rfc4315.html, https://www.rfc-editor.org/rfc/rfc9208.html, https://www.rfc-editor.org/rfc/rfc3501.html.
