# XtraPEC 0.3.0-beta.13 — cartelle IMAP, Sent e archivio esterno

**24 novembre 2026 — development beta, non approvata per il deploy automatico.**

## Novità

- Elenco delle cartelle IMAP tramite `LIST` in creazione casella e nella modifica; scelta esplicita INBOX primaria e Sent, altre cartelle come posta in arrivo con etichetta automatica opzionale. Le mappature extra hanno UIDVALIDITY e cursori propri e non mutano lo stato della INBOX già importata.
- I messaggi importati da **Sent** sono posta inviata, **senza stato gestita/non gestita**. Per lo storico legacy l'operatore resta ignoto; per invii effettuati da XtraPEC si mantiene la `created_by_id` già registrata. La UI mostra l'attribuzione solo se verificabile e non scrive utenti inventati sugli EML importati.
- Archivio PEC esterno: **massimo uno per casella**, IMAP/TLS, host/porta/username/password dedicati; nessun SMTP. Discovery e mapping propri, cursori distinti, deduplica per SHA-256 del contenuto originale. Credenziali cifrate con la Fernet key preesistente e mai restituite via API. Le vecchie cartelle `kind=archive` restano nello stesso account IMAP, ora trattate come sottocartelle inbound: nessuna conversione distruttiva.
- QUOTA: parser corretto per leggere le risposte IMAP `QUOTAROOT` e `QUOTA` separate e fallback `GETQUOTA`. Non presume che i provider `@pec.it` non siano supportati, ma se il server non fornisce misure valide la GUI mostra “Quota non disponibile via IMAP” senza inventare valori.
- Interfaccia in italiano e inglese; controllo autorizzazioni backend su configurazione e modifica sorgenti, audit delle modifiche, timestamp e conteggi per cartella.

## Migrazione

`013_imap_sources_archive` dopo `012_email_preferences_quota_jobs`: tre tabelle per l'account di archivio esterno e suoi UID, un collegamento `label_id` aggiuntivo per `mailbox_folders`. Non altera UID o percorso EML esistenti e NON migra automaticamente la sorgente “archive” delle beta precedenti.

## Quality assurance verificata

- 141/141 test backend su SQLite isolato, includendo 11 nuovi test su QUOTA, discovery, Sent, etichette, account esterno, isolamento storico e ACL.
- Test upgrade Alembic 012→013 su SQLite con utente, casella, messaggio e cartella preesistenti: dati storici invariati.
- Parsing Python, check IT/EN, sintassi Compose e ZIP/checksum eseguiti; gli esiti dettagliati sono nel rapporto QA.

## Limitazioni / release gate

**Nessun test reale IMAP Aruba/pec.it, nessun restore PostgreSQL+EML, nessuna prova browser HTTPS o provider archivio, nessuna build Docker/TypeScript completa in sandbox.** Il registry npm non permette di generare un package-lock verificabile in sandbox. Usare `npm ci` solo con un lockfile generato e controllato sul build host; aggiungerlo al repository per una release pubblica riproducibile. Il test di quota sul provider reale è ancora necessario: non è garantito che il provider esponga `QUOTA` allo stesso modo di altri client.

Prima di qualsiasi deploy: freeze invii, stop soltanto worker, backup coerente PostgreSQL+EML e restore isolato, test migrazione su clone PostgreSQL, build immagini, preflight senza worker e successiva riattivazione di un solo worker. Non ruotare Fernet, non fare `down -v`, `prune`, downgrade DB o reset di UID.
