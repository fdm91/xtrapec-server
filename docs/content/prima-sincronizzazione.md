# Prima sincronizzazione: messaggi preesistenti

Questa opzione è **obbligatoria durante la creazione di una nuova casella PEC**. Si imposta in `Caselle PEC → Aggiungi casella → Prima sincronizzazione`. La scelta viene fissata per quella casella e non viene rielaborata nelle sincronizzazioni future.

## Modalità amministrative

| Opzione | Messaggi già presenti | Nuovi messaggi |
|---|---|---|
| **Tutti come gestiti** | `Gestita` | `Da gestire` |
| **Gestiti fino a una data** | `Gestita` soltanto se ricevuti entro il giorno impostato (incluso) | `Da gestire` |
| **Nessuno come gestito** | `Da gestire` | `Da gestire` |

La modalità con data confronta **IMAP INTERNALDATE** del provider in fuso **Europe/Rome**. Include l'intera giornata selezionata, anche quando è previsto il cambio dell'ora legale. Non utilizza l'header MIME `Date`, che può essere arbitrario o inesatto.

## Come evita di classificare male le nuove PEC

1. Il worker esegue `SELECT` in modalità **read-only** sulla cartella IMAP scelta, predefinita `INBOX`.
2. Acquisisce e salva nel database, **prima di scaricare alcuna mail**, `UIDVALIDITY` e `UIDNEXT - 1`. La coppia identifica il confine dello storico al momento dell'accesso iniziale.
3. Importa gli UID storici a gruppi di 100. Ogni messaggio, stato interno, percorso EML, cursor UID e relativi eventi audit sono salvati nello stesso commit database.
4. Un riavvio del worker riprende dal cursore; non acquisisce una nuova fotografia dello storico e quindi non include i nuovi UID sopraggiunti.
5. Completato lo storico, le PEC nuove mantengono `Da gestire`. Nessuna sincronizzazione successiva riapplica la policy iniziale.

Le specifiche IMAP [RFC 3501](https://www.rfc-editor.org/rfc/rfc3501.html) e [RFC 9051](https://www.rfc-editor.org/rfc/rfc9051.html) definiscono UIDNEXT e UIDVALIDITY.

## Audit e avanzamento

Il pannello Caselle PEC mostra `in attesa`, `in corso` o `completata`, oltre ai conteggi importati e marcati gestiti automaticamente. Nell'audit sono generati `mailbox.created`, `mailbox.initial_sync_snapshot`, `message.ingested`, `message.initial_auto_managed` (quando applicabile) e `mailbox.initial_sync_completed`.

## Anomalie e recupero

- **UIDVALIDITY cambiato durante il primo import:** il worker interrompe la procedura per evitare di associare a una nuova generazione UID un confine precedente. Richiede diagnosi e intervento amministrativo guidato; la 0.2.0 non fornisce ancora un comando automatico di reset sicuro.
- **Messaggio oltre `MAX_MESSAGE_BYTES`:** il worker non lo scarta, non avanza oltre quell'UID e mostra un errore. Verificare lo spazio su disco, fare backup e aumentare il limite solo se sostenibile.
- **Messaggio eliminato sul provider mentre viene importato:** un UID non più recuperabile può essere saltato, ma il worker non effettua l'eliminazione.
- **Errore di rete/credenziali:** la sincronizzazione non viene dichiarata conclusa. Le credenziali vanno corrette attraverso procedure amministrative, senza inserirle nei log.

!!! warning "Non cambia la casella sul provider"
    *Gestita* è uno stato del database XtraPEC. La sincronizzazione non sposta i messaggi, non li cancella e non cambia l'attributo IMAP `\\Seen`.
