# Guida operatore

Questo manuale è destinato a chi consulta, elabora e invia PEC attraverso il browser. Non richiede accesso al server né credenziali IMAP/SMTP. Prima di iniziare verifica con l'amministratore quali caselle e quali funzioni ti sono state affidate. La documentazione deve corrispondere alla versione installata; non usare una procedura descritta solo nella versione successiva.

## Percorso di apprendimento

| Attività | Capitolo |
|---|---|
| Accedere, cambiare password temporanea e proteggere l'account | [Accesso e sicurezza personale](operator-access.md) |
| Orientarsi nel workspace e interpretare i contatori | [Panoramica e navigazione](operator-dashboard.md) |
| Ritrovare una PEC, usare filtri e azioni singole/multiple | [In arrivo e Inviate](inbox.md) |
| Esaminare una busta e scaricare originali e allegati | [Lettore e documenti](operator-reader.md) |
| Scrivere una PEC, rispondere, inoltrare e scegliere una firma | [Composizione](send.md) |
| Riprendere un lavoro salvato e condividere una bozza | [Bozze](operator-drafts.md) |
| Controllare un invio e le ricevute per ciascun destinatario | [Ricevute ed esiti](receipts.md) |
| Smistare, prendere in carico e chiudere una pratica | [Collaborazione](collaboration.md) |
| Gestire nomi e indirizzi senza perdere la traccia degli originali | [Rubrica](contacts.md) |
| Preparare una campagna con dati personalizzati | [Invii massivi](campaigns.md) |
| Gestire avvisi, canali e dispositivi | [Notifiche operatore](operator-notifications.md) e [Preferenze](preferences-reference.md) |
| Utilizzare il portale da uno smartphone | [Mobile e PWA](mobile.md) |
| Documentare il lavoro e chiedere supporto | [Storico, audit e assistenza](operator-support.md) |

## Che cosa puoi fare con il tuo account

La visibilità di una voce del menu non implica autorizzazione universale. I diritti sono rivalidati dal server sulla casella e sul singolo messaggio. In aziendale l'amministratore può attribuire ruoli e grant differenti per casella o gruppo; un manager di una casella non diventa amministratore dell'intera installazione. In Personal il proprietario dispone del workspace privato e gli eventuali operatori locali accedono ciascuno alla singola casella assegnata; gruppi, smistamento aziendale e campagne non sono disponibili. L'accesso totale permette di consultare la corrispondenza della casella nei limiti dei diritti; in accesso controllato contano le assegnazioni, il diritto di presa in carico e le regole di visibilità specifiche. La posta inviata controllata ha proprie regole di autore e assegnazione: non presume di essere visibile a tutti i lettori.

| Diritto operativo | Consente, quando applicabile | Non implica |
|---|---|---|
| Lettura | Elenco e dettaglio autorizzato | Download, invio, modifica o amministrazione |
| Download | EML e allegati autorizzati | Nuovo invio o pubblicazione dei file |
| Risposta | Risposta alla PEC legittima | Composizione libera, modifica del destinatario primario o inoltro |
| Invio | Nuova PEC da una casella abilitata | Campagne, assegnazioni o modifica policy |
| Workflow | Stato operativo ed etichette autorizzate | Modifica delle policy globali |
| Presa in carico | Acquisire una PEC non assegnata idonea | Riassegnare il lavoro altrui |
| Gestione | Smistamento e operazioni manager della casella | Amministrazione di altre caselle |
| Invii massivi | Uso della funzione se abilitata e con invio | Aggirare limiti e conferme |

Chiedi solo i diritti necessari alla tua mansione. Se una funzione non compare, non usare account di colleghi né URL/API diretti per ottenere un accesso alternativo.

## Tutorial: una pratica dall'arrivo alla chiusura

Esempio con dati sintetici: una casella `ufficio@example.invalid` riceve la PEC «Richiesta documenti pratica P-104». Il mittente è `richiedente@example.invalid`; gli indirizzi non sono destinazioni reali. Il reparto istruttoria deve controllare l'allegato e rispondere.

1. Accedi con il tuo utente. In Panoramica verifica che la casella non presenti un errore di sincronizzazione. I contatori rappresentano il contenuto già acquisito e autorizzato, non tutto ciò che potrebbe esistere sul provider.
2. Apri **In arrivo**. Seleziona la casella nei Filtri, scegli un intervallo pertinente e cerca `P-104`. Se sei manager di una casella controllata, usa Da assegnare per trovare le PEC da smistare; altrimenti cerca fra le PEC che puoi vedere.
3. Apri il risultato e verifica il mittente, oggetto originale, data, busta e allegati. Se l'istruttoria richiede conservare gli originali, scarica l'EML e il documento autorizzato nell'area di lavoro protetta; non inoltrarli alla posta personale.
4. Se sei manager assegna il messaggio all'utente o gruppo competente. Se sei un operatore con presa in carico, acquisisci soltanto una PEC ancora disponibile. Dopo l'assegnazione l'elenco può cambiare in base alla visibilità effettiva. Non usare la marcatura Gestita per nascondere una richiesta che deve ancora essere svolta.
5. Prepara la risposta dalla PEC originale. Controlla destinatario effettivo, eventuali CC, oggetto, testo, allegati e firma. Se manca un documento, salva la bozza e riprendila quando disponibile. Chiudi il composer se non devi lavorarci per liberare la collaborazione.
6. Quando sei autorizzato a inviare, invia una volta sola. L'operazione può attendere l'esito SMTP; non duplicarla se la connessione cade. In Inviate ricerca la stessa pratica, controlla gli esiti e le ricevute disponibili per i destinatari.
7. Completa lo stato operativo secondo la procedura del reparto. Per Segna gestita inserisci una nota significativa, ad esempio «Documentazione verificata; risposta inoltrata al destinatario autorizzato, ricevute da controllare». Non dichiarare consegna prima di averla verificata. Se una ricevuta negativa o una richiesta successiva riapre la pratica, segnala il problema e usa Segna non gestita quando appropriato.
8. A fine turno controlla le pratiche aperte, bozze, invii incerti e notifiche. Condividi con il manager soltanto riferimenti necessari, non password o copie indiscriminate delle PEC.

**Risultato atteso:** la PEC originale resta archiviata; l'eventuale risposta ha un proprio EML e ricevute; le modifiche operative sono attribuibili nel registro. La consegna tecnica e la chiusura della pratica sono concetti distinti. Il tutorial non garantisce la consegna di un messaggio a un indirizzo di esempio.

## Prima di ogni operazione irreversibile

Non inviare allegati senza verifica, non inviare di nuovo per il solo fatto che manca una ricevuta, non cancellare una bozza finché non hai chiarito se l'invio è in corso. Se stai gestendo documenti probatori, conserva gli EML originali e le ricevute secondo le disposizioni della tua organizzazione: l'archivio XtraPEC non sostituisce automaticamente un servizio di conservazione a norma. Consulta [sicurezza](security.md) e [ricevute](receipts.md).

## Procedure aggiuntive per caselle controllate

Se una pratica è stata assegnata al reparto errato, consulta [Rifiutare e riassegnare](assignment-rejection.md). Il manager può inoltre calcolare l’impatto di una regola sullo storico e scaricarne il report seguendo [Esecuzioni storiche e report](rule-executions.md). Le due operazioni hanno permessi e condizioni distinti; non occorre essere manager per restituire la propria unica assegnazione idonea.
