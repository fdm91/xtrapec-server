# Dettaglio PEC, allegati e originali

## Aprire e interpretare una PEC

Apri una riga da In arrivo o Inviate. Controlla il riferimento della casella, mittente, destinatari, oggetto e data. Una PEC può essere trasportata in una busta contenente il messaggio originale e dati di certificazione: l'oggetto esterno (per esempio con prefisso POSTA CERTIFICATA) e l'oggetto del contenuto originale possono differire. XtraPEC cerca di rendere leggibile il messaggio interno; non riscrive i byte EML del provider per rimuovere i prefissi. Un nome mostrato dalla rubrica non è una firma digitale né una certificazione dell'identità.

### Corpo, metadati e sicurezza

Il corpo può essere testo o HTML sanificato. Un messaggio senza testo visualizzabile può avere un EML disponibile: non è automaticamente corrotto o privo di contenuto. La protezione HTML non rende sicuro qualsiasi allegato scaricato. Controlla i destinatari, le informazioni di certificazione e la natura del messaggio; un testo che imita una ricevuta non è sufficiente a dimostrare un recapito. Non fidarti di istruzioni ricevute per cambiare coordinate bancarie, comunicare segreti o aprire programmi. Se necessario contatta il mittente attraverso un canale già noto secondo le procedure interne.

## Scaricare i documenti

| Comando | Che cosa ottieni | Quando utilizzarlo |
|---|---|---|
| EML originale | Messaggio originale completo, inclusa la struttura MIME e la busta acquisita | Conservare ed esaminare l'evidenza originale |
| Nome di un allegato | Il singolo file | Lavorare su uno specifico documento |
| Scarica tutti (ZIP) | Archivio degli allegati disponibili di quella PEC | Trasferimento autorizzato di un insieme di documenti |
| Ricevuta associata | EML della specifica ricevuta | Verifica accettazione/consegna o esito negativo |
| Scarica EML selezionati (ZIP) | Più EML originali; massimo 50 e 100 MiB | Esportazione mirata dalla lista |
| Esporta audit PEC | CSV del registro consultabile per quella PEC | Ricostruzione operativa nei limiti delle autorizzazioni |

Il diritto di lettura non implica download. Se i pulsanti mancano o la richiesta è negata, contatta chi gestisce i permessi. L'assenza del file originale o un errore di integrità non si correggono esportando il corpo visualizzato: preserva il messaggio e chiedi una verifica dell'archivio. Non salvare PEC o allegati in cartelle sincronizzate con account personali, dischi pubblici o servizi esterni non autorizzati.

### Procedura di esportazione per una pratica

1. Identifica l'originale ricevuto e l'eventuale risposta inviata nel lettore; controlla gli indirizzi reali e il riferimento pratica.
2. Scarica l'EML originale, le ricevute correlate pertinenti e gli allegati richiesti. Se usi ZIP, verifica che l'archivio contenga i file attesi e che nessun documento appartenga a pratiche estranee.
3. Conserva i file nella cartella aziendale autorizzata, senza modificare l'EML originale. Se serve un PDF di consultazione, distinguilo chiaramente dalla prova originale: una stampa o un PDF del testo non contiene necessariamente tutti i dati di certificazione.
4. Registra nella pratica i riferimenti utili: identificativo messaggio, casella, data, destinatario e tipo di ricevuta. Applica la procedura documentale dell'organizzazione. Non dichiarare conservazione a norma solo perché hai scaricato un file.
5. Controlla che Storico azioni e audit riportino le operazioni che sei autorizzato a vedere. La protezione audit applicativa non attesta da sola la validità giuridica di una ricevuta.

## Conversazione e storico

**Cerca nella conversazione** individua messaggi correlati secondo le informazioni disponibili; un oggetto simile non prova che due PEC appartengano alla stessa pratica. Apri i risultati autorizzati, confronta gli indirizzi e i riferimenti reali. **Storico azioni** mostra eventi operativi pertinenti. Se un collega ha gestito una PEC, verifica la nota e lo stato prima di riaprirla. L'audit è distinto dalla conversazione: registra operazioni, non un nuovo messaggio PEC.

## Problemi frequenti

Se il testo è vuoto ma l'EML è presente, richiedi l'esame con strumenti autorizzati; non caricarlo su servizi web casuali. Se lo ZIP supera il limite o il browser interrompe il download, riduci il gruppo di messaggi e verifica il risultato; un download non riuscito non modifica lo stato operativo. Se non riconosci la ricevuta o sospetti manomissione, non alterare il file; chiedi verifica a chi dispone dei controlli di integrità e delle fonti del provider. Vedi [ricevute](receipts.md).

## Consultare una motivazione di rifiuto

Se autorizzato alla gestione, usa il badge Rifiutata nel dettaglio. Per motivazioni lunghe apri Storico azioni; l’audit resta soggetto a retention. Il testo non è HTML. La PEC può avere una risposta già registrata: leggere lo storico prima di decidere se serve un’ulteriore risposta. Non reinviare automaticamente.
