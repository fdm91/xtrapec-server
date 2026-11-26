# XtraPEC 0.3.0-beta.8 — Development preview

## Italiano
- LDAP/LDAPS: sincronizzazione schedulata opzionale da dashboard (0 = disabilitata), riconciliazione condivisa con la sincronizzazione manuale, protezione da retry continui, errori sanitizzati. Richiede un solo worker.
- Caselle PEC: nuovo endpoint amministrativo `GET /api/v1/mailboxes/{id}/quota` per leggere QUOTA IMAP senza alterare la casella; warning al 90%, provider non compatibili restituiscono `supported:false`. Non è ancora un monitoraggio automatico con notifiche.
- Migrazione additiva `008_ldap_schedule`; nessun cambiamento ai messaggi o agli UID.
- Ereditati i miglioramenti beta.7: azioni contestuali dirette e massive, ZIP EML con ACL.

## English
- Opt-in scheduled LDAP synchronization (0 disables), shared manual reconciliation and throttled error retries. Single worker only.
- Admin-only read-only IMAP QUOTA endpoint; warning at 90%; unsupported providers return `supported:false`. No automatic quota alert yet.
- Additive migration 008; existing messages and IMAP cursors unchanged.

## Limitations
Frontend npm/Vite, live PostgreSQL migration, real LDAP/IMAP and restore drill remain unverified. Do not deploy to production without preflight and backup.
