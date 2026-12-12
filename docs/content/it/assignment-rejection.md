# Rifiutare e riassegnare una PEC

Versione applicativa 0.8.2, revisione REV2. Questa procedura riguarda soltanto la modalità aziendale e le caselle ad accesso controllato. L'operazione restituisce il lavoro alla coda di smistamento; non cancella una PEC, non annulla una risposta e non modifica le ricevute del provider.

## Chi può effettuare il rifiuto

| Condizione | Esito |
|---|---|
| Unico assegnatario diretto attivo, con lettura effettiva | Consentito se la PEC è idonea |
| Membro attivo dell'unico gruppo assegnato, con grant del gruppo e accesso effettivo | Consentito per l'intero gruppo |
| Operatore senza diritto generale workflow ma con assegnazione propria idonea | Consentito; non acquisisce altri diritti |
| Più utenti o gruppi indipendenti assegnati | Intervento del manager; non rimuovere unilateralmente le altre assegnazioni |
| Account Read Only, disattivato, ritirato o senza lettura | Negato |
| Casella disattivata, condivisa ad accesso totale o modalità Personal | Non applicabile |
| Ricevuta tecnica, inviata, Gestita o Spam | Negato |
| Risposta in corso, lease attiva o invio in stato sending anche con lease scaduta | Negato finché la situazione non viene risolta |
| PEC ancora Da gestire con risposta conclusa | Consentito se tutte le altre condizioni sono rispettate |

Una lease idle scaduta non costituisce di per sé un blocco; lo stato sending incerto richiede invece riconciliazione. Non forzare un invio o manipolare i lease dal database. L'impersonificazione amministrativa è sola consultazione e non permette di rifiutare in nome di un altro utente.

## Restituire una pratica ricevuta

1. Aprire **In arrivo** e selezionare la casella controllata. Individuare la PEC per mittente, oggetto e intervallo di date; se necessario aprirne il dettaglio.
2. Controllare stato, assegnatari, eventuale badge Risposta e storico. Se un collega sta componendo una risposta, attendere o segnalare il conflitto al manager.
3. Aprire **Azioni → Rifiuta assegnazione** nella riga oppure nel lettore. Se il comando non compare, controllare la tabella di idoneità: la visibilità da sola non autorizza l'azione.
4. Inserire una motivazione non vuota di massimo 1.000 caratteri. Esempio sintetico: «La richiesta riguarda un contratto di fornitura: competenza Ufficio contratti. Riscontro interlocutorio già inviato». Non inserire credenziali, dati non necessari o contenuti integrali della PEC.
5. Se assegnata a un gruppo, leggere l'avviso: viene rimossa l'intera assegnazione del gruppo, non soltanto la propria partecipazione. Verificare con i colleghi se il lavoro è già in corso.
6. Confermare e attendere l'esito. La PEC torna Da gestire e Da assegnare. Se la propria visibilità dipendeva dall'assegnazione, può non comparire più nell'elenco: non è stata cancellata. Una seconda richiesta sullo stesso rifiuto non deve essere usata per ottenere conferma.

## Una risposta è già stata inviata: che cosa succede?

Se è stata inviata una risposta e la PEC è ancora Da gestire, REV2 permette di rifiutare l'assegnazione. La risposta archiviata e il suo timestamp rimangono invariati; il badge Risposta può convivere con Rifiutata. Non si trasmette una PEC aggiuntiva, non si ritira la risposta dal destinatario e non si modificano accettazione o consegna. Prima di rispondere di nuovo, il manager e il nuovo assegnatario devono leggere la conversazione e stabilire se occorra davvero un ulteriore invio. Non marcare Gestita soltanto per nascondere una pratica rifiutata.

## Smistamento dopo il rifiuto: procedura del manager

1. Accedere come Admin o PEC Manager con diritto effettivo di gestione della casella, anche derivato da gruppo. Aprire In arrivo e il filtro Da assegnare.
2. Una PEC idonea priva di assegnatari può mostrare **Rifiutata** in rosso al posto di Non assegnata. Passare il puntatore, raggiungere il controllo con Tab o toccarlo per leggere autore e motivo. Se il nome corrente non è disponibile viene usato lo username storico; lo storico azioni resta il riferimento per una motivazione lunga.
3. Verificare il motivo, le ricevute collegate e le eventuali risposte precedenti. Per una pratica di competenza dell'Ufficio contratti, scegliere un utente o gruppo autorizzato di quell'ufficio mediante l'azione Assegna. Non assegnare a un soggetto privo di diritto lettura.
4. Confermare; controllare che lo stato di assegnazione cambi e il badge Rifiutata sparisca. Accertarsi che il nuovo destinatario possa consultare e lavorare la PEC. Non testare con dati reali usando identità fittizie fuori dall'ambiente autorizzato.

## Durata e riservatezza del badge

Rifiutata non è un nuovo stato operativo, contatore o filtro. Usare Da assegnare. Il nome e il motivo derivano dal dettaglio cifrato dell'audit: al massimo 32 eventi pertinenti per messaggio della pagina sono esaminati, in ordine cronologico inverso. Una nuova assegnazione, presa in carico o modifica assegnatari, anche da regola, invalida il badge; una regola che cambia solo stato o etichetta non invalida l'evento di rifiuto. Se la PEC passa a Gestita il badge non è mostrato; tornando Da gestire, senza altre assegnazioni, può tornare visibile. Un rifiuto successivo prevale. Se l'evento è scaduto per retention o lo storico non è determinabile, il badge è assente: non ricostruire manualmente un motivo. Gli operatori senza gestione non ricevono il campo via lista o dettaglio API. Trattare le motivazioni e gli export come dati riservati.

## Verificare o diagnosticare

| Sintomo | Azione |
|---|---|
| Rifiuta assegnazione assente | Controllare versione/revisione, modalità, stato, grant, gruppo e lease; segnalare al manager se più principal |
| Risposta già inviata, PEC ancora Da gestire | Verificare che non esista una risposta in corso; REV2 non esclude la risposta conclusa |
| PEC non più presente dopo conferma | Verificare con manager la coda Da assegnare, non cercare di riacquisirla aggirando ACL |
| Manager non vede il badge | Verificare gestione effettiva, nuova assegnazione, stato, retention, storico; confrontare lista/dettaglio |
| Motivo non visibile a lettore ordinario | Comportamento atteso; non ampliare i permessi per una mera consultazione |

Per assistenza indicare ID PEC, casella, stato, ora, tipo assegnazione e risultato, senza divulgare testo riservato. Vedi [collaborazione](collaboration.md), [audit](audit.md) e [API](api.md).
