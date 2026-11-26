# XtraPEC 0.3.0-beta.16 — Identità enterprise e workflow PEC

**Development preview — 24/11/2026.** Non stable, nessun deploy o pubblicazione effettuati.

- Ruoli riutilizzabili per casella: Read Only, Read/Write, PEC Manager, modelli custom e assegnazione diretta/gruppo; sei diritti separati, modifiche propagate, audit, grant legacy conservati e global admin invariato.
- Anagrafica locale/LDAP estesa, mapping e scope base/level/subtree, disabilitazione amministrativa persistente; cache LDAP opzionale 0–24 ore, Argon2id, solo non-admin con fattore forte, fallback solo su indisponibilità TCP, revoca cache/sessioni e protezione dati personali.
- In arrivo parte da Da gestire. Letti/non letti rimossi dal workflow PEC, audit conservato; KPI Gestite, Caselle, Caselle offline condizionale dopo tre accessi IMAP primari consecutivi falliti e reset al recupero.
- Token esterni con scope manage per stati/assegnazioni/etichette/regole e controlli sulle caselle; token già esistenti non elevati.
- Migrazione additiva `015_identity_roles_health`. Nessuna modifica a EML/UID; `read_filter` PEC obsoleto restituisce 422. UI e guide IT/EN, Design Policy v2.1 (base v2.0), test regressione.

**QA:** 165/165 test backend SQLite isolati con stub LDAP, migrazione 014→015 su copia sintetica con ACL/UID/EML/history conservati, controlli statici UI/i18n. npm registry non raggiungibile entro il timeout; lockfile non incluso, TypeScript/Vite/Docker completi e reali PostgreSQL, LDAP, provider, browser e restore da collaudare. Consultare QA e upgrade; non effettuare aggiornamento cieco.

**English:** reusable per-mailbox presets and custom roles, direct/group six-right grants with legacy preservation; extended private local/LDAP profiles and search scope; persistent manual disable, optional short-lived MFA-protected LDAP verifier/revocation; shared PEC workflow with default To manage, no read/unread, conditional offline KPI after three consecutive primary IMAP failures; scoped external manage API. Additive migration 015, existing EML/UID/history retained; removed read_filter returns 422. 165 isolated SQLite backend tests passed with LDAP stub; clone SQLite migration passed. Full frontend build/lockfile, PostgreSQL/provider/browser/security and restore tests pending. Development preview only.

Guide: [IT](docs/content/identita-ruoli-030b16.md) / [EN](docs/content/en/identity-roles-030b16.md).
