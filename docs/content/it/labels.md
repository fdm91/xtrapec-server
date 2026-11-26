# Etichette e filtri

## Etichette per reparto e ricerca

Il manager o amministratore configura le etichette per le caselle consentite. Scegli nome chiaro, colore leggibile e ambito; salva, quindi prova l'applicazione a una PEC. Un'etichetta non conferisce accesso: grant e assegnazioni restano il confine autorizzativo. Applica o rimuovi etichette dalla singola PEC o dalle azioni multiple consentite, controllando l'insieme selezionato. Filtra per etichetta e verifica conteggi. Per etichette derivate da cartelle IMAP, usa le operazioni di riconciliazione consentite; non rinominare cartelle remote o modificare UID/EML.

## Approfondimento


**Etichette automatiche.** La cartella IMAP `INBOX.Contratti` viene associata all'etichetta `Contratti`. Ogni nuova etichetta ottiene un colore casuale tra tonalità distinte dalla palette blu/ciano dell'interfaccia, senza ripetizioni nella stessa PEC finché ci sono colori disponibili. In **Etichette e regole**, un manager può cambiare il colore con il selettore e il comando **Salva colore**.

**Messaggi storici.** Se l'etichetta era stata creata nella beta.13 con il nome completo, usare **Caselle PEC → Impostazioni → Cartelle IMAP e classificazione → Ricollega etichette**. Il comando corregge soltanto etichette chiaramente automatiche senza collisioni e ricollega fino a 500 messaggi già indicizzati alla volta. Ripetere finché il conteggio diventa zero; non resetta i cursori. Per le PEC non ancora importate occorre attendere la sincronizzazione ordinaria. Una collisione con un'etichetta manuale richiede revisione amministrativa, non un'unione distruttiva.

**Filtri della posta.** In **In arrivo** e **Inviate** selezionare la casella, lo stato, l'intervallo date, la lettura e l'**etichetta**. In *Filtri avanzati*, filtrare per mittente, destinatario, oggetto, presenza/assenza di etichette; nelle inviate è disponibile anche l'origine `XtraPEC` o `Provider`. I filtri sono applicati dal server ai soli messaggi autorizzati e prima della paginazione. La lista Bozze supporta ora ricerca, casella e presenza allegati; la lista Campagne ricerca, casella e stato. Audit, Utenti e Rubrica mantengono i filtri già dedicati.

**Layout.** Le impostazioni di mappatura cartelle e archivio esterno utilizzano le stesse card, margini, campi e pulsanti delle altre sezioni. I pulsanti "Rileva cartelle della PEC" e "Rileva cartelle archivio" agiscono su connessioni diverse.


## Parametri — LabelIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_ids` | `list[str]` | `factory: list` | `max_length=25` | Elenco caselle autorizzate/associabili, verificare perimetro. |
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=80` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `color` | `str \| None` | `None` | `pattern='^#[0-9A-Fa-f]{6}$'` | Colore etichetta nel formato validato; non è un permesso. |

## Parametri — LabelColorIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `color` | `str` | `Obbligatorio` | `pattern='^#[0-9A-Fa-f]{6}$'` | Colore etichetta nel formato validato; non è un permesso. |

## Progettare una classificazione utile

Scegli etichette con nomi coerenti per processo (es. Contratti, Documenti mancanti, Verifica ricevute), non duplicare lo stato Gestita con un'etichetta. Definisci caselle autorizzate e colore leggibile; il colore non è un permesso e due etichette con stesso nome possono avere identità diverse. Crea come manager/admin autorizzato, verifica disponibilità nella casella e applica una PEC sintetica. Prova il filtro per etichetta e Senza etichette, poi selezione multipla di due caselle: un'etichetta deve essere disponibile per tutta la selezione. Prima di rinominare o eliminare una label, verifica l'uso nelle regole e nei processi; non cancellare messaggi per rimuovere etichette. Comunica cambi e verifica ricerca storica. Se vuoi smistare automaticamente, usa [regole](workflow.md), non interpretare l'etichetta come assegnazione.
