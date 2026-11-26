# Invii massivi personalizzati

## Preparazione di una campagna

L'amministratore abilita la funzione e concede il diritto campagne per casella. L'operatore sceglie la PEC mittente, carica CSV/Excel o incolla destinatari secondo il formato supportato; ogni riga deve identificare un destinatario valido. Usa le colonne per i placeholder secondo il formato suggerito dall'interfaccia, esegui anteprima e verifica che nessuna variabile resti mancante. Prova prima con pochi destinatari consenzienti. Ogni destinatario riceve una PEC distinta, non un unico invio CC/CCN. Controlla numero destinatari, eventuali duplicati, oggetto, corpo e allegati prima di confermare. Monitora coda e singoli esiti; annullare/fermare una coda non ritira messaggi già consegnati. Non reinviare esiti incerti senza riconciliazione.


## Campagne (solo aziendale)
Se il ruolo consente invii massivi, aprire la sezione campagne e selezionare una casella autorizzata. Importare CSV, Excel o elenco multilinea; validare email, duplicati, colonne e placeholder. Ogni destinatario riceve **una PEC distinta**; non mettere l'intera lista in TO/CC/CCN. Preparare oggetto, corpo e allegati comuni o per destinatario. Visualizzare l'anteprima e correggere i dati mancanti prima della conferma. Pianificazione richiede data/ora/fuso; non attivare finché il campione è validato. Monitorare coda, per-destinatario, ricevute e fallimenti. Esiti SMTP incerti richiedono riconciliazione, non replay automatico.

## Firme e composizione
Admin: Permessi composizione; manager: Firme di casella. Creare firma e scegliere disponibilità a tutti o utenti/gruppi. Imporre firma se necessario: utente > gruppo > tutti; conflitti gruppi bloccano. La firma imposta è rivalidata al send e prevale sul default personale. Variabili `${first_name}`, `${last_name}`, `${username}`, `${email}`, `${phone}`, `${mobile}`, `${fiscal_code}`, `${birth_date}`, `${address}`, `${custom.<nome>}` e alias IT: dati mancanti vuoti, sintassi ignota rifiutata, escape HTML. Non inserire segreti nei campi custom: il testo renderizzato viene inviato. Gestire CCN separatamente; un divieto applicabile prevale. Testare rendering e MIME con account autorizzati.


## Abilitazione e autorizzazioni
Il modulo **Invii massivi** è *disabilitato di default* (`bulk_settings.enabled=false`). L'amministratore può abilitarlo dall'interfaccia e impostare l'intervallo minimo tra due PEC (10–3600 secondi, default 30). L'operatore non amministratore deve possedere il permesso di **invio** e il diritto dedicato **Invii massivi** sulla casella mittente; il backend ricontrolla il permesso all'avvio e prima di ogni invio. Disabilitare l'opzione globale ferma nuovi tentativi senza cancellare i dati della campagna.

## Preparazione e personalizzazione
- Formati: CSV UTF-8 (con BOM) o Windows-1252, XLSX senza formule e testo multilinea (una PEC per riga). Il server valida gli input e rifiuta indirizzi duplicati.
- CSV/XLSX: prima riga con intestazioni univoche, inclusa `email`, `pec` o `destinatario`. Fino a 40 colonne, 2 MiB di file e **2.000 destinatari** per campagna; massimo 20 MiB di testo personalizzato complessivo.
- Esempio CSV:

```csv
email;Nome;Pratica
mario@example.invalid;Mario;ABC-123
anna@example.invalid;Anna;ABC-124
```

- Oggetto: `Comunicazione pratica {{Pratica}}`; corpo: `Gentile {{Nome}}, in allegato...`. Ogni placeholder deve avere una colonna esistente e un valore non vuoto per **ogni** destinatario.
- Prima eseguire **Verifica e anteprima**: sono mostrati numero di destinatari, colonne, placeholder e cinque messaggi campione. **Salva bozza** non invia PEC.
- Il pulsante **Avvia campagna** richiede conferma esplicita; pausa/ripresa e annullamento agiscono solo sugli invii non ancora avviati.

## Coda, stati e ricevute
Il worker unico elabora al massimo un destinatario per passaggio. Prima di aprire la connessione SMTP registra un tentativo persistente e conserva il messaggio originale in EML. Ogni riga produce una PEC distinta con `Message-ID` autonomo, senza CC/CCN collettivi. Gli stati dei destinatari includono `pending`, `sending`, `submitted`, `partial`, `unknown`, `error`, `cancelled`; i messaggi `submitted` possono successivamente ottenere ricevute di accettazione/consegna tramite la correlazione PEC preesistente. Il report CSV espone lo stato per singolo destinatario, l'ID messaggio e l'eventuale esito ricevute.

