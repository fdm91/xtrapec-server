# Storico, audit e assistenza operatore

## Ricostruire le operazioni su una PEC

In una pratica possono intervenire più persone. Apri la PEC autorizzata, usa **Storico azioni** e confronta date, utente e tipo di evento. Leggi eventuale nota di gestione e verifica assegnazioni correnti. Lo storico descrive operazioni applicative; il valore tecnico della consegna si controlla nelle ricevute. Non assumere che una persona che ha letto il messaggio sia quella che ha inviato la risposta.

Il pulsante Esporta audit PEC esporta il registro autorizzato filtrato su quel messaggio. Se disponibile la pagina **Registro audit**, usa i filtri per restringere intervallo, casella, operatore, tipo evento e riferimento messaggio secondo i controlli previsti. L'admin ha visibilità amministrativa, il manager quella della casella gestita e altri utenti secondo modalità e autorizzazioni; i filtri non conferiscono privilegi. Per interpretare un evento, leggi descrizione, codice e dettagli disponibili. La presenza di un evento di download non prova che il file sia stato letto o consegnato fuori dal portale. Le operazioni di impersonificazione sono distinguibili e non devono servire a mutare dati.

## Consegnare un caso a un collega

Raccogli il riferimento interno, casella, ID PEC, stato, eventuale risposta e destinatari con esito ancora da verificare. Scrivi una nota pertinente nel flusso di gestione quando richiesto; non usare una nota come nuova assegnazione o come prova di invio. In modalità controllata verifica che il collega/gruppo sia autorizzato e che il manager abbia salvato gli assegnatari. Chiudi il composer quando hai salvato; se esiste una bozza condivisa, verifica visibilità e stato. Il collega usa il proprio account e ricontrolla che non esista già una risposta inviata. Non trasmettere password o token.

## Diagnosi senza modificare i dati

| Sintomo | Prima verifica | Quando escalare |
|---|---|---|
| PEC assente | Casella, filtri, date, ricevute tecniche, assegnazioni e sincronizzazione | Assente anche nella ricerca corretta o errore sync |
| Pulsante non disponibile | Ruolo, diritti, stato messaggio, modalità e casella attiva | Diritto atteso ma azione negata |
| Bozza persa | Cerca per oggetto/casella e controlla stato di autosalvataggio | Nessuna bozza dopo conferma di salvataggio |
| Errore invio | Inviate, ID, destinatario, stato e ricevute | Esito incerto o parziale: non ritentare |
| EML o allegato non scaricabile | Diritto download, limite, risposta browser | File assente, errore integrità o 403 inatteso |
| Notifiche mancanti | Preferenze, consenso e presenza reale PEC | Canale configurato ma evento autorizzato non ricevuto |
| Altro operatore in risposta | Nome, lease, contatto responsabile | Invio in corso/incerto o lock non risolto |

## Richiedere assistenza efficace

Fornisci al supporto interno versione XtraPEC, data e ora con fuso, browser/dispositivo, modalità, casella (se consentito), schermata/funzione, ID messaggio o campagna, filtri attivi, azione effettuata una sola volta, testo esatto dell'errore e risultato atteso. Indica se altri utenti autorizzati riscontrano lo stesso problema senza usare credenziali altrui. Se invii screenshot, oscura contenuti, destinatari, token, QR e dati personali non necessari. Non includere cookie, Authorization, passphrase, file `.env`, EML integrali o interi log in ticket pubblici. Condividi originali solo attraverso il canale aziendale approvato, se indispensabili e autorizzati.

## Criteri di chiusura dell'assistenza

Verifica il risultato richiesto con una pratica di test autorizzata, controlla che non siano stati creati invii duplicati e conferma la visibilità corretta. Se l'assistenza ha modificato diritti, controlla che il vecchio accesso non sia più disponibile dove non necessario. Non dichiarare risolto un problema di consegna quando si è soltanto risolto un problema di visualizzazione. Per diagnosi server-side rimanda a [troubleshooting amministrativo](troubleshooting.md).

## Segnalare un problema di assegnazione o report

Indicare casella, ID PEC, stato operativo, presenza del badge Risposta, assegnatario diretto/gruppo, azione eseguita e timestamp. Non allegare motivazioni riservate a ticket non autorizzati. Per un report storico indicare ID esecuzione, contatori e stato; distinguere saltate, fallite e non elaborate. Non rilanciare l’intera regola senza verificare le modifiche già committate.
