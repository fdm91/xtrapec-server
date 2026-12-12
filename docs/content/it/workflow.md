# Regole e smistamento

## Progettare una regola

Scegli la casella, definisci condizioni (mittente, oggetto, corpo, parole/pattern secondo i campi disponibili), combinazione logica e azioni. Assegna a utenti o gruppi effettivamente autorizzati; scegli una priorità chiara, abilita la regola e salva. Prova su nuovi messaggi sintetici. Verifica assegnatario, stato, etichette e audit. Una regola troppo ampia può indirizzare messaggi riservati al reparto sbagliato: limita il perimetro e usa una casella di test. Disattiva la regola se non necessaria, senza cancellare la PEC. Le regole vengono elaborate dal worker, non dal browser. La riesecuzione sullo storico è disponibile solo se descritta nella sezione specifica della versione qui sotto.


## Workflow aziendale
In una casella controllata il PEC Manager consulta le PEC operative da assegnare e le distribuisce a utenti o gruppi con lettura effettiva. L'operatore vede solo ciò che ACL e assegnazioni consentono. Se abilitato, claim esplicito di una PEC non assegnata; non concede accesso a quelle di altri. In accesso totale gli autorizzati vedono tutti i messaggi, con azioni secondo ruolo. Stati da assegnare, da leggere, gestita e spam non sono sinonimi; non cambiare assegnazioni per nascondere un errore. Le ricevute tecniche sono escluse.

## Regole ed etichette
In Regole ed etichette selezionare la casella, creare etichette da manager/admin, impostare condizioni combinabili su mittente, oggetto, corpo e campi disponibili; controllare raggruppamento e negazioni. Scegliere assegnatari autorizzati, etichetta o cambio stato, priorità e attivazione. Salvare e provare con PEC sintetica. In privato non sono ammesse assegnazioni a utenti/gruppi. Un utente con permessi può segnalare spam; non modifica automaticamente il catalogo etichette.

## Esecuzioni storiche e rifiuti

Per calcolare, confermare o annullare un’esecuzione e scaricare gli esiti seguire [Esecuzioni storiche e report](rule-executions.md). Per le condizioni di rifiuto, anche dopo una risposta conclusa, consultare [Rifiutare e riassegnare](assignment-rejection.md).

## Parametri — RuleIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `active` | `bool` | `True` | — | Stato attivo del record; disattivazione non equivale a cancellazione. |
| `priority` | `int` | `100` | `ge=0, le=10000` | Ordine di valutazione regola, numero più basso prima; pari valore ordinato per ID. |
| `stop_processing` | `bool` | `False` | — | Interrompe valutazione dopo regola corrispondente quando true; non interrompe il worker. |
| `match_field` | `Literal['subject', 'sender', 'body', 'all']` | `'subject'` | — | Campo legacy confrontato; preferire builder se serve espressione composta. |
| `match_text` | `str` | `''` | `max_length=250` | Testo condizione legacy, verificare corrispondenze. |
| `expression` | `dict \| None` | `None` | — | Albero espressione regola; preservare raggruppamenti e operatori. |
| `assign_user_id` | `str \| None` | `None` | — | Destinatario individuale di assegnazione automatica autorizzato. |
| `assign_group_id` | `str \| None` | `None` | — | Gruppo destinatario di assegnazione automatica autorizzato. |
| `state` | `Literal['managed', 'unmanaged', 'spam'] \| None` | `None` | — | Stato operativo unmanaged/managed/spam o azione definita dal modello; non equivale a consegna PEC. |
| `label_id` | `str \| None` | `None` | — | ID etichetta autorizzata nella casella. |

## Parametri — RulePreviewIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `include_processed` | `bool` | `False` | — | Opt-in storico per includere elementi già lavorati secondo guard; default conservativo. |

## Parametri — RuleConfirmIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `expected_count` | `int` | `Obbligatorio` | `ge=1` | Numero effetti previsto dall'anteprima server; conferma esatta, non stima locale. |

## Costruire e collaudare una regola

Definisci per una sola casella un caso positivo e due negativi: per esempio oggetto contiene «contratto» E mittente contiene il dominio autorizzato, ma NON oggetto contiene «annullamento». Scegli il campo e operatore del RuleBuilder, crea gruppi AND/OR/NOT solo se necessario, usa termini effettivi e verifica le parentesi logiche. Imposta nome descrittivo, priorità numerica (minore eseguita prima), Regola attiva, assegnatario autorizzato, stato ed etichetta secondo scopo. «Non modificare» conserva il campo corrispondente. Un'assegnazione non sostituisce il grant di lettura. Non impostare Gestita automaticamente per la sola presenza di una parola, perché potrebbe chiudere richieste ancora da lavorare. Salva disattivata inizialmente, rivedi condizioni/azioni, poi attiva in lab con messaggi sintetici. Verifica azioni, visibilità, audit e comportamento dei casi negativi; verifica più regole che corrispondono allo stesso messaggio. Non simulare uno storico cancellando e risincronizzando l'archivio.

## Eseguire una regola sullo storico

Seguire la [procedura completa](rule-executions.md), distinta dalla normale catena inbound. L’inclusione esplicita di elementi già lavorati può modificare stato e assegnazioni. Annullare non ripristina le modifiche confermate.

## Modalità Personal — semplificazione in sviluppo per 1.0.0

In Personal si può segnare una PEC ricevuta come gestita/non gestita dalla lista, dalla selezione multipla o dal dettaglio senza conferma operatore e senza nota obbligatoria. La risposta SMTP non cambia automaticamente lo stato e non apre una richiesta di gestione: la PEC può essere marcata manualmente. Le bozze sono personali, senza condivisione a gruppi; assegnazione, presa in carico e relativo filtro non si applicano. Rimangono audit, ACL, protezione delle ricevute, permessi di modifica e blocchi di risposta contro invii concorrenti. In Enterprise conferme e note operatore restano obbligatorie per le normali azioni di gestione; il flusso post-risposta esistente non cambia. Nessuna modifica di schema.
