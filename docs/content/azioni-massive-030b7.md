# Azioni dirette e massive — 0.3.0-beta.7

> **Beta di sviluppo.** Nessuna modifica allo stack in produzione fino al collaudo completo.

## Azioni della singola PEC

Aprire il menu **Azioni** nella riga del messaggio. Le operazioni **Segna non gestita** e **Segna spam** vengono inviate immediatamente alle API: non è necessario selezionare nuovamente il messaggio o confermare in una barra superiore. Per **Segna gestita** è obbligatorio indicare una nota operatore in un unico dialog e confermare lì; l'API rifiuta note vuote. Per aggiungere o rimuovere un'etichetta si sceglie soltanto l'etichetta. I comandi **Rispondi** e **Inoltra** aprono la composizione con i dati del messaggio; storico, conversazione e download EML restano accessibili dal menu.

## Azioni massive

Selezionare più PEC mediante checkbox. La barra compare solo quando almeno un messaggio è selezionato; con più di uno mostra **Azioni massive**. Aprendo il menu, scegliere direttamente Segna gestite, Segna non gestite, Segna spam, Assegna etichetta, Rimuovi etichetta oppure **Scarica EML selezionati (ZIP)**. Non esistono più il vecchio selettore «Azione» e il pulsante «Applica alla selezione».

Le operazioni di modifica compaiono soltanto quando tutte le PEC selezionate sono modificabili dall'utente. Le ricevute tecniche, la posta inviata e l'utente con sola lettura non possono essere modificate. La selezione resta comunque disponibile per il download degli EML accessibili. I permessi vengono sempre riverificati lato API e nessuna modifica parziale viene effettuata se un elemento non è autorizzato.

## Esportazione di più EML

Il download ZIP include massimo **50 PEC** e **100 MiB di EML non compressi**. Per selezioni maggiori dividere in più gruppi. I file sono originali: non cambiano firme, allegati, UID IMAP o flag «letto». Per caselle in modalità controllata i singoli messaggi devono essere già visibili all'utente. L'operazione è tracciata nell'audit.

## Limitazioni

La release è ancora da compilare con TypeScript/Vite e verificare nel browser reale, in PostgreSQL e sul provider PEC prima di distribuirla. Le altre feature della [roadmap](roadmap.md) rimangono pendenti.
