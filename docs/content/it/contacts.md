# Rubrica e conversazioni

## Rubrica personale e condivisa

In Personal è disponibile la rubrica personale. In aziendale il selettore **Tipo rubrica** permette di scegliere Personale e, se abilitata, Condivisa. La rubrica personale è privata al proprietario. La condivisa è una funzione aziendale abilitata dall'admin; i manager autorizzati possono amministrarla nei limiti della configurazione, i normali lettori possono utilizzarla se disponibile. Cambiare tipo rubrica cambia il contenuto mostrato: controlla sempre quale stai modificando. Una voce rubrica non concede diritti sulle caselle o sui messaggi del contatto.

## Creare un contatto da zero

1. Apri **Rubrica** e seleziona il tipo desiderato. Apri Nuovo contatto (su mobile può essere una sezione richiudibile).
2. Inserisci Nome e Indirizzo email, entrambi richiesti. Esempio sintetico: `Ufficio istruttoria` e `istruttoria@example.invalid`. L'indirizzo deve essere sintatticamente valido; l'app non certifica che sia attivo o che appartenga a un gestore PEC.
3. Compila Azienda, Telefono e Note se utili. Le note hanno limite 1.000 caratteri nell'interfaccia. Usa il nome del reparto e solo dati necessari; niente credenziali, chiavi o dettagli riservati superflui.
4. Premi **Salva contatto**. Usa Filtri per cercare nome, indirizzo o azienda e verifica il risultato. Il server limita il termine di ricerca a 120 caratteri. La lista è paginata; non assumere che una pagina mostri l'intera rubrica.
5. Se devi correggere un indirizzo, usa Modifica e salva. Se non serve più, elimina soltanto la voce corretta dopo conferma. Modifica/eliminazione della rubrica non riscrive i messaggi originali o le ricevute esistenti.

## Aggiungere un contatto da una PEC

Nel menu Azioni di una PEC, il salvataggio rapido dei contatti non ancora riconosciuti può essere disponibile per il mittente in arrivo o i destinatari in uscita. Seleziona l'indirizzo effettivo, verifica che sia quello dell'interlocutore e non l'indirizzo tecnico del gestore. Inserisci nome utile e salva nella rubrica appropriata. Un contatto già presente può non essere proposto; una PEC tecnica o la casella propria non è un nuovo interlocutore da aggiungere. Verifica poi Rubrica e la ricerca del messaggio. La risoluzione dei nomi è separata dal contenuto EML.

## Usare suggerimenti e risolvere omonimie

Nel composer digita una parte del nome o dell'indirizzo. La ricerca comprende contatti personali e quelli condivisi abilitati; a parità di indirizzo la voce personale prevale. Per esempio un reparto salvato come «Legale» in condivisa e «Avv. Rossi» nella tua rubrica può apparire con il nome personale. Non significa che l'indirizzo sia cambiato. Se due contatti hanno nome simile ma indirizzi diversi, controlla l'intero indirizzo prima di confermare. Evita di scegliere un suggerimento solo perché appare per primo. Se cambi un contatto dopo aver creato una bozza, riapri la bozza e verifica gli indirizzi già inseriti: non presumere una modifica retroattiva dei destinatari salvati.

## Conversazioni con un contatto

Dalla rubrica o dalle azioni pertinenti di una PEC, apri **Conversazioni con il contatto**. L'elenco cerca messaggi autorizzati con l'indirizzo effettivo e non tutte le comunicazioni di tutte le caselle. Le ricevute tecniche sono escluse dalla ricerca per contatto. Apri il risultato, controlla direzione, casella, oggetto e data; se manca una conversazione, verifica se hai l'ACL o se l'indirizzo usato storicamente era diverso. L'omonimia non rende due indirizzi equivalenti. Per riferimenti e ricevute di una pratica specifica usa il lettore e [ricevute](receipts.md).

## Quando il contatto non appare

| Sintomo | Controllo |
|---|---|
| Non vedo rubrica condivisa | Modalità Personal/Business e attivazione globale; non chiedere permessi amministrativi solo per consultare contatti. |
| Non posso modificare una voce condivisa | Tipo rubrica e diritti di gestione; chiedi al responsabile di aggiornare la voce. |
| Nome diverso tra elenco e originale | Risoluzione rubrica personale/condivisa; controlla l'indirizzo MIME effettivo. |
| Suggerimento assente | Cerca indirizzo e azienda, controlla quale rubrica è attiva e aggiorna dopo salvataggio. |
| Conversazione vuota | Indirizzo esatto, ACL, sincronizzazione, eventuali indirizzi storici diversi. |

Per l'abilitazione amministrativa la richiesta `SharedSettingsIn.enabled` è booleana obbligatoria; disattivare la funzione non equivale a cancellare i contatti. In [modelli API](api-models.md) sono presenti i campi delle richieste di creazione/modifica.