**Regola anti-duplicazione:** in caso di crash, timeout o risposta SMTP incerta, il tentativo passa a `unknown` e **non viene ritentato automaticamente**. Prima di un eventuale nuovo invio manuale verificare presso il provider se il messaggio è stato accettato. Il limite dei tentativi è deliberatamente conservativo.

## Privacy, sicurezza e vincoli
I dati delle colonne e i messaggi personalizzati sono conservati nel database, accessibili solo a operatori con i diritti di invio massivo sulla casella; non caricare file contenenti password, chiavi o dati non necessari. I file XLSX con formule sono rifiutati. Il report CSV neutralizza celle potenzialmente interpretate come formule da Excel. Il modulo non effettua verifica crittografica delle ricevute e non sostituisce la conservazione a norma.




## Allegati, pianificazione e limiti reali

Il payload attuale supporta fino a 100 allegati, associati a tutti i destinatari o a uno specifico `recipient_email`. Verifica limiti applicativi e proxy, non soltanto numero file. Il file sorgente resta massimo 2 MiB, 40 colonne, 2000 destinatari; il testo espanso massimo 20 MiB. La pianificazione richiede timestamp futuro con fuso orario. Una campagna in bozza non invia; l'avvio confermato può essere immediato o schedulato. La pausa non interrompe un tentativo SMTP già iniziato; controlla il report per riga. Il permesso Gestione da solo non abilita Invii massivi. Il diritto `can_bulk_send` e il diritto di invio sono richiesti per operatori non admin, anche quando l'utente ha ruolo PEC Manager. In modalità privata la funzione non è disponibile.

## Parametri — PrepareIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `name` | `str` | `'Campagna PEC'` | `min_length=1, max_length=140` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `source_format` | `Literal['csv', 'xlsx', 'text']` | `Obbligatorio` | — | Formato campagna csv/xlsx/text, usa parser e anteprima. |
| `content` | `str` | `''` | `max_length=2500000` | Testo destinatari/csv; non caricare elenchi reali in ambienti demo. |
| `source_base64` | `str` | `''` | `max_length=3000000` | File sorgente codificato, dimensione limitata; validare righe. |
| `subject_template` | `str` | `Obbligatorio` | `min_length=1, max_length=998` | Oggetto campagna con placeholder definiti dalle colonne. |
| `body_template` | `str` | `Obbligatorio` | `min_length=1, max_length=200000` | Corpo campagna con placeholder; verificare ogni valore richiesto. |
| `attachments` | `list[CampaignAttachmentIn]` | `factory: list` | `max_length=100` | Allegati; controllare dimensione, MIME, autorizzazione e destinatari. |

## Parametri — ConfirmIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `confirmed` | `bool` | `Obbligatorio` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |
| `scheduled_at` | `datetime \| None` | `None` | — | Data/ora pianificazione se supportata dal flusso, verifica timezone; non prova invio. |

## Tutorial: creare, validare e spedire una campagna

Destinatari: operatori aziendali con invio e diritto Invii massivi sulla casella, modulo abilitato globalmente. Il tutorial usa indirizzi non instradabili; per il collaudo sostituirli esclusivamente con caselle PEC di prova autorizzate e controllate. La procedura seguente si ferma alla bozza finché il test non è approvato.

### 1. Preparare l'elenco

Scegli il formato in base alla provenienza dei dati:

| Formato | Preparazione | Quando conviene |
|---|---|---|
| CSV | Prima riga intestazioni, una riga per destinatario; separatore coerente | Dati esportati da gestionale con campi personalizzati |
| XLSX | Prima riga intestazioni; valori, non formule; usa il foglio previsto dal parser | Elenco da un foglio di lavoro controllato |
| Testo | Un indirizzo per riga | Comunicazione uguale per tutti, senza colonne personalizzate |

Esempio CSV sintetico con delimitatore `;`:

```csv
email;Nome;Pratica;Scadenza
ufficio-a@example.invalid;Ufficio A;P-104;30/11/2026
ufficio-b@example.invalid;Ufficio B;P-105;02/12/2026
```

Rimuovi colonne inutili, indirizzi doppi e righe incomplete. Non inserire password o informazioni estranee alla comunicazione. Salva le date come testo se devono apparire esattamente con quel formato. Verifica i limiti 2 MiB per sorgente, 40 colonne e 2.000 righe destinatario, oltre ai limiti del testo espanso. Se devi suddividere un elenco, conserva un identificativo del lotto e verifica che nessun destinatario sia ripetuto fra lotti; non superare i limiti artificialmente.

### 2. Compilare il composer di campagna

