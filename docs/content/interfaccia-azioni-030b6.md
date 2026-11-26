# Interfaccia PEC, azioni e tracciabilità - beta.6

Questa versione e una **beta di sviluppo da collaudare**. Usare un ambiente di prova prima di aggiornare una casella importante.

## Elenco e dettagli

L'oggetto e il mittente sono mostrati senza gli incapsulamenti testuali di trasporto PEC; il dato originale non viene modificato. Le etichette sono riempite con il colore scelto e adottano testo nero o bianco per contrasto. Ogni riga offre il pulsante **Azioni**; il pulsante resta disponibile quando non sono selezionate altre PEC. Una o più PEC possono essere selezionate con checkbox, avviando azioni per il set selezionato.

Quando disponibile, il dettaglio mostra il corpo HTML originale estratto dal MIME in un iframe con contenuto sanificato, privo di script, form e accesso a risorse remote. Il comando **Solo testo** offre un'alternativa. Gli allegati e l'EML non vengono alterati. La visualizzazione di link e layout complessi potrebbe differire dai programmi desktop che caricano contenuti esterni.

Per una PEC in arrivo con permesso di gestione, **Segna gestita** richiede nota operatore e conferma; e possibile anche riportarla a **Da gestire**. Gli utenti con sola lettura/scaricamento non hanno il permesso di modificare stati o etichette. Le ricevute tecniche non hanno stato di lavorazione.

## Conversazioni e audit

Nel dettaglio, **Cerca nella conversazione** individua PEC con lo stesso oggetto normalizzato tra ingresso e uscita **autorizzati**. Il matching per oggetto non garantisce che tutte siano effettivamente nello stesso thread; non sostituisce Message-ID / In-Reply-To / References.

**Storico azioni** mostra chi, quando, quale evento e, per gli stati, `Da -> A`. La voce **Esporta audit PEC** produce un CSV del messaggio. L'amministratore può esportare eventi filtrati per utente e una o più caselle; la risposta API ricontrolla i permessi e limita i risultati.

## Design condiviso

Il contratto interno e `docs/UX_UI_DESIGN_SYSTEM.md`: riutilizzare i componenti e i CSS; non ridefinire card, form o pulsanti per ciascuna schermata. Documentare ogni cambiamento UI in IT e EN. Una nuova funzionalità senza localizzazione e documentazione blocca la release.

## Non ancora disponibili

Cartelle IMAP Sent/archivi multipli, SMTP delle notifiche, quote/alert 90%, invio massivo CSV/XLSX, Web Push/Graph/Exchange, regole complete per grandi OU LDAP e pubblicazione delle immagini Docker sono in roadmap. La beta.6 non li dichiara implementati.
