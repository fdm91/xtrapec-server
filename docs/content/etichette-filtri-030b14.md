# Etichette IMAP, filtri e colori — beta.14

**Etichette automatiche.** La cartella IMAP `INBOX.Contratti` viene associata all'etichetta `Contratti`. Ogni nuova etichetta ottiene un colore casuale tra tonalità distinte dalla palette blu/ciano dell'interfaccia, senza ripetizioni nella stessa PEC finché ci sono colori disponibili. In **Etichette e regole**, un manager può cambiare il colore con il selettore e il comando **Salva colore**.

**Messaggi storici.** Se l'etichetta era stata creata nella beta.13 con il nome completo, usare **Caselle PEC → Impostazioni → Cartelle IMAP e classificazione → Ricollega etichette**. Il comando corregge soltanto etichette chiaramente automatiche senza collisioni e ricollega fino a 500 messaggi già indicizzati alla volta. Ripetere finché il conteggio diventa zero; non resetta i cursori. Per le PEC non ancora importate occorre attendere la sincronizzazione ordinaria. Una collisione con un'etichetta manuale richiede revisione amministrativa, non un'unione distruttiva.

**Filtri della posta.** In **In arrivo** e **Inviate** selezionare la casella, lo stato, l'intervallo date, la lettura e l'**etichetta**. In *Filtri avanzati*, filtrare per mittente, destinatario, oggetto, presenza/assenza di etichette; nelle inviate è disponibile anche l'origine `XtraPEC` o `Provider`. I filtri sono applicati dal server ai soli messaggi autorizzati e prima della paginazione. La lista Bozze supporta ora ricerca, casella e presenza allegati; la lista Campagne ricerca, casella e stato. Audit, Utenti e Rubrica mantengono i filtri già dedicati.

**Layout.** Le impostazioni di mappatura cartelle e archivio esterno utilizzano le stesse card, margini, campi e pulsanti delle altre sezioni. I pulsanti "Rileva cartelle della PEC" e "Rileva cartelle archivio" agiscono su connessioni diverse.

**Nota:** beta di sviluppo, non deployata automaticamente; la verifica di layout reale su browser e dei provider rimane obbligatoria.
