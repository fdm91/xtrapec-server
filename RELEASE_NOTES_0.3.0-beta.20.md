# XtraPEC 0.3.0-beta.20 — Affidabilità e impostazioni compatte

24/11/2026 — development preview, derivata da beta.19 verificata SHA-256. Migrazione additiva `018_reliability`. Nessun deploy o pubblicazione.

## IT
- Preferenze e Amministrazione: una sola card/titolo/padding per sezione; LDAP direttamente nel pannello, nessun secondo Configura; conservazione form alla chiusura, blocco modifica fino al caricamento.
- PostgreSQL: indici B-tree di liste, audit e ricevute; GIN full-text con dizionario simple e lunghezze limitate; ricerca precedente preservata; cursore API ordinato per data e UUID, total esatto, UI numerata ancora offset. Migrazione da verificare su clone prima di produzione.
- Monitoraggio amministrativo e verifica audit HMAC per eventi nuovi, storico non sigillato. Non append-only, non rileva cancellazioni. Lock di sessione PostgreSQL tra worker, una replica obbligatoria.
- PEC: MIME RFC822 byte-exact nei casi supportati, inoltro opzionale EML originale, controllo CA/CRL corrente offline configurabile (non prova del gestore o del tempo storico), ricorrelazione a lotti delle ricevute già indicizzate con simulazione predefinita; nessun reinvio. Condizioni dominio mittente/destinatario per regole spam; niente motore reputazionale.
- Benchmark sintetico SQLite 500k PEC/15k utenti e quattro lettori; script di verifica restore offline predisposto. Non equivalente a stress test API/PostgreSQL o restore reale. Consultare QA, guide e policy v2.4. Restano collaudi completi, lockfile/build, test guasti/ACL/provider e sicurezza prima di RC1.

## EN
- Preferences and Administration use one card, heading and padding per disclosure; LDAP directly visible without a second Configure action, edit gated on successful load, state retained when closed.
- B-tree indexes, bounded PostgreSQL GIN word search with simple dictionary, existing substring search preserved; date/UUID API cursor with exact authorized total; numbered UI remains offset-based. Clone migration and measurement pending.
- Admin monitoring and per-event HMAC audit integrity; historic events remain unsealed, not append-only or deletion-proof. PostgreSQL session lock serializes workers; single replica required.
- Exact nested RFC822 bytes where supported, optional original EML forwarding, opt-in current-time offline CA/CRL checks (not provider or historical validity), bounded dry-run receipt reconciliation with no replay; sender/recipient domain rules, no reputation engine.
- Disposable SQLite 500k/15k benchmark and four readers; offline restore verifier provided, not run here. See QA, bilingual guides and design policy 2.4. Full build, lockfile, PostgreSQL, real provider/failure/ACL and security gates remain open before RC1.
