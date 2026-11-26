# XtraPEC 0.3.0-beta.11 — Revisione UX/UI, permessi e amministrazione

**24/11/2026 — SORGENTI DI SVILUPPO, non deployati da ChatGPT.** La 0.3.0-beta.10 FIX1 è in esercizio secondo l'operatore; questa release è una proposta da buildare e collaudare. Nuova revisione Alembic additiva **`011_bulk_access_ui`**, dopo `010_campaigns_auth`.

## Funzionalità e comportamento

- **Governance UI/UX/CSS:** contratto centrale v1.1 con token e primitive comuni, struttura page heading/panel/field/action bar/table, responsive, spaziature, pulsanti e terminologia standard. `src/styles.css` rimane legacy e richiede migrazione progressiva; niente claim di totale riscrittura.
- **Registro audit:** filtri data/tipo sempre disponibili; utente, casella, mittente, destinatario, oggetto e ID nei filtri avanzati richiudibili; pulsante Cerca applica i filtri in una volta, esportazione CSV, pagina di risultati, dettaglio evento espandibile con dati leggibili, restrizioni di visualizzazione applicate dal backend esistente.
- **Utenti locali:** elenco ricercabile, `Azioni` per modifica di username/email/nome/cognome e ruolo, disattivazione/riattivazione. I campi directory LDAP sono readonly. Owner/bootstrap e ultima amministrazione protetti dagli endpoint già esistenti; le revoche di sessione avvengono con il controllo `active` sui request successivi.
- **Navigazione:** `Invii massivi` diventa una funzione del Workspace; pannello generale di abilitazione campagne, `SMTP e notifiche`, policy forte e quote riuniti in **Amministrazione**. Un menu di policy per utenti admin è sostituito da stato readonly: almeno un fattore forte non è facoltativo per gli admin. Le policy globali restano configurabili per non-admin.
- **Invii massivi:** autorizzazione nuova **`can_bulk_send`**, configurabile distintamente per grant utente e gruppo sulla singola casella. Richiede anche `send` effettivo e account attivo; admin continua ad aver accesso secondo policy esistente; readonly sempre negato. API preview/creazione/lista/dettaglio/avvio/pausa/export e worker riverificano il permesso; revoca immediata e pausa della coda se il creator non è più autorizzato. **Tutti i grant esistenti migrano con `can_bulk_send=false`**, nessuna campagna parte automaticamente. Editor diviso in dati, destinatari e contenuto, campi a larghezza corretta.
- **Mittenti e rubrica:** normalizzazione di presentazione del mittente originale quando una busta PEC incorpora il valore tecnico `<posta-certificata@...>`; nome da rubrica privata se presente. Nessuna modifica agli EML, agli header e alla correlazione delle ricevute. Lookup contatti limitato ai soli contatti del richiedente e ai mittenti visualizzati.
- **Caselle PEC:** indicatore proporzionale di occupazione IMAP con memoria dell'ultima quota monitorata e segnalazione soglia; assente se il provider non supporta QUOTA o non esiste uno snapshot, non equivale ad un aggiornamento IMAP in tempo reale.
- **Coerenza visiva:** titoli delle card senza icone decorative arbitrarie, separazione delle sezioni LDAP/policy, controlli condivisi per tabella, form, pulsanti e dropdown.

## Sicurezza e compatibilità

Migrazione `011_bulk_access_ui`: solo due colonne boolean non-null con default FALSE nelle tabelle `mailbox_grants` e `group_mailbox_grants`. Nessun reset UID, modifica messaggi, EML, credenziali, chiave Fernet o dati operativi. Permessi backend fail-closed, con test su revoca gruppo e account disattivato. Nessun deploy automatico né pubblicazione GitHub/Docker Hub.

**Verificato localmente:** 116 test backend/SQLite PASS; Alembic 010→011 isolato PASS con utente/casella/grant preesistenti conservati e diritto massivo assente; i18n IT/EN e gate CSS/branding, parsing TS/TSX e Python PASS. **Non verificato:** npm ci/tsc/Vite (registry npm `EAI_AGAIN` nel sandbox e lockfile mancante), browser desktop/mobile, PostgreSQL/restore reale, flussi reali PEC/LDAP. **Non deployare** prima di preflight, build TypeScript/Vite completa, migrazione su clone PostgreSQL e backup/restore isolati.

## English

Beta.11 consolidates a governed design system, reorganizes audit filters and details, adds local user edit/disable/enable actions, moves system SMTP and campaign settings under Administration and campaigns into Workspace, keeps administrator strong-auth enforcement readonly, displays contact names and cleans PEC transport sender suffixes, and displays IMAP quota bars when supported. A distinct mailbox/group **bulk sending** grant is default-denied for existing principals and enforced server-side and in the worker; existing sends/UID/EML remain untouched. New additive Alembic revision `011_bulk_access_ui`. Development code only; real TypeScript/Vite, PostgreSQL, IMAP/LDAP and browser tests remain release blockers.
