# XtraPEC 0.5.0 — development checkpoint / candidata al collaudo

**26/11/2026 — non approvata per la distribuzione pubblica.**

## Italiano

- Login e impersonificazione propongono la passkey quando disponibile; scelta alternativa TOTP e, per account ordinari con MFA iscritta e policy facoltativa, codice monouso email attraverso il servizio di sistema. Email non soddisfa policy forte obbligatoria né impersonificazione/admin. Nessuna MFA per account facoltativo senza fattori. I reset protetti RC6 restano attivi.
- Password locali: minimo 10 caratteri, almeno una maiuscola, minuscola, cifra e carattere speciale; soglie configurabili in Amministrazione. Password preesistenti e LDAP non cambiate. Indirizzo email obbligatorio e validazione 422 leggibile (domini riservati rifiutati).
- Ritiro utenti: tombstone distinto, rimozione legami operativi, conservazione UUID/audit e storico inviato; ricreazione con nuovo UUID. La casella privata resta riservata all'identità ritirata per non trasferire il suo archivio. File allegati orfani non eliminati automaticamente dal filesystem; bonifica separata da valutare.
- Web Push/in-app: preferenza unica Notifiche; consenso browser separato; email indipendente, disabilitazione globale di assegnazioni/nuove PEC propaga alle preferenze per casella esistenti e maschera le altre. Email quota/sync riservate a manager della casella e admin.
- Refresh non deve reinizializzare dialog permessi, reply lease anche su accesso totale; liste e lettore aggiornano indicatori. Autosave testuale personale a 900 ms, richieste serializzate, ID di creazione idempotente; allegati salvati alla chiusura o salvataggio esplicito, bozze condivise non autosalvate in gruppo. Stato di salvataggio, nessun retry automatico SMTP. Test completo browser ancora necessario.
- Personalizzazione personale per tutti, tema globale imposto solo da admin e logo globale protetto. Firme obbligatorie per casella a tutti/utente/gruppo (utente > gruppo > tutti; conflitto gruppi blocca), default personale per casella senza obbligo. Firme obbligatorie rivalidate al send.
- Lettore PEC: menu Azioni accanto a EML originale, corpo e padding condivisi, storico/conversazione/export distinti. Statistiche ultimi 30 giorni desktop, ACL e caselle nascoste rispettati; ricevute tecniche escluse. Utenti attivi per default, stato presenza da heartbeat: verde entro 90 secondi, arancio sessione valida inattiva, rosso senza sessione valida. Non è monitoraggio di connessione in tempo reale.
- Audit: descrizioni IT/EN e codice grezzo, snapshot email nei nuovi eventi e fallback storico quando disponibile, sigilli precedenti immutati. Monitoraggio separato; avvisi admin deduplicati su mismatch rilevato, con ID evento e notifiche generiche push/in-app + email; non riportare payload alterati come fatti verificati. Report della prima sincronizzazione della cartella primaria agli admin, rimozione conteggio dalla card. La conclusione di tutte le cartelle supplementari/archivi non è attestata dal report.

## English

- Prefer passkeys in sign-in and administrative preview; alternative enrolled TOTP and optional-policy email sign-in code for ordinary users with an enrolled factor and enabled system mail. Email cannot satisfy mandatory strong-factor policy, administrator or impersonation requirements. Existing protected recovery remains.
- Configurable local password minima: 10 characters and at least one uppercase, lowercase, digit and special character. Existing passwords/LDAP binds unchanged; required valid email and human-readable validation errors.
- Retirement frees login identifiers but preserves historical UUID and audit, removes current grants/assignments/signatures and revokes sessions. Re-created users have fresh identities. Private archive ownership stays reserved. Orphan draft files are not automatically removed.
- Unified in-app/web-push preference with device consent separate; independent email and global-to-mailbox new-mail/assignment disable, manager/admin-only quota/sync email.
- Preserve dialog input during polling, shared mailbox reply leases, serial debounced private text-draft autosave with retry-safe IDs. Attachments on explicit save/close, no automatic group publication or SMTP retry. Full browser acceptance remains pending.
- Personal palette unless admin forces theme; admin-only global logo. Mandatory mailbox signature precedence user > group > all, conflicts fail closed; default per mailbox when not forced.
- Shared reader actions beside original EML, spacing, desktop 30-day actual authorized statistics, active-user list and session heartbeat presence. Localized audit labels and raw codes with email snapshot/legacy fallback. Separate health sections; admin alerts on detected HMAC mismatch, deduplicated, generic push for privacy. First-sync report covers the primary folder only.

## QA e blocchi / QA and blockers

257 passed, 3 skipped in four local non-overlapping SQLite/synthetic batches (60+5+109+83); 8 LDAP-dependent modules cannot be collected here because ldap3 is unavailable. Five new acceptance tests cover identity reuse, password/mandatory signatures, idempotent draft and shared reply lease, optional email MFA/replay and integrity alert deduplication. SQLite fresh-to-029, 029→030, repeat, foreign keys and default policy PASS. TypeScript syntax and source design/translation gates are not a full frontend build; npm offline dependency cache is incomplete. Real Docker, PostgreSQL migration/concurrency, live browser, real SMTP, WebAuthn, security and deploy not performed. Public gate BLOCKED.