Apri Invii massivi, crea una campagna e assegna un nome interno riconoscibile (non coincide con l'oggetto PEC), scegli la casella mittente e il formato. Carica il file o incolla l'elenco nel controllo appropriato. Imposta oggetto `Documenti pratica {{Pratica}}` e corpo:

```text
Gentile {{Nome}},
in riferimento alla pratica {{Pratica}}, inviamo la comunicazione.
Il termine indicato per la pratica e il {{Scadenza}}.
Cordiali saluti.
```

Le chiavi dei placeholder devono corrispondere alle intestazioni accettate e avere valori per ogni riga. Non confondere `{{Pratica}}` delle campagne con `${first_name}` delle firme. Usa campi generali per dati uguali e colonne solo quando necessario. Non includere indirizzi di altri destinatari nel testo espanso.

### 3. Allegati comuni o individuali

Nella sezione Allegati campagna aggiungi un allegato comune lasciando vuoto il destinatario allegato, oppure specifica l'indirizzo della riga che deve riceverlo. Per esempio un modulo generale è comune; `P-104.pdf` appartiene solo alla riga A. Controlla destinatario e contenuto prima dell'aggiunta: un allegato comune errato verrebbe distribuito a tutti. Il server limita a 100 allegati per campagna, 20.000.000 byte complessivi di allegati campagna e non più di cinque file comuni+specifici per singolo destinatario; verifica anche proxy e provider. Il nome file non dimostra la correttezza del contenuto.

### 4. Verifica e anteprima

Usa **Verifica e anteprima**. Confronta il totale destinatari con il file originale, intestazioni, placeholder e fino a cinque campioni. Nell'esempio devono risultare due destinatari e due oggetti distinti P-104/P-105. Controlla l'espansione del corpo e i file associati alle singole righe. La verifica dei campioni non sostituisce il controllo di tutte le righe del sorgente. Se un placeholder è mancante o vuoto, correggi il file o il template, ripeti anteprima e salva la bozza solo quando coerente. L'anteprima non invia PEC.

### 5. Avviare o pianificare

Apri dettagli della bozza salvata, controlla di nuovo casella, conteggio e anteprima. Se vuoi un invio futuro, compila Pianifica invio (facoltativo, ora locale): il browser converte il valore in un timestamp, verifica l'orario mostrato e il fuso prima di confermare. Una data trascorsa non è una pianificazione valida. Senza pianificazione avvia subito; l'elaborazione richiede worker attivo. Il comando Avvia campagna/Pianifica campagna richiede conferma esplicita. Una bozza salvata non parte automaticamente. Prima di avviare una campagna reale richiedi l'approvazione operativa prevista.

### 6. Monitorare e intervenire

Apri dettagli e segui lo stato generale (bozza, pianificata, in corso, sospesa, completata, completata con errori, annullata, fallita) e quello dei destinatari. L'intervallo minimo configurato tra tentativi non è un orario garantito di completamento. Un worker assente o provider lento può estendere i tempi. Sospendi ferma nuove elaborazioni; non annulla un tentativo in-flight. Riprendi prosegue le righe idonee, non reinvia gli esiti incerti. Annulla interrompe lavoro residuo e non ritira ciò che è già partito. Non cambiare direttamente le code o creare una seconda campagna identica durante la prima.

### 7. Report finale

Esporta report CSV dai dettagli. Confronta conteggi e singole righe con l'elenco approvato; verifica gli ID messaggio e le ricevute in Inviate. Una campagna completata non implica consegna a tutti. Conserva il report in un'area protetta: contiene indirizzi e risultati. Se rimangono errori o unknown, applica [riconciliazione](receipts.md) a ciascun destinatario prima di una nuova iniziativa. La neutralizzazione delle formule del CSV non autorizza la pubblicazione del report. Non aprire allegati non affidabili.

## Risoluzione problemi di campagna

| Problema | Azione |
|---|---|
| Modulo non visibile | Verifica modalità Business, abilitazione globale, invio e diritto dedicato per la casella. |
| Placeholder non risolto | Controlla nome esatto dell'intestazione e valore per ogni riga; ripeti verifica. |
| XLSX rifiutato | Esporta valori senza formule, verifica righe/colonne/dimensione. |
| Duplicati | Rimuovi duplicati dal sorgente in modo verificabile; non rinominare la stessa PEC per aggirare il controllo. |
| Campagna pianificata non parte | Controlla data/fuso, stato, worker e permessi; non creare un duplicato. |
| Invii molto lenti | Controlla intervallo impostato, provider, errori, risorse e stato; non ridurre aggressivamente il throttle. |
| Sospesa ma una riga cambia | Un tentativo già iniziato può terminare; verificare il report. |
| Completata con errori | Valuta esiti per riga, non il solo contatore totale; nessun replay automatico unknown. |
