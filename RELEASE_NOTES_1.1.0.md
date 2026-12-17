# XtraPEC Server 1.1.0

## Italiano

In Enterprise, la lista delle PEC segnala i commenti interni non letti e apre la discussione sul primo commento da leggere. Il menu Azioni permette di scrivere un commento senza aprire il dettaglio della PEC. La discussione conserva i permessi di lettura della PEC.

Il dettaglio distingue la posta ordinaria dalle buste PEC riconosciute. Lo scudo verde richiede una firma verificata con gli ancoraggi PEC e le revoche configurate. Lo scudo rosso indica una busta riconosciuta ancora da verificare. Da Inviate sono disponibili Rispondi e Rispondi a tutti per gli operatori con permesso di invio.

Le liste antispam locali si configurano in Amministrazione → Antispam. La lettura di un messaggio è compatibile con la correzione IMAP. I conflitti legati a collegamenti o modifiche operative richiedono ancora una verifica.

Prima dell'upgrade, creare e verificare un backup. Lo schema di questa candidata è `040_discussion_reads`. Consultare il [manuale di aggiornamento](docs/content/it/upgrade.md).

## English

In Enterprise, the mail list shows unread internal comments and opens the discussion at the first unread comment. Write a comment directly from the Actions menu. Discussion access follows message read permissions.

The reader distinguishes ordinary mail from recognized PEC envelopes. A green shield requires a signature verified with configured PEC trust anchors and revocation material. A red shield identifies a recognized envelope awaiting verification. Users with send permission can reply or reply all from Sent.

Configure the local spam lists under Administration → Spam filtering. Reading a message keeps it eligible for IMAP correction. Conflicts involving links or operational changes still require review.

Create and verify a backup before upgrading. The schema for this candidate is `040_discussion_reads`. See the [upgrade guide](docs/content/en/upgrade.md).
