# XtraPEC 0.3.0-beta.6 - Release notes / Note di rilascio

**24 novembre 2026 | Beta di sviluppo, non stable; build Docker e test visuali non ancora confermati.**

## Italiano

### Interfaccia, esperienza operatore

- Nuovo contratto del design system in `docs/UX_UI_DESIGN_SYSTEM.md`: token per spaziature, gerarchia tipografica, componenti condivisi, pulsanti con semantica chiara e regole obbligatorie di riutilizzo. Nuove classi in `frontend/src/styles/tokens.css` e `components.css`, mantenendo il foglio storico per retrocompatibilità. La revisione dell'intero foglio storico e dei breakpoint resta progressiva.
- Etichette colorate con fondo scelto dall'utente e testo bianco/nero in base al miglior contrasto WCAG. Stessa rappresentazione nei messaggi, nel dettaglio e nella gestione etichette. Test automatico con 13 campioni cromatici.
- Menu contestuale **Azioni** su ogni riga PEC, barra selezione attiva fin dalla prima PEC (non occorrono due selezioni). Gestione stato, spam, etichette, EML, storico, ricerca conversazione; risposte e inoltri aperti dal dettaglio. I permessi sono ricontrollati server-side.
- Dettaglio messaggio: corpo MIME HTML sanificato e visualizzato in iframe sandbox isolato; alternativa solo testo; HTML remoto, form, script e tracking bloccati. Il file EML originale rimane invariato e scaricabile. Fidelita visiva diversa da Outlook per email con risorse remote o CSS non autorizzato.
- Mittente e oggetto presentati senza prefissi di trasporto PEC, senza modificare i dati originali; ricerca dei messaggi con oggetto correlato attraverso cartelle di ingresso e uscita accessibili.
- In creazione/modifica PEC, checkbox delle stesse credenziali IMAP/SMTP con layout comune e campi username/password SMTP occultati quando ridondanti; server continua a validare le credenziali cifrate.

### Audit e accessi

- Audit della singola PEC con transizione di workflow **Da -> A**, autore, data, nota operatore e CSV per messaggio. Esportazione amministrativa con filtro per utente e fino a 100 caselle selezionate; controllo autorizzazioni prima dell'accesso ai dati.
- Assegnazione permessi per casella: lista paginata dei gruppi e utenti già autorizzati, ricerca server-side dei nuovi utenti/gruppi, modifica e revoca dirette. Nessun caricamento in massa di directory LDAP da 15.000 utenti.
- Azioni singole e massive limitate ai permessi effettivi per casella. Modifica di stato *Gestita* sempre con conferma esplicita e nota non vuota validata dalle API; ripristino a *Da gestire* supportato.

### Compatibilità e sicurezza

- Migrazione DB più recente: **`007_shared_labels`** (già prevista dalla beta.5); questa beta NON introduce nuove tabelle. Preservare schema, identità, EML, UID IMAP, credenziali e Fernet.
- Stack Portainer esistente `xtrapec`, volumi fisici verificati `megapec_postgres_data` e `megapec_mail_data` collegati come external; **non** creare uno stack nuovo, non rigenerare Fernet, non usare `down -v`, non scalare il worker.
- QA locale: **69/69 test Python/SQLite superati** con LDAP stub solo nel test; migrazione SQLite 001->007, test contratto CSS, label contrast, i18n IT/EN e analisi sintattica TSX. **Non verificati** `npm ci`, TypeScript/Vite completo, restore PostgreSQL, UI browser multi-breakpoint, provider PEC, LDAP reale, volume remoto, end-to-end e git publication. Senza tali verifiche, release da mantenere beta non pubblicata.

### Ancora da implementare o collaudare

Sincronizzazione IMAP della cartella Sent e degli archivi multipli con UID distinti; SMTP amministrativo per notifiche e reset password, quote e alert 90%; invii massivi CSV/XLSX con placeholder, coda e controllo errori; notifiche Web Push / Exchange / Graph; assegnazione multipla a gruppi, custom RBAC, LDAP schedulato/nested, firma ricevute PEC, threading e allegati inoltro completi, tuning su grandi dataset; campagna Donate; GitHub/Docker Hub/stable e `docs.xtrapec.it` non pubblicati. I moduli precedenti restano soggetti a test sulla configurazione reale.

## English

**Development beta, NOT stable and NOT publicly published.** New shared CSS design contract, consistent controls, label foreground/background WCAG contrast, per-row Actions menu, batch actions from a single selected message, sandboxed and sanitized HTML PEC preview with text fallback, presentation-only removal of PEC envelope subject/sender prefixes, cross-Inbox/Sent subject-based conversation search, mailbox/user-filtered CSV audit, explicit state transitions from old to new status, and scalable server-side searchable mailbox grants for users/groups. Shared IMAP/SMTP credential form has consistent checkbox spacing and hides redundant SMTP username/password fields.

No schema revision beyond existing `007_shared_labels`; preserve PostgreSQL/EML volumes, existing Fernet key, original MIME and single IMAP worker. SQLite unit tests and static frontend checks passed but actual Docker `tsc -b && vite build`, browser UX, PostgreSQL recovery, and real provider/LDAP integration remain unverified. Do not publish stable or migrate a running stack before backups, restore drill and a preflight validation. Advanced Sent/archive synchronization, administrative SMTP alerts, quotas, bulk PEC sending, push/Graph, and automated public release remain unfinished.
