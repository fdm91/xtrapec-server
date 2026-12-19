# XtraPEC Server 1.1.0

## Italiano

In Enterprise, la lista delle PEC segnala i commenti interni non letti e apre la discussione sul primo commento da leggere. Il menu Azioni permette di scrivere un commento senza aprire il dettaglio della PEC. La discussione conserva i permessi di lettura della PEC.

Il dettaglio distingue la posta ordinaria dalle buste PEC riconosciute. Lo scudo verde identifica una busta PEC riconosciuta, quello rosso la posta ordinaria. Il colore indica il tipo di messaggio e non attesta la validità della firma. I trasporti anomali e i dati insufficienti mantengono un avviso testuale. Da Inviate sono disponibili Rispondi e Rispondi a tutti per gli operatori con permesso di invio.

In **Amministrazione → Antispam**, abilita il filtro e il punteggio. La soglia iniziale è 6. Per l'indirizzo originale scegli **Indirizzo del mittente** nelle regole. In **Amministrazione → Gateway push Android** configura l'origine HTTPS e il client Firebase, poi verifica il gateway. La cancellazione dal provider è sospesa se manca il monitoraggio disco, la misura è scaduta o l'uso supera il 95%. [Guida operativa](docs/ADMIN_1.1.0.md). La lettura di un messaggio è compatibile con la correzione IMAP. I conflitti legati a collegamenti o modifiche operative richiedono ancora una verifica.

Prima dell'upgrade, creare e verificare un backup. Lo schema di questa candidata è `041_admin_controls`. Consultare il [manuale di aggiornamento](docs/content/it/upgrade.md).

## English

In Enterprise, the mail list shows unread internal comments and opens the discussion at the first unread comment. Write a comment directly from the Actions menu. Discussion access follows message read permissions.

The reader distinguishes ordinary mail from recognized PEC envelopes. The green shield identifies a recognized PEC envelope and the red shield indicates ordinary email. The colour describes the message type and does not attest signature validity. Anomalous or insufficient evidence retains a text label. Users with send permission can reply or reply all from Sent.

Enable filtering and scoring under **Administration → Spam filtering**. The initial threshold is 6. Choose **Sender email address** to match the original address in rules. Set the HTTPS origin and Firebase client under **Administration → Android push gateway**, then check readiness. Provider deletion pauses when disk monitoring is absent, stale or above 95% usage. [Operations guide](docs/ADMIN_1.1.0.md#english). Reading a message keeps it eligible for IMAP correction. Conflicts involving links or operational changes still require review.

Create and verify a backup before upgrading. The schema for this candidate is `041_admin_controls`. See the [upgrade guide](docs/content/en/upgrade.md).
