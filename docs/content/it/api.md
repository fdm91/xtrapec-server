# API e token

**XtraPEC 1.0.0:** le notifiche push native Android sono indisponibili. Non installare né configurare un gateway; non viene effettuata alcuna richiesta al relay centrale. La configurazione opzionale self-hosted è pianificata per la 1.1.0. Web Push del browser, notifiche interne, email e passkey non dipendono da questo canale. I riferimenti al contract 2 e alle candidate 0.8.3 qui sotto sono storici, non istruzioni di attivazione per la 1.0.0.

## Integrare senza concedere privilegi eccessivi

Dalla gestione token amministrativa crea una credenziale dedicata per integrazione, limita scope e caselle, imposta scadenza se prevista e conserva il valore in secret manager. Non inserire token in URL, log o script pubblici. Consulta il [riferimento endpoint](endpoints.md) e lo schema OpenAPI dell'istanza se esposto/autorizzato. Non dedurre che una rotta UI accetti token. In questa versione il perimetro dei bearer token è ristretto secondo le policy effettive del backend; non usare scope storici per scritture. Verifica sempre un test positivo e un accesso negato su casella estranea. Gestisci 401/403/404 e paginazione; per 429/5xx applica backoff senza ripetere alla cieca richieste non idempotenti. Revoca il token al termine del progetto.


## Riferimento per versione
L'istanza espone `GET /api/health`, documentazione OpenAPI `/api/docs` e schema `/api/openapi.json`, da consultare sull'istanza della versione scelta. Le route sono sotto `/api/v1`. L'inventario sorgente [endpoint](endpoints.md) non sostituisce lo schema OpenAPI runtime, né garantisce accessibilità anonima. Non inviare token o cookie reali nei log. Per le API di sessione valgono autenticazione, CSRF sulle mutazioni e ACL; non riutilizzare cookie browser come integrazione.

## Token esterni (aziendale)
In Amministrazione > Integrazioni creare token limitato per casella e scopo, conservare il valore una sola volta in secret manager, revocarlo quando non serve. `Authorization: Bearer <TOKEN>` solo su HTTPS. Dalla 0.6.0 i token **non possono leggere o scaricare contenuti PEC** anche se esistono route storiche per dettaglio/EML/allegati. Le operazioni esterne supportate devono essere provate con un token minimo e account/casella di prova; le mutazioni restituiscono esiti/metadati minimi e non elevano ACL. Scope `read` e `download` negati (403), anche per le liste etichette e regole che richiedono `read`. La lista caselle attive autorizzate è disponibile come metadato. Scope `send`: nuova PEC, non risposta o inoltro; scope `manage`: operazioni di gestione previste dal backend. Il token resta valido solo se il creatore è un admin attivo, non sospeso e senza cambio password pendente. Scadenza predefinita 90 giorni, configurabile da 1 a 365. In modalità privata integrazioni token disabilitate.

```bash
# Sostituire con host e token di laboratorio, non salvare il valore reale nel comando
curl -fsS -H "Authorization: Bearer $XTRAPEC_TOKEN"   https://pec.example.invalid/api/v1/external/mailboxes
```

Gestire errori 401/403, validazioni 422, conflitti 409, paginazione e limiti. Non riprovare alla cieca invii o azioni non idempotenti. Risolvere errori con accessi minimi, non creando token admin indiscriminati. In caso di cambio schema aggiornare client e test contratto prima di deploy.

