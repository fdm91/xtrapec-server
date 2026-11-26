# Scrivere, rispondere e inoltrare

Prerequisiti: account abilitato, casella attiva, diritto di invio per nuova PEC e inoltro oppure diritto di risposta per una risposta circoscritta. Verifica la policy di composizione per CCN e firme. Non inviare dati reali in demo o in un ambiente di test. Gli esempi `example.invalid` non sono indirizzi utilizzabili per la consegna.

## Nuova PEC: compilare ogni campo

1. In arrivo o Inviate seleziona la casella pertinente e premi **Nuova PEC** (se disponibile). Il composer è un dialog: aprirlo non invia nulla e non crea da solo una bozza vuota.
2. **Da quale casella:** scegli il vero mittente tra le caselle autorizzate e attive. Verifica anche l'indirizzo; il nome della casella è soltanto una descrizione. Cambiando casella possono cambiare firma, destinatari consentiti e policy CCN.
3. **A:** inserisci i destinatari principali. Conferma ciascun indirizzo nel controllo destinatari; controlla che diventi un elemento distinto. Il campo può proporre contatti salvati; seleziona il vero indirizzo, non soltanto il nome. Ricontrolla eventuali separatori e rimuovi duplicati o indirizzi estranei.
4. **CC:** destinatari che ricevono copia visibile agli altri. **CCN:** destinatari nascosti, se consentiti dalla policy effettiva. La funzione CCN non realizza una campagna individuale. Non usare CC/CCN per inviare a centinaia di soggetti un unico messaggio senza una valutazione di riservatezza e procedure autorizzate.
5. **Oggetto:** obbligatorio nell'interfaccia, massimo 998 caratteri. Usa un riferimento breve e riconoscibile, ad esempio `Pratica P-104 - trasmissione documenti`. Evita dati personali superflui nell'oggetto: può apparire in metadati e notifiche.
6. **Corpo:** scegli Solo testo o HTML. Inserisci il testo utile e controlla il risultato. La modalità HTML è un editor di codice con comandi di formattazione, non un WYSIWYG. L'anteprima si aggiorna dopo circa 350 ms; script, contenuti attivi, form e immagini remote non sono ammessi. L'input ha un limite di 200.000 caratteri; la conversione HTML → testo richiede conferma e perde la formattazione. Non aggiungere immagini o link di tracciamento.
7. **Firma:** scegli una firma disponibile o Nessuna firma quando consentito. Se è imposta una firma amministrativa, il selettore è bloccato e non puoi sostituirla. I placeholder di anagrafica sono valorizzati secondo l'utente e la policy; controlla l'anteprima. Una firma nel corpo non è una firma digitale di certificazione. Non duplicare manualmente una firma già aggiunta dall'applicazione.
8. **Allegati:** scegli i file, controlla nome, contenuto, versione e destinatari autorizzati. Il servizio di invio singolo consente fino a cinque file, ciascuno massimo 20.000.000 byte e totale massimo 100.000.000 byte; provider, proxy e altri limiti possono essere più restrittivi. Il MIME codificato può essere più grande dei file. Non rinominare un file per eludere un limite.
9. Prima di inviare controlla di nuovo mittente, A/CC/CCN, oggetto, corpo, firma e allegati. Se manca qualcosa, usa Salva bozza e controlla lo stato di salvataggio. Una bozza salvata non è una PEC spedita.
10. Premi il comando di invio una sola volta e attendi la risposta. Il flusso ordinario salva/aggiorna la bozza, persiste il tentativo e chiama SMTP nel percorso di invio; **non è la coda delle campagne**. Una risposta lenta o interrotta non prova che il provider non abbia ricevuto il messaggio. Controlla Inviate e le [ricevute](receipts.md), senza duplicare il tentativo.

## Rispondere al mittente

Apri la PEC ricevuta e seleziona **Rispondi**. Il composer propone la casella originale, il destinatario ricavato dall'originale, un oggetto con prefisso di risposta e il testo citato. Rileggi il destinatario vero: una busta certificata può avere un indirizzo di trasporto differente dal mittente originale. Il server verifica il riferimento e l'originale quando richiesto. Con il solo diritto di risposta, il destinatario primario è vincolato e non puoi usare questo flusso per comporre liberamente o inoltrare. Per messaggi storici senza hash, eventuale avviso richiede particolare verifica; non rappresenta una attestazione di integrità.

Se un collega sta rispondendo, il sistema può negare l'apertura o l'invio con un blocco risposta. Non rispondere creando una nuova PEC per aggirarlo. Contatta il collega/manager e riprendi il lavoro dopo aver verificato che il tentativo precedente non sia in corso o incerto. Una risposta confermata può proporre di segnare la PEC gestita: accetta solo se la pratica è davvero conclusa secondo le regole del reparto.

## Rispondi a tutti

Scegli **Rispondi a tutti** quando tutti i destinatari devono ricevere la risposta. Il composer ricostruisce i CC disponibili dal messaggio originale, escludendo gli indirizzi non pertinenti secondo la logica applicativa; non ricostruisce i CCN originali. Verifica sempre chi riceverà i dati: una risposta a un gruppo ampio può diffondere documenti non destinati a tutti. Se vuoi rispondere soltanto al richiedente, usa Rispondi e controlla CC/CCN.

## Inoltrare una PEC

Usa **Inoltra** dal lettore o dal menu della riga se autorizzato. Il campo destinatario parte da compilare e il corpo contiene la citazione; seleziona esplicitamente i destinatari. L'opzione **Includi EML originale con tutti gli allegati** aggiunge l'originale completo, non una semplice copia del testo. Per usarla è necessario poter acquisire l'EML e rispettare i limiti allegati; l'originale può contenere destinatari, documenti e metadati non appropriati per il nuovo destinatario. Se non è necessario inoltrarlo, lascia l'opzione disattivata. Un inoltro è un nuovo invio e non trasferisce automaticamente la validità certificata dell'originale al nuovo destinatario.

## Cosa accade quando l'invio non si conclude

| Situazione | Azione |
|---|---|
| Campo non valido / firma non disponibile | Correggi il campo o chiedi verifica della policy; non tentare di rimuovere la firma imposta. |
| Allegato oltre limite | Riduci o sostituisci i file con autorizzazione; controlla limiti del provider e proxy con l'admin. |
| Sessione o lease scaduta | Riapri la bozza dopo accesso e acquisizione corretta; verifica se è già partita. |
| Timeout durante l'invio | Non premere di nuovo; cerca l'invio in Inviate, verifica con manager/provider. |
| Invio parziale o esito incerto | Non reinviare a tutti; verifica esiti per destinatario. |
| Casella disattivata o permesso revocato | Non cambiare mittente per aggirare il diniego; chiedi indicazioni al manager. |

Per salvare lavoro incompleto vedi [bozze](operator-drafts.md). Per verificare il risultato tecnico vedi [ricevute ed esiti](receipts.md).
