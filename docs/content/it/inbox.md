# Leggere, cercare e organizzare PEC

Destinatari: lettori, operatori e manager delle caselle autorizzate. La lista In arrivo contiene PEC già sincronizzate, non interroga il provider in tempo reale. Inviate comprende sia invii XtraPEC sia storico importato. L'apertura della lista o del messaggio non cambia automaticamente lo stato di gestione né il flag IMAP Seen sul provider.

## Orientarsi fra le liste

Apri **In arrivo** per comunicazioni ricevute e **Inviate** per quelle spedite. Le righe mostrano mittente/destinatari, oggetto, data, etichette e stato pertinente; se disponibile il nome in rubrica viene mostrato insieme alla rappresentazione dell'indirizzo. La riga può mostrare assegnazioni o blocco risposta. Apri la riga per il dettaglio; la checkbox seleziona per operazioni massive senza sostituire la lettura. Su smartphone le informazioni possono essere disposte in schede.

## Filtri: guida campo per campo

Apri **Filtri**. I campi standard aggiornano la selezione e riportano alla prima pagina. I campi nella sezione **Filtri avanzati** si applicano con **Applica filtri**; chiudere il dialog non è necessariamente applicare i campi avanzati. Reimposta filtri avanzati azzera quella sezione: verifica ancora i filtri standard.

| Controllo | Uso e risultato |
|---|---|
| Cerca messaggi | Cerca in oggetto, mittente, destinatari e corpo testuale; non è ricerca nel testo di PDF o file allegati. Il server considera al massimo 200 caratteri di query. |
| Filtra casella | Tutte le caselle autorizzate oppure una specifica. È il primo criterio per ridurre i risultati. |
| Stato messaggio (arrivo) | Tutti gli stati, Da gestire, Gestite, Spam; Da assegnare è disponibile per manager con caselle controllate. |
| Filtro stato spedizione (inviate) | Tutti, Invio in corso, Inviata (SMTP), Accettata, Consegnata, Errore recapito, Esito incerto, Errore SMTP, Invio parziale. |
| Data dal / Data al | Giornate inclusive nel fuso Europe/Rome. Puoi impostare un solo estremo; usa un intervallo breve per ricerche ampie. |
| Etichetta | Filtra per una specifica etichetta esistente. Il nome uguale in due caselle non significa lo stesso ID; in caso di dubbio seleziona prima la casella. |
| Mostra le ricevute tecniche in Posta in arrivo | Include anche le ricevute riconosciute normalmente escluse; per cercare ricevute usa Tutti gli stati, perché i filtri workflow le escludono. |
| Modalità ricerca | Contiene testo: cerca sottostringa; Ricerca per parole: usa le parole indicizzate. Non è ricerca semantica e non garantisce stemming o correzione ortografica. |
| Mittente / Destinatario / Oggetto | Criteri di sottostringa distinti, fino a 150 caratteri ciascuno. Si combinano con gli altri criteri. |
| Etichette presenti | Indifferente, Con etichette, Senza etichette; Senza etichette non è compatibile con una specifica etichetta. |
| Origine invio (solo Inviate) | Tutte, Inviate da XtraPEC, Importate dal provider. Utile per distinguere gli invii storici da quelli con autore applicativo. |

La ricerca per sottostringa su campi cifrati esamina un insieme limitato di candidate (25.000). Una ricerca troppo ampia può chiedere di restringere il periodo/casella; non concludere che non esista una PEC soltanto perché una ricerca è stata rifiutata. La ricerca per parole usa indici ciechi e non corrisponde al full-text search tradizionale. La paginazione è lato server: la pagina successiva cambia il sottoinsieme visibile.

## Esempi di ricerca

**Pratica ricevuta in un intervallo preciso:** in arrivo, casella Ufficio, date 01/11–15/11, cerca `P-104` con Contiene testo. Se troppi risultati aggiungi Mittente. Se conosci parole complete dell'oggetto prova Ricerca per parole. Premi Applica filtri dopo i campi avanzati. Verifica oggetto e mittente effettivi nel lettore: un codice può comparire nel corpo di altre PEC.

