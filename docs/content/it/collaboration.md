# Assegnazioni, bozze e collaborazione

## Modelli di lavoro

In Personal il proprietario gestisce direttamente le proprie caselle. In aziendale una casella può avere accesso totale (visibilità dei messaggi nei limiti dei grant) oppure controllato (la visibilità dei messaggi dipende anche dalle assegnazioni, dal diritto di presa in carico, dall'autore dell'invio e dalla gestione). Il manager deve distinguere tre proprietà: chi può consultare la casella, chi è assegnato alla PEC e qual è lo stato operativo della pratica. Nessuna delle tre implica automaticamente le altre. Il diritto di invio non coincide con la gestione; il solo diritto di risposta limita il flusso alla PEC autorizzata.

## Manager: smistare una nuova PEC

1. Apri In arrivo, scegli una casella controllata su cui hai diritto Gestione e seleziona **Da assegnare**. Il filtro mostra solo inbound operative non gestite senza assegnatari; non include ricevute tecniche, PEC già gestite o già assegnate.
2. Apri il messaggio, verifica il contenuto e individua il reparto competente. Usa il comando Assegna/Assegnazioni nel menu Azioni o nel lettore se consentito.
3. In Assegnatari PEC consulta l'elenco corrente. Usa la ricerca utenti e gruppi e scegli uno o più principal autorizzati alla lettura della casella. L'amministratore globale ha già visibilità; una nuova assegnazione individuale a un admin non è prevista. Non concedere accesso a tutta la casella solo per risolvere una pratica.
4. Controlla la lista finale di utenti e gruppi. Il salvataggio trasmette l'intero insieme, non soltanto l'ultimo elemento aggiunto: se rimuovi un assegnatario, può perdere visibilità della PEC controllata. Premi **Salva assegnazioni** e attendi esito positivo. Se nel frattempo un altro manager modifica gli assegnatari, ricontrolla la situazione prima di salvare di nuovo.
5. Verifica la scomparsa da Da assegnare e la visibilità dell'assegnatario tramite un account autorizzato o la procedura amministrativa di controllo. Se un altro soggetto ha diritto di lettura ma non appartiene all'assegnazione e non ricade in altre regole di visibilità, non deve vedere il messaggio controllato. La vista globale dell'admin non costituisce un test dell'ACL di un operatore.

Le assegnazioni sono disponibili anche per manager delle caselle ad accesso totale e, nei casi previsti, per inviate controllate. Un'etichetta è una classificazione e non attribuisce accesso. Per correggere un reparto sbagliato, apri lo stesso pannello, preserva gli altri assegnatari pertinenti, rimuovi soltanto quelli da sostituire, aggiungi quelli corretti, salva e verifica.

## Operatore: presa in carico e chiusura

Il diritto di presa in carico è esplicito e inizialmente disabilitato. Se l'amministratore lo ha concesso, un messaggio inbound non gestito senza assegnatari, senza ricevuta tecnica e senza blocco risposta può essere acquisibile. Usa la presa in carico dalla PEC, aggiorna l'elenco e verifica che risulti assegnata a te; non tentare di acquisire una PEC già assegnata ad altri. Se due operatori cercano di acquisire la stessa PEC, il risultato server è autoritativo; dopo un conflitto aggiorna la lista e scegli un'altra pratica.

### Gestire senza perdere la traccia

L'apertura di una PEC non è presa in carico né chiusura. Dopo aver svolto il lavoro, usa Segna gestita: il lettore richiede una nota operatore non vuota fino a 2.000 caratteri e una conferma. Esempi di note: «Verificati i documenti; pratica trasferita all'istruttoria» oppure «Risposta inviata, controllo della consegna assegnato al responsabile». Non inventare un esito. La marcatura non sposta o elimina l'EML. Un messaggio gestito può essere riaperto con Segna non gestita; se era già assegnato, la riapertura non equivale a rimuovere gli assegnatari. Spam è uno stato operativo, non un comando di cancellazione IMAP. Verifica il filtro e lo storico dopo ogni modifica.

## Risposte concorrenti e lease

Su caselle controllate l'apertura del flusso di risposta acquisisce una lease esclusiva, legata a utente, sessione e messaggio. Il rinnovo del composer avviene ogni 30 secondi; la durata ordinaria senza rinnovo è 120 secondi, limitata alla sessione. Il lucchetto e il nome indicano chi sta operando, non conferiscono nuovi diritti. Non creare una nuova PEC o un'altra bozza per bypassare una risposta bloccata.

1. Se appare il lucchetto, controlla il nome e lo stato. Contatta l'operatore responsabile. Se sta scrivendo, lascia completare o salvare il lavoro.
2. Chiudere normalmente il composer libera il lock non in invio; logout, revoca o scadenza invalidano quello non in invio. Se perdi connessione, salva il contenuto solo attraverso il flusso consentito e riacquisisci la lease prima di rispondere. Non ricaricare più volte una bozza mentre SMTP può essere attivo.
3. Lo stato in invio è protetto diversamente da una lease inattiva: la finestra di grazia tecnica è 900 secondi. Un manager autorizzato può avere uno sblocco auditato, ma prima deve accertare l'assenza di un tentativo in corso. La sola scadenza del tempo non dimostra mancata accettazione SMTP. Se l'esito è incerto, seguire [riconciliazione](receipts.md).
4. Una bozza condivisa non elimina la necessità della lease. La condivisione è esplicita, legata a un gruppo autorizzato; altri membri possono leggere o riprendere solo se l'accesso effettivo lo permette. Solo il proprietario può modificare condivisione/eliminare nei casi consentiti. Vedi [bozze](operator-drafts.md).

## Esempio di passaggio consegne

Il manager assegna «P-104» al gruppo Istruttoria. L'operatore A acquisisce la risposta, prepara il testo, salva esplicitamente una bozza condivisa con Istruttoria se disponibile e chiude il composer. B verifica che A non stia inviando, apre la bozza con il suo account e accede solo se autorizzato. B aggiorna i documenti e invia una volta; registra la nota e controlla le ricevute. Se l'app nega la ripresa perché i diritti sono cambiati, il manager rivede le assegnazioni. Non condividere password, non duplicare l'invio e non usare impersonificazione amministrativa per mutare il lavoro.

## Disattivazione e ritiro di persone o gruppi

La rimozione amministrativa è logica e conserva identità storiche e audit. Prima di ritirare un soggetto verificare le PEC aperte e le bozze. La procedura amministrativa richiede un nuovo assegnatario autorizzato oppure Ignora, con riepilogo, conferma e protezione contro cambiamenti concorrenti. Ignora rimuove soltanto il soggetto ritirato dalle PEC non gestite, conserva eventuali altri assegnatari. Oltre 10.000 PEC il flusso atomico richiede una procedura assistita. Le bozze non sono riattribuite automaticamente. Gli operatori devono segnalare al manager le pratiche rimaste senza responsabile. Vedi [identità](identity.md).

## Rifiutare un’assegnazione

Il rifiuto è disponibile per l’unico assegnatario diretto o un membro autorizzato dell’unico gruppo assegnatario, anche quando una risposta è già conclusa e la PEC è ancora Da gestire. Non richiede il diritto generale di modifica workflow. È un ritorno alla coda, non un annullamento dell’invio. Seguire [Rifiutare e riassegnare una PEC](assignment-rejection.md) per condizioni, procedura e casi di diniego.
