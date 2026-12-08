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


### Preparazione sicurezza retention IMAP (issue #7, non attiva)

Il nucleo privato verifica UIDVALIDITY, UID, data del provider, dimensione e byte identici all'EML locale; non usa mai EXPUNGE globale o CLOSE. Richiede UIDPLUS o IMAP4rev2 e un callback obbligatorio per registrare durevolmente il tentativo e la copia di recupero prima di STORE/APPEND. Il ripristino di un'origine rimossa verifica tutti i quota root riportati e STORAGE/MESSAGE applicabili, margine prudenziale, assenza di copie byte-identiche e conferma APPENDUID con rilettura; nessuna ripetizione automatica dopo esito ambiguo. STORAGE è una stima, non una prenotazione (RFC 9208); eventuali risposte non supportate bloccano l'operazione. Le capsule sperimentali `.xpr` conservano EML originale e metadati autenticati AES-256-GCM su directory separata sotto la radice backup; scrittura esclusiva, fsync e rilettura completa, nessuna pulizia automatica. La separazione dei percorsi non prova indipendenza fisica dei dispositivi: il piano DR deve proteggere anche le capsule e la chiave di recupero indipendente. Nessun collegamento a worker/API/UI e nessun nuovo schema in questa fase; non è possibile attivare queste operazioni. Prima dell'attivazione servono registro persistente, isolamento, backup/DR, migrazione, configurazione per casella, controlli di autorizzazione, riconciliazione dei tentativi e UID ripristinati, test provider e PostgreSQL, QA visivo e nuova candidata. Nessun cambiamento runtime. Riferimenti: https://www.rfc-editor.org/rfc/rfc4315.html e https://www.rfc-editor.org/rfc/rfc9208.html.


### Registro retention IMAP (issue #7, candidata privata)

Migrazione additiva `038_provider_retention` da `037_mobile_push`: policy assente/disattivata per le caselle esistenti, generazione della configurazione, registro per posizione con UID/UIDVALIDITY, prova EML, stato tentativo e UID ripristinato. La prova e il tentativo sono impegnati nel DB prima della scrittura IMAP; esiti ambigui si riconciliano esclusivamente in lettura. Il backup logico include policy e registro nelle categorie caselle e messaggi; gli archivi precedenti rimangono leggibili secondo il nuovo decoder, con regressione integrata ancora da eseguire. In un clone ripristinato le policy sono disattivate, i lavori non tentati annullati, gli esiti tentati non confermati restano incerti, le sessioni non riutilizzabili. Conservare separatamente il vault cifrato `.xpr` e la chiave di recupero su storage e backup indipendenti; il solo archivio logico non include il vault. Rollback mediante backup coerente e riconciliazione dello stato remoto, non downgrade automatico. Orchestrazione verificata con DB SQLite e IMAP sintetici; integrazione runtime, API, UI, PostgreSQL e QA provider ancora pendenti. Nessuna cancellazione attivabile.

**08/12/2026 — Protezione anti-reimportazione (privata, non ancora qualificata).** La sincronizzazione in sola lettura di INBOX e cartelle aggiuntive consulta il journal prima di creare messaggi. Un UID ripristinato viene riconosciuto solo con identità, cartella, UIDVALIDITY, dimensione, hash, EML locale decifrato e rilettura IMAP esatta; nessuna nuova PEC, regola o notifica. Dopo APPEND tentato/incerto il cursore si ferma prima dei possibili nuovi UID finché la riconciliazione non è conclusa; non si applica al conto archivio esterno. Undici scenari isolati SQLite superati sul selettore; suite integrata e PostgreSQL non eseguiti. La cancellazione/ripristino dal worker, API, UI e DR restano da integrare/qualificare; operazioni distruttive ancora non attivabili. Il nuovo gate atteso è 542 PASS più cinque skip esclusivamente PostgreSQL, da recuperare come prima.
