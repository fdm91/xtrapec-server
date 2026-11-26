# XtraPEC 0.3.0-beta.5 — release notes / Note di rilascio

**Stato / Status:** prerelease sorgente, test su DB isolato, NON deployata e NON pubblicata; Docker frontend build e test browser ancora necessari. Basata su beta.4 FIX1. Migration 007 additiva da verificare su PostgreSQL prima dell'upgrade.

## Aggiunte implementate / Implemented
- Conferma esplicita e nota operatore **obbligatoria via API** per segnare un messaggio come gestito. Possibilità di riportarlo a non gestito. L'azione resta in audit con utente, timestamp e nota / Mandatory operator note and confirmation server-side; reopen as unmanaged; audit trail.
- Le ricevute tecniche non partecipano agli stati gestita/da gestire e sono rifiutate dagli endpoint di modifica / Technical receipts have no operational workflow state.
- Nuovo storico per messaggio con attore e evento; limiti di visibilità applicati all'API / Per-message action history with authenticated authorization.
- Bulk management su almeno 2 PEC: gestione con nota, riapertura, spam e modifica etichette per selezioni omogenee; permessi verificati preventivamente sul server / Bulk state and label updates with authorization preflight.
- Etichetta condivisa con più caselle tramite associazione persistita (migrazione Alembic `007_shared_labels`), visibile negli elenchi messaggi / Cross-mailbox shared label associations and message pills.
- Read-only non può modificare stati o etichette; lettura e download soltanto / Read-only users cannot mutate message state or labels.
- Editor AND/OR/NOT riscritto con una sola condizione sufficiente, eliminazione reale dei nodi e collasso dei gruppi a un solo figlio / Rebuilt nested rule editor with functional node removal.
- Paginazione 20/50/100/250 elementi per pagina nelle principali liste / Configurable 20/50/100/250 page sizes for supported lists.
- Username/password SMTP uguali a IMAP: flag in creazione e modifica casella, password mai restituita in chiaro / Reuse encrypted IMAP credentials for PEC SMTP create/update.
- Nome descrittivo alle passkey / Descriptive passkey names on enrollment.
- Preset modificabili Aruba PEC, Legalmail, Register PEC e varianti PosteCert: verificare sempre il provider effettivo / Editable provider configuration presets.

## NON ancora realizzate / Not implemented yet
- Import multi-cartella IMAP Sent e archivi, policy iniziale indipendente per cartella e deduplicazione per UIDVALIDITY+folder.
- SMTP di piattaforma per notifiche, email di reset password, test invio, reminder admin/manager, quota IMAP e alert 90%; mail assigned-to group visibility; complete multi-group assignment.
- Event audit per reply/forward end-to-end e bulk EML downloads; pagination per ogni singola lista va ricontrollata in browser.
- Invii massivi individuali CSV/XLSX, placeholder, scheduler/coda, push/Exchange/Graph, LDAP scheduler/nested groups, ruoli personalizzati, verifica firma delle ricevute PEC, CI/CD immagini pubbliche e sito documentale.

## Safety / Sicurezza upgrade
Build separata in `/opt/xtrapec/XtraPEC_v0.3.0-beta.5`; verificare entrambe le immagini, backup+restore DB/EML e chiave Fernet invariata. Mantenere stack Portainer `xtrapec` con mount legacy verificati. Approvare migrazione 007 soltanto dopo test PostgreSQL. Non avviare un secondo worker, non eseguire `down -v` e non pubblicare come stable.
