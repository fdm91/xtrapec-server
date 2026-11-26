# MegaPEC v0.3.0-beta.2 — Note di rilascio / Release notes

**Data / Date:** 23/11/2026. **Canale / Channel:** beta, sviluppo verificabile, **non** stable. **Schema Alembic:** `005_auth_factors`.

## Italiano — Novità

- Corretto il contrasto dei campi di login sullo sfondo chiaro.
- Destinatari A, CC, CCN con chip, conversione su Enter/Spazio/virgola e riconoscimento multiplo anche da clipboard.
- Allegati: massimo **5 file, 20 MB ciascuno e 100 MB complessivi**, unità decimali. Limite proxy HTTP elevato a 145 MB per consentire il trasporto base64. **I payload molto grandi possono richiedere parecchia RAM; test di carico obbligatori prima di invii grandi**.
- Card di Panoramica cliccabili con navigazione alla sezione e filtri corrispondenti; contatori caricati da query autorizzate, non dagli ultimi cento messaggi.
- Sidebar con scorrimento verticale su display piccoli, contatore rosso sulle PEC da gestire e contatori sulle caselle; clic su card apre posta in arrivo filtrata. Stato connessioni apribile dal badge «N caselle».
- Admin: modifica di nome, descrizione, connessioni e intervallo; credenziali esistenti mantenute lasciando la password vuota. **Cambio identità IMAP (server, account o cartella) bloccato dopo lo snapshot storico** per preservare i cursori UID.
- Motore di regole visuale **AND/OR/NOT**, con gruppi annidabili, confronto su oggetto/mittente/corpo e validazione server limitata a 40 nodi / 7 livelli. Nessuna esecuzione di espressioni arbitrarie.
- Paginazione server-side utenti, contatti, bozze, regole, token API, audit e messaggi; navigazione con primo/ultimo/precedente/successivo.
- MFA TOTP con onboarding e cifratura della chiave Fernet, protezione dal riutilizzo dei codici, limiti ai tentativi e obbligo per tutti gli amministratori. Per utenti non admin, obbligo configurabile individualmente; le policy per gruppi/globali sono ancora pendenti.
- Passkey WebAuthn con challenge uniche a scadenza e verifica RP ID/origine/contatore; **richiede HTTPS reale e collaudo con un autenticatore** prima della pubblicazione, non verificato in questa sandbox. Senza origine HTTPS configurata resta disponibile TOTP.
- Eliminate dalla GUI diciture promozionali o di avvertenza generica, conservando gli aiuti operativi concreti. Le avvertenze tecniche restano nei manuali per amministratori.
- Italiano e inglese per le nuove funzionalità; controllo obbligatorio dei testi e documentazione in CI.

## Sicurezza e compatibilità

Le migrazioni `004_admin_mailbox_rules` e `005_auth_factors` **aggiungono** campi e tabelle e non eliminano messaggi, caselle o EML. Le sessioni precedenti all'introduzione di MFA non sono sufficienti per accedere alle caselle con account admin: configurare un fattore forte all'accesso. Non modificare `APP_ENCRYPTION_KEY`; prima dell'upgrade effettuare backup verificabile PostgreSQL+EML+segreto separato e collaudo del ripristino. Mantenere un solo worker. Per rollback con schema diverso ripristinare il backup coerente, mai `alembic downgrade` in produzione.

**Verifiche locali:** 49 test automatici Python/SQLite superati, migrazione SQLite `001→005` eseguita, scansione IT/EN superata. È stato verificato anche l'upgrade SQLite **003→005 preservando account, casella, cursore UID e messaggio esistenti**, oltre ai test dedicati a paginazione utenti, protezione identità IMAP e configurazione WebAuthn letta dalle variabili del Compose. **Ancora da verificare prima di pubblicare:** build completa TS/Vite (registry npm non raggiungibile nell'ambiente di sviluppo), installazione del nuovo pacchetto WebAuthn sul server, upgrade/migrazione PostgreSQL, cerimonie WebAuthn in HTTPS, UI E2E, backup+restore, provider PEC reali e limiti memoria con allegati grandi. Nessuna immagine Docker Hub, tag GitHub o sito docs è stata pubblicata con questo pacchetto.

**Restano pendenti:** LDAP/LDAPS, gruppi e ruoli custom, campagna massiva CSV/Excel con coda, notifiche Web Push/Graph/Exchange, verifica crittografica ricevute, donate e altri requisiti della roadmap.

## English — What's new

- Correct contrast for login inputs and make the navigation scrollable on small displays.
- Outlook-style To/Cc/Bcc recipient chips supporting Enter/Space/comma and clipboard extraction of multiple addresses.
- Up to **5 attachments, 20 MB each, 100 MB in total** (decimal); increased Nginx body limit for base64 upload. **Large requests can consume substantial memory** and require load testing on small hosts.
- Clickable Overview KPI cards with matching filtered destinations, accurate permission-scoped counts, red pending indicators and clickable mailbox cards.
- Mailbox connection status in a clickable header badge and admin-only mailbox settings; block IMAP identity changes once UID history exists.
- Nested graphical **AND/OR/NOT** rules evaluated by a bounded, server-validated boolean expression tree; applies to new inbound messages.
- Server-side pagination for messages, users, audit, contacts, drafts, rules and integration tokens.
- TOTP MFA enrollment, encrypted secret storage and replay protection, mandatory for admins and optionally enforced per user. WebAuthn passkey ceremonies are implemented but **not yet validated with a real HTTPS authenticator**.
- Removed marketing-style notices from the application UI while retaining meaningful operational guidance.
- Added IT/EN translations, release documentation and CI quality gates.

## English — Deployment limitations

Additive schema revisions `004` and `005`; no automatic downgrade. Existing administrators must enroll a strong factor on first login after upgrade. Keep a matching PostgreSQL/EML backup and the **same** Fernet key. Frontend production build, actual WebAuthn enrollment, PostgreSQL upgrade, live PEC, browser flows and restore tests **remain release gates**. Not a public or stable release at this stage.