**Pratiche non classificate:** seleziona Da gestire, apri Filtri avanzati > Etichette presenti > Senza etichette, applica. Il risultato non significa automaticamente non lette; indica PEC con stato operativo e assenza di etichette.

**Ricevuta non associata:** vai in arrivo, scegli la stessa casella dell'invio, Tutti gli stati, abilita ricevute tecniche, restringi date e cerca l'oggetto/indirizzo pertinente. Controlla la ricevuta nel dettaglio. Non creare un collegamento manuale inventato né ripetere la PEC solo perché non appare nel dettaglio di Inviate.

**Invio eseguito fuori XtraPEC:** in Inviate seleziona la casella, Origine invio > Importate dal provider, date e destinatario. L'assenza del nome operatore è normale per lo storico importato; non attribuirlo al proprietario attuale.

## Azioni sulla singola PEC

| Azione | Effetto |
|---|---|
| Segna gestita | Chiede nota operatore obbligatoria e conferma; cambia stato condiviso, non cancella l'originale. |
| Segna non gestita | Riapre lo stato operativo con esecuzione diretta. Verifica che la riga compaia in Da gestire. |
| Segna spam | Cambia stato operativo spam; non è cancellazione IMAP e non configura da sola una regola antispam. |
| Aggiungi/Rimuovi etichetta | Seleziona un'etichetta autorizzata; modifica la classificazione, non l'EML. |
| Scarica EML | Scarica l'originale se hai il diritto download; non equivale a modificare o inoltrare. |
| Assegnazioni / presa in carico | Dipende da modalità e grant; consulta [collaborazione](collaboration.md). |

Ricevute tecniche e PEC inviate non hanno gli stessi stati workflow delle PEC operative in arrivo. Se il comando manca verifica direzione, tipo, stato e permesso. La nota di gestione può arrivare a 2.000 caratteri; non inserire password, dati non pertinenti o contenuti integrali della PEC.

## Operazioni massive

1. Restringi il filtro alla casella o pratica interessata. Seleziona le checkbox delle righe necessarie, oppure Seleziona tutte le PEC della pagina. La selezione riguarda **solo la pagina corrente**; cambiando pagina, ricerca o filtro viene azzerata.
2. Controlla il conteggio e apri Azioni massive. L'azione è disponibile soltanto se compatibile con tutta la selezione (diritti e tipo di PEC). Per una singola riga usa Azioni PEC o il menu di riga.
3. Per Segna gestite inserisci la nota e conferma; per etichette scegli una disponibile per tutte le caselle selezionate. Segna non gestite/spam sono azioni dirette: verifica prima la selezione. Non assegnano automaticamente la pratica a un altro utente.
4. Attendi l'esito, aggiorna la lista e controlla lo stato. Il backend valida la selezione; una PEC non autorizzata o non più idonea può bloccare l'operazione. Non ripetere indiscriminatamente su una selezione più ampia.
5. Per esportare, usa Scarica EML selezionati (ZIP): massimo 50 messaggi e 100 MiB di originali per richiesta. Tutti gli EML devono esistere ed essere autorizzati. Riduci la selezione se supera il limite. Non aggirare i diritti richiedendo file per ID.

Se non trovi una PEC, ripristina stato e filtri, verifica ricevute tecniche e origine, controlla intervallo/ora, grant e sincronizzazione. Il pulsante Aggiorna ricarica i dati del portale; non è un comando per forzare l'IMAP. Vedi [lettore](operator-reader.md) e [assistenza](operator-support.md).

## Badge Rifiutata nella lista

In una casella controllata l’amministratore o manager autorizzato vede Rifiutata al posto di Non assegnata quando la motivazione corrente è disponibile. Il badge Risposta può rimanere visibile insieme: non significa che la PEC sia Gestita. Aprire Da assegnare e leggere il motivo passando sul badge, con Tab o con tocco; poi riassegnare. Non esiste un nuovo filtro Rifiutata: usare Da assegnare. Vedere [rifiuti](assignment-rejection.md).