## Parametri — TokenIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `label` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome riconoscibile del token/fattore, non il valore segreto. |
| `mailbox_ids` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=100` | Elenco caselle autorizzate/associabili, verificare perimetro. |
| `scopes` | `list[Literal['read', 'download', 'send', 'manage']]` | `Obbligatorio` | `min_length=1, max_length=4` | Scope token richiesti; controllare limiti endpoint effettivamente supportati. |
| `expires_in_days` | `int` | `90` | `ge=1, le=365` | Validità token in giorni; preferire durata minima e revocare quando non serve. |

## Riferimenti operativi

[Modelli delle richieste API](api-models.md) · [Indice campi e controlli amministrativi](parameter-index.md)

## Integrare per gradi e verificare il contratto

Definisci un caso d'uso, la modalità Business e le caselle effettivamente necessarie. Verifica nel [riferimento endpoint](endpoints.md) quale route supporta il tipo di autenticazione previsto. Non confondere API della GUI con API esterne a token: un token amministrativo non rappresenta una sessione browser e non abilita automaticamente lettura/download PEC. Crea token di test con minimo scope, salva il segreto una sola volta in un vault e non inserirlo nei log o nell'URL. Prova prima una richiesta di lettura consentita usando il client autorizzato e verifica codice/risposta; poi una casella fuori scope e una route non consentita, entrambe devono essere rifiutate. Se la funzione desiderata non è disponibile tramite contratto esterno, non automatizzare con credenziali o cookie dell'admin. Documenta versione, endpoint, payload minimo, gestione errori, timeout e revoca. Non ripetere una richiesta mutante di invio a fronte di timeout; riconcilia esito. Revoca token di prova al termine e verifica diniego; ruota i token compromessi e controlla audit.

## Campi di risposta e report in 0.8.2 REV2

`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` restituiscono `can_reject_assignment` per le condizioni dell’identità effettiva e possono includere `assignment_rejection` con `actor` (stringa/null) e `reason` (stringa 1–1000 caratteri). Il secondo campo è omesso se la PEC non è idonea o il richiedente non è curatore autorizzato. Non interpretare l’assenza come prova che non esistano rifiuti storici. La route `POST /api/v1/messages/{message_id}/reject-assignment` esistente usa sessione, CSRF e ACL: non è una capacità del token esterno.

`GET /api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it` (oppure `en`) restituisce XLSX al proprietario autorizzato di un job confermato e terminale. 409 se non disponibile, non creare un report fittizio; permessi revocati impediscono l’accesso. Nuovi campi di stato: `total` (intero/null legacy), `confirmed_at` (timestamp/null), `failed_count` (intero), `error_code` (stringa/null), `report_available` (booleano). Vedere [esecuzioni storiche](rule-executions.md) e [rifiuto](assignment-rejection.md).


## Push Android nella 1.0.0

`GET /api/v1/mobile/capabilities` mantiene `push: false` e il campo di compatibilità `push_contract: 2`; `GET /api/v1/mobile/push-status` autenticato restituisce `{"contract":2,"push":false}`. Le registrazioni valide sono rifiutate con HTTP 503; autenticazione, CSRF e validazione restano obbligatorie. Le anteprime push autorizzate restituiscono `{"items":[]}` e non vengono accodati nuovi job Android. Il worker sopprime i job pendenti preesistenti non scaduti senza decifrare grant o contattare il gateway. La disiscrizione locale resta disponibile. Nessuna modifica allo schema o a Web Push, email, passkey e notifiche interne.

## Android 0.8.3

Nuove route /api/v1/mobile/capabilities, /push-status, PUT/DELETE /devices/current. Discovery locale legacy false e push_contract 2; sessione autentica, CSRF sulle mutazioni, grant e binding opachi verificati dal gateway. Nessun raw FCM token, impersonificazione o API di invio arbitrario. Contratto completo, formati ed errori in [note 0.8.3](release-notes.md).

## Discovery passkey Android (0.8.3 candidata)

`GET /api/v1/mobile/capabilities` pubblico e no-store: contract 1, push=false, push_contract=2 invariati. Passkey=false senza associazione valida; se attiva, passkey=true e campi aggiuntivi passkey_package e passkey_fingerprint (impronta pubblica SHA-256 con due punti). `GET /.well-known/assetlinks.json` restituisce array DAL JSON con relazione get_login_creds e una sola identità, oppure 404. Host di discovery deve coincidere con RP configurato; nessun header client autorizza una firma. Gli endpoint esistenti register/login options e verify accettano l'origin web o l'esatto origin Android derivato dal certificato configurato; tutte le altre verifiche WebAuthn e policy restano invariate. Nessuna nuova sessione o grant dalla discovery. Vedere [Mobile](mobile.md).

## Gestione PEC in modalità Personal (sviluppo 1.0.0)

`PATCH /api/v1/messages/{id}/state` con `{"state":"managed"}` e `POST /api/v1/messages/batch/actions` con `{"message_ids":["id"],"action":"managed"}` sono validi in modalità `private` senza `note` e `confirmed`. In Enterprise e nelle modalità non determinate il server continua a richiedere `confirmed:true` e `note` non vuota per `managed` (422). La verifica della modalità persistita avviene lato server; non è un'opzione inviata dal client. Tutte le ACL, CSRF, atomicità batch, esclusione ricevute e posta inviata restano in vigore. In Personal `state=unassigned` e rifiuto assegnazione sono negati; la lista dei gruppi disponibili per una bozza è vuota e la condivisione a gruppi è vietata. `manage-after-reply` resta compatibile ma non è invocato automaticamente dal frontend Personal.

### Affidabilità IMAP e invio SMTP

- Un FETCH incompleto, ambiguo o con dimensione EML diversa da RFC822.SIZE non avanza il cursore IMAP; l'importazione riprende dallo stesso UID. Un UID mancante viene saltato solo dopo una ricerca esatta che ne conferma l'assenza. Vale anche per cartelle aggiuntive e archivio.
- La risposta di invio include `smtp_refused_count`, numero di destinatari rifiutati dal server SMTP; non rappresenta una ricevuta PEC. L'interfaccia distingue l'invio parziale dal completo e invita a verificare gli esiti prima di ritentare, senza reinvii automatici.

### Concorrenza bozze

Modifica, eliminazione, allegati e invio serializzano le operazioni sulla riga della bozza dopo il controllo del blocco risposta. Una revisione cambiata durante la richiesta restituisce HTTP 409 senza invio SMTP; ricaricare la bozza. Aggiunta e rimozione allegati aggiornano la revisione. Un errore dopo la prenotazione dell'invio mantiene l'esito prudenziale `uncertain`, senza ritentare automaticamente.


### Prestazioni query — qualificazione privata di sviluppo (05/12/2026)

Lista PEC, riepilogo caselle e statistiche disattivano il JIT PostgreSQL soltanto nella transazione corrente. La pagina ordinata seleziona prima le chiavi ID/data autorizzate e poi carica i messaggi nella stessa istruzione SQL; conteggio esatto, filtri, cursore/offset e ACL restano invariati. Le statistiche PostgreSQL calcolano gli aggregati giornalieri e per casella con grouping sets; SQLite mantiene le aggregazioni separate. Nessuna impostazione globale del database, dipendenza, migrazione, endpoint, stringa GUI o modifica ai permessi. I due casi di regressione per modalità devono superare SQLite e PostgreSQL isolato con TLS verificato. Ripetere il benchmark con 500.000 messaggi e gli stessi criteri di correttezza e p95; accettazione delle prestazioni non ancora attestata. Nessuna pubblicazione o installazione in produzione approvata.


Notifiche nuova PEC: email localizzata con mittente/oggetto, preview Android autenticata `GET /api/v1/mobile/notification-previews` (nessun metadato PEC nel gateway). Vedere [Notifiche](notifications.md) e [Mobile](mobile.md); client Android e QA runtime ancora pendenti.


### Grafica delle schede

Aurora è la grafica predefinita delle schede riepilogative e delle caselle PEC: cinque curve statiche riprese dalla geometria Android. In Personalizzazione → Tema personale scegliere Aurora, Bubbles, Nessun tema (grafica precedente) oppure Eclipse, quindi Salva grafica. La scelta personale è indipendente dai colori e dall'aspetto chiaro/scuro/sistema; se l'amministratore impone il tema viene utilizzata Aurora. L'anteprima è isolata. La preferenza non modifica dati PEC, schema o permessi. API autenticata `GET/PUT /api/v1/branding/card-motif` (PUT con `motif`: `aurora`, `bubbles`, `none`, `eclipse`; risposta `motif`, `forced`). Scrittura CSRF, 403 se tema imposto, 422 per valori non validi. Nessun cambiamento al contratto precedente delle palette.


### Ottimizzazione paginazione profonda

Con PostgreSQL e offset da 10.000 senza cursore, il conteggio esatto e la pagina condividono una CTE materializzata delle sole chiavi autorizzate (ID e timestamp). ACL, filtri, ordinamento, conteggio anche oltre l'ultima pagina e limite rimangono invariati. Prime pagine, cursori e SQLite mantengono il percorso precedente. La nuova latenza va verificata sulla candidata con il benchmark canonico da 500.000 PEC; nessuna soglia è stata ridotta.

## API amministrative retention provider (candidata privata 0.8.3)

Base `/api/v1/mailboxes/{box_id}/provider-retention`. Tutte le rotte richiedono admin con autenticazione forte; POST richiede CSRF. GET restituisce policy/generazione, blocchi recupero, candidate potenziali e journal; `message_id`, `offset`, `limit` opzionali. POST `/preview` con `action` (`provider-policy`, `provider-delete`, `provider-restore`) e `generation` corrente; policy richiede `enabled` booleano e `days` intero 0–36500; delete richiede `message_id`, `source_key`, `validity`, `uid`; restore richiede `entry_id`. L'anteprima restituisce `target_id` opaco, valido cinque minuti, e campione/posizione. POST `/begin` con `action,target_id`; `/verify` con gli stessi campi più `challenge_token,method,code` (TOTP) oppure `credential` (passkey); `/confirm` con `action,target_id` e header `X-XtraPEC-Admin-Proof` monouso. Nessun token va salvato o loggato. 409 su revisione, identità, lock o recupero non validi, 403 su autorizzazione/prova. La conferma registra la policy o accoda il lavoro, non indica successo remoto; leggere GET. Nessuna mutazione IMAP nelle rotte HTTP; ulteriori verifiche runtime in [IMAP](imap.md).
