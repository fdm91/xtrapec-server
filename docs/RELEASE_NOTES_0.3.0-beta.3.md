# XtraPEC 0.3.0-beta.3 | Note di rilascio / Release notes

**Tipo:** beta prerelease, non stable. **Stato:** sorgente pronto per build e test; nessun deploy remoto o pubblicazione eseguiti.

## Italiano

- Rebranding da MegaPEC a **XtraPEC**: logo quadrato e wordmark ufficiali forniti dal maintainer, favicon, PWA manifest, title, login, sidebar, breadcrumbs, footer, OpenAPI e testi in-app.
- Sorgenti, manifest, scripts, repository CI/CD, nomi immagini e artifact rinominati XtraPEC. Documentazione orientata a `docs.xtrapec.it`; prima della pubblicazione verificare DNS, HTTPS e credenziali CI.
- Integra la serie beta2: filtro ricevute, PEC incapsulate, paginazione, destinatari a chip, regole annidate, allegati 20/100 MB, gestione caselle, TOTP MFA e WebAuthn passkeys; attendono collaudo integrativo reale prima della promozione.
- Correzione delle didascalie tecniche ripetitive nella UI: limitazioni formali documentate nel manuale. Italiano/inglese allineati; test di branding e regression aggiunti.
- Migrazioni: `004_admin_mailbox_rules`, `005_auth_factors`; nessuna nuova migrazione rispetto a beta2. Da 0.2.0 serve backup e upgrade Alembic in preflight.
- **Compatibilità:** lo stack Portainer rimane `megapec` con i suoi volumi `megapec_*`; cambiare il project ID creerebbe volumi differenti e interromperebbe l'accesso ai messaggi archiviati. Nessun reset database e nessuna rotazione chiave.

## English

- Complete **XtraPEC** product rebrand using the two maintainer-provided logos, updated interface, favicon, metadata, OpenAPI, documentation and image names.
- Includes beta2 functionality (MIME PEC display, nested rules, pagination, recipient chips, 20/100 MB attachments, mailbox editing, TOTP MFA and WebAuthn). Live PostgreSQL, WebAuthn/HTTPS and provider E2E still need verification.
- Safe in-place upgrade of the legacy `megapec` Compose project and volumes; no destructive migration or key rotation.
- Public release images/tags and online documentation are **not yet published**.


### Correzione build Python, 23/11/2026 / Python build dependency fix

**IT:** il primo archivio sorgente 0.3.0-beta.3 conteneva un pin incompatibile: `cryptography==46.0.4` e `webauthn==3.0.1` (`cryptography>=49.0.0` richiesto da WebAuthn). Il presente artefatto di correzione FIX1 imposta `cryptography==49.0.0`. La modifica riguarda esclusivamente il dependency resolver e le note tecniche; non richiede migrazioni, modifiche ai segreti o variazioni al Compose. Sul server sorgente attivo `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/` applicare una sola volta la patch o aggiornare `backend/requirements.txt`. La build Docker e i flussi passkey reali devono ancora essere collaudati. **L'archivio sorgente originale non è' stato sovrascritto**, per preservare le evidenze.

**EN:** the initial beta.3 source archive had conflicting pins (`cryptography==46.0.4`, `webauthn==3.0.1` requiring `cryptography>=49.0.0`). FIX1 pins `cryptography==49.0.0`. No schema, Docker Compose or Fernet secret change is required. Rebuild from `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/`; live Docker and WebAuthn browser validation remain pending. The original source artifact remains archived for traceability.


**IT — test CI:** sistemata anche la chiave Fernet *di prova* negli workflow GitHub Actions (prima decodificava 35 byte; Fernet ne richiede 32). Nessuna credenziale reale o chiave degli utenti è coinvolta. I test locali con chiave di prova valida passano: 49/49. Il resolver pip su PyPI non può essere eseguito nell'ambiente sandbox senza DNS: la nuova risoluzione va confermata dalla build Docker sul server.

**EN — CI test fixture:** GitHub Actions' non-secret dummy Fernet key was also corrected (previously decoded to 35 bytes; Fernet requires 32 bytes). This does not change existing secrets. Local tests with a valid test key pass: 49/49. The dependency resolver must still be confirmed on the server because the development sandbox has no access to PyPI.

### FIX2 frontend: build TypeScript (23/11/2026)

**IT:** dopo la compilazione riuscita dell'immagine API con `cryptography==49.0.0`, la build web si arrestava per `TS6133` (`contactsTotal` non usato in `Extras.tsx`) e due `TS2345` sui descrittori WebAuthn (`allowCredentials` e `excludeCredentials` JSON). FIX2 aggiunge la paginazione della Rubrica a 25 contatti usando `contactsTotal`, definisce i tipi JSON dei descrittori con ID Base64URL e li converte in `BufferSource` per il browser. La codifica delle risposte rispetta anche byteOffset/byteLength delle viste tipizzate. Non cambia API/backend/database/Compose/segreti. Verificato: modulo WebAuthn compila con TypeScript strict, test browser simulato registrazione+accesso, check IT/EN/branding. **Ancora da verificare sul server:** build Vite completa, passkey reali HTTPS, integrazione PostgreSQL.

**EN:** after the API image compiled successfully with `cryptography==49.0.0`, frontend TypeScript failed on an unused `contactsTotal` (`TS6133`) and two WebAuthn JSON descriptor ID mismatches (`TS2345`). FIX2 wires the contact total into 25-item pagination, models JSON credential IDs as Base64URL strings before converting them to browser BufferSources, and serializes typed-array views with their correct offsets. No API, database, Compose or secret changes. The isolated strict TypeScript and mocked registration/assertion checks pass; a full Vite build and real HTTPS passkey ceremonies remain to be verified on the host.
