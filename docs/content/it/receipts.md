# Ricevute, esiti e invii incerti

## Tre stati da non confondere

Una PEC inviata da XtraPEC attraversa il trasporto SMTP e, successivamente, gli eventi del sistema PEC del provider. Il software conserva l'EML e correla le ricevute riconosciute quando sono disponibili. L'esito della chiamata SMTP, la ricevuta di accettazione del gestore e la ricevuta di consegna al destinatario sono evidenze diverse. La consegna certificata non indica che una persona abbia letto il messaggio o concluso la pratica.

| Stato tecnico | Interpretazione | Cosa fare |
|---|---|---|
| Invio in corso (`sending`) | Tentativo in elaborazione, esito non ancora determinato | Attendere e controllare Inviate, non inviare di nuovo |
| Inviata (SMTP) (`submitted`) | Accettazione del tentativo SMTP registrata | Cercare ricevuta PEC di accettazione e poi consegna |
| Accettata (`accepted`) | Ricevuta di accettazione associata | Controllare consegna per destinatario |
| Consegnata (`delivered`) | Correlazione di ricevute di consegna | Controllare il dettaglio per destinatario e gli originali |
| Errore recapito (`delivery_error`) | Evidenza di esito negativo correlata | Leggere la ricevuta negativa e verificare l'indirizzo/procedura |
| Errore SMTP (`error`) | Errore registrato nel tentativo | Verificare dettagli e stato presso il provider prima di decidere un nuovo invio |
| Invio parziale (`partial`) | Destinatari con esiti differenti | Non reinviare a tutti; verificare destinatario per destinatario |
| Esito incerto (`unknown`) | Non si può concludere in modo affidabile se SMTP ha accettato | Riconciliare con il provider; non ritentare automaticamente |
| Storico importato (`imported`) | Messaggio acquisito dal provider, autore XtraPEC non attestato | Esaminare le ricevute storiche realmente disponibili |

## Verificare una spedizione passo passo

1. Apri **Inviate**, seleziona la casella mittente e usa l'oggetto, l'intervallo temporale e il destinatario per identificare l'invio esatto. Se ci sono omonimi, verifica data, riferimenti e destinatari effettivi; non basarti solo sull'oggetto.
2. Apri il dettaglio e leggi lo stato di consegna e le ricevute associate. Una PEC con più destinatari può avere ricevute differenti per ciascuno. Consulta il riepilogo per destinatario; non attribuire un'unica ricevuta di consegna a tutti.
3. Leggi il tipo di ricevuta e controlla le informazioni di certificazione. Scarica EML originale e ciascuna ricevuta pertinente se hai diritto di download. Per eventuali controlli di firma, usa la funzione di verifica prevista, quando autorizzata, e leggi l'esito separatamente dalla correlazione. Un'associazione è una relazione tecnica, non una attestazione che la firma, la catena di certificazione e la validità storica siano tutte verificate.
4. Se lo stato è ancora SMTP/accettata, non c'è necessariamente un errore: il worker può non aver ancora sincronizzato o correlato le ricevute. Verifica l'ultimo stato della casella e riprova la consultazione dopo la normale sincronizzazione. Se mancano ricevute, cerca in In arrivo includendo le tecniche e usando Tutti gli stati; l'operazione deve essere autorizzata.
5. Se trovi un esito negativo, conserva il relativo EML e informa il responsabile. Se serve un nuovo invio, deve essere una decisione consapevole, dopo verifica dell'indirizzo e dell'esito precedente, non una replica automatica.

## Esempi: due destinatari, tre casi distinti

| Caso | Evidenza | Decisione operativa |
|---|---|---|
| A e B consegnati | Ricevute associate distinte per A e B | Registrare gli esiti, conservare le ricevute necessarie |
| A consegnato, B con errore | Evidenza positiva A e negativa B | Non inviare di nuovo ad A; verificare B con il responsabile prima di un eventuale nuovo invio |
| A accettato, B incerto | Nessuna evidenza conclusiva su B | Non dedurre mancato recapito di B; verificare il provider |

Esempio sintetico: «Pratica P-104» spedita a `reparto-a@example.invalid` e `reparto-b@example.invalid`. La prima ricevuta riguarda solo A. Anche se l'interfaccia mostra un riepilogo positivo parziale, il lavoro di verifica su B resta aperto. Non chiudere il fascicolo dichiarando che tutti i destinatari hanno ricevuto senza controllare le singole evidenze.

## Ricevute non associate e storico

La correlazione usa metadati e identificativi, non una semplice corrispondenza del testo dell'oggetto. La ricevuta può essere sincronizzata prima dell'originale, appartenere a un invio precedente all'installazione oppure avere dati insufficienti. Non tutti i messaggi che contengono parole «accettazione» o «consegna» sono ricevute tecniche riconosciute. Le ricevute riconosciute non sono normalmente mostrate nell'arrivo operativo e non sono assegnabili o marcabili come una pratica ordinaria.

Per la ricerca apri In arrivo, seleziona la casella, Tutti gli stati, Mostra le ricevute tecniche, restringi date e termini. Verifica l'EML e il riferimento reale del messaggio; se non esiste associazione automatica, chiedi l'analisi del manager/admin. Non creare una nuova PEC per generare una ricevuta sostitutiva. Per gli invii importati l'assenza dell'autore interno è normale; l'originale importato non prova chi ha usato il provider.

## Riconciliare un invio dall'esito incerto

**Non premere Invia di nuovo e non ricreare la campagna.** Conserva la bozza e gli originali disponibili. Raccogli in modo autorizzato casella, orario, ID messaggio, destinatari, classe dell'errore e stato. Controlla Inviate, ricevute disponibili e cronologia. Il manager o l'amministratore deve verificare con il gestore PEC evidenze effettive di accettazione o mancata trasmissione. Solo dopo una conclusione documentata, valuta un nuovo invio per il singolo destinatario che ne ha bisogno. Una disconnessione, timeout o assenza di ricevuta non giustifica un replay. Non cambiare manualmente lo stato tecnico nel database.

## Verifica tecnica e valore documentale

I controlli disponibili sulle ricevute e sugli hash aiutano a identificare anomalie e a conservare evidenza tecnica. La verifica della firma e del trust, ove disponibile e configurata, ha limiti: non garantisce automaticamente validità alla data storica, controllo completo della revoca o conservazione a norma. Per ricevute storiche, verifica le evidenze disponibili; il fatto che un originale non abbia un hash storico non certifica la sua integrità. Conserva gli originali secondo le regole applicabili e coinvolgi il responsabile documentale se occorre una valutazione probatoria. Vedi [sicurezza](security.md).
