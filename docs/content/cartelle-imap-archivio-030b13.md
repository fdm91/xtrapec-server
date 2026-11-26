# Cartelle IMAP, Sent e archivio esterno — beta.13

## Configurazione casella e cartelle

Alla creazione di una PEC, nella sezione **Cartelle IMAP**, con host/porta/protezione TLS/username/password disponibili, il tasto **Rileva cartelle** esegue `LIST` in sola lettura. Per ciascuna cartella scegliere *Posta in arrivo principale*, *Posta inviata*, *Posta in arrivo con etichetta*, *Non sincronizzare*. È possibile creare un'etichetta personale della casella con il nome della cartella remota; le etichette non sostituiscono gli EML. Dopo la prima importazione non si cambia la cartella primaria in autonomia, per proteggere il cursore INBOX: la riconfigurazione richiede migrazione assistita.

La cartella Sent è sempre posta inviata: nessuno stato `gestita/non gestita`, nessuna assegnazione agli operatori come posta inbound. Lo storico importato non ha un autore noto. Solo gli invii effettuati dall'app conservano l'utente realmente autenticato che ha inviato. La direzione e gli identificativi originali sono conservati; non cambiare mai UIDVALIDITY alla cieca.

## Archivio PEC separato dal provider

L'**Archivio PEC esterno** non è una cartella IMAP del server principale: è un accesso **separato**, al massimo uno per casella principale, con hostname, TLS/porta (tipicamente IMAPS 993), username, password e cartelle selezionate. Non c'è SMTP nell'archivio. La password è cifrata a riposo e nascosta nelle risposte API. Ogni cartella dell'archivio usa namespace UID, snapshot e percorso EML dedicati. Non attivare fino a selezione delle cartelle e test di credenziali validi. La modifica dell'identità IMAP con dati storici è bloccata in sicurezza per evitare di interpretare UID di account diversi come identici.

Le precedenti cartelle denominate “Archivio” sono conservate e rimangono *sottocartelle IMAP della PEC principale*; per collegare un archivio esterno serve creare la configurazione separata. Non viene spostata, cancellata o rietichettata automaticamente posta preesistente.

## Occupazione e QUOTA

Dopo una richiesta quota, l'API interroga `GETQUOTAROOT`/`QUOTA` e, se necessario, `GETQUOTA` su root segnalate dal server. Se il provider non restituisce un valore valido, compare “Quota non disponibile via IMAP”. Un altro client potrebbe ottenere il dato da un endpoint proprietario non ancora integrato; **nessuna percentuale è inventata**. Il valore effettivo va confermato su `@pec.it` con un account di prova e un confronto con il provider.

## Sicurezza e collaudo

Disabilitare sincronizzazione/worker e congelare gli invii durante il backup coerente DB+EML; testare il restore isolato e migrazione PostgreSQL su clone. Sent importata non deve essere gestibile; archivio esterno non deve generare notifiche di nuova PEC storica. Configurazione e discovery sono amministrative. Conservare la Fernet key, evitare reset UID e `down -v`.
