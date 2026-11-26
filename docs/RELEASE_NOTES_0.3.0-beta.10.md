# XtraPEC 0.3.0-beta.10 — Note di rilascio / Release notes

**24 novembre 2026. STATO: sorgenti di sviluppo, NON deployati, NON pubblicati su GitHub/Docker Hub.** Deriva dai sorgenti beta.9. Nuova migrazione **`010_campaigns_auth`** additiva, senza modifiche agli UID IMAP e ai file EML esistenti.

## Italiano

### Campagne PEC personalizzate

- Nuova pagina **Invii massivi**: import da CSV, XLSX e testo multilinea, fino a 2.000 destinatari, 2 MiB per sorgente e 20 MiB di testo personalizzato generato. Campagne personalizzate con `{{NomeColonna}}` validati su tutte le righe, anteprima delle prime cinque PEC, bozza e conferma separata prima dell'avvio.
- **Una PEC per ciascun destinatario**, con EML e Message-ID individuali. Coda persistente sul worker esistente, pacing minimo amministrativo, pausa, ripresa, annullamento e report CSV per destinatario.
- Invio disabilitato di default. Permessi di gestione per casella applicati a UI, API e worker. Registrazione dell'invio prima della connessione SMTP: esiti incerti e crash non causano retry automatici. Associazione del messaggio al destinatario di campagna per il successivo stato PEC.
- Protezioni su input XLSX/formule, contenuti lunghi e header CSV; export CSV neutralizzato contro interpretazione come formula.

### Autenticazione forte

- Policy MFA/passkey **globale**, **per utente** e **per gruppo** (LDAP e locale) con regole cumulative. Opzioni: facoltativa, TOTP o passkey, solo TOTP, solo passkey, TOTP **e** passkey.
- Enforcement delle policy sul backend a ogni richiesta, challenge di login con verifiche separate TOTP+WebAuthn quando necessario, possibilità di completare l'iscrizione solo in sessione ristretta, controllo revoca ultimo fattore.
- Protezione contro il lockout dell'ultimo amministratore adeguatamente iscritto; configurazione TOTP per account LDAP tramite autenticazione bind della password corrente.

### Compatibilità e test

- Alembic `009_enterprise_ops -> 010_campaigns_auth`: nuove tabelle campagne, destinatari e configurazioni, nuovi campi policy/fattori sulle identità e sessioni; nessun reset del cursore INBOX o delle cartelle Sent/archivi.
- Test backend unitari su SQLite con LDAP stub solo nel test; migrazione a DB nuovo e dati precedenti preservati in prova isolata. Nuova dipendenza `openpyxl==3.1.5` per XLSX.
- **Blocchi:** nessuna compilazione TypeScript/Vite integrale per indisponibilità npm/package-lock; restore PostgreSQL+EML, migrazione PostgreSQL reale, PEC provider SMTP e test browser/WebAuthn/LDAP reali non eseguiti. Non deployare in produzione o pubblicare stable senza questi gate.

## English

**Development beta, not deployed or publicly released.** Adds opt-in personalised PEC campaigns (CSV, XLSX, multiline addresses, validated placeholders, individual messages, persistent at-most-once SMTP attempts, pause/resume/cancel and CSV tracking) and composable MFA/passkey enforcement (global/user/group; optional/any/TOTP/passkey/both). Restrictive enforcement occurs server-side; sessions may require re-authentication after policy changes. Admin-lockout guards protect the last usable administrator. Additive Alembic revision `010_campaigns_auth` preserves IMAP UID and EML data. SQLite tests pass, but npm/Vite, production PostgreSQL, real providers and browser WebAuthn remain release blockers.
