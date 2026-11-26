# 0.8.2 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.8.2.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.8.2.md), QA (historical evidence retained privately). Rejected-assignment visibility; unchanged schema 036. Public/production gate BLOCKED.

# 0.8.1 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.8.1.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.8.1.md), QA (historical evidence retained privately). Additive 036 from 035; reports and rule UX, no PEC rewrite. Public/production release gate BLOCKED.

# 0.8.0 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.8.0.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.8.0.md), QA (historical evidence retained privately). Additive 035 from 034. No live deployment or public release approval.

# 0.7.1 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.7.1.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.7.1.md), QA (historical evidence retained privately). Additive 034 from 033; no changes to encrypted volumes, networks or keys. Public release gate BLOCKED.

# 0.7.0 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.7.0.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.7.0.md), QA (historical evidence retained privately). Additive 033; preserve encrypted 0.6.0 volumes, no public approval.

# 0.6.0 — development checkpoint / candidata di sviluppo

See [release notes](RELEASE_NOTES_0.6.0.md), [upgrade](GUIDA_UPGRADE_XtraPEC_v0.6.0.md) and QA (historical evidence retained privately). Mandatory encryption migration; no direct Portainer update, no public approval.

# 0.5.0 — development only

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

# XtraPEC 0.4.0-rc.6 — current checkpoint

Development only; public gate BLOCKED. RC5 source baseline, additive schema 029, rules, search, notification/visibility preferences and protected account recovery. See [IT](docs/content/recupero-account-040rc6.md), [EN](docs/content/en/account-recovery-040rc6.md), QA (historical evidence retained privately). Run `QA_LOW_MEMORY=1 bash scripts/check_development_040rc6.sh`; no live changes.

---

# XtraPEC 0.4.0-rc.5 — current checkpoint

**Development only; public gate BLOCKED.** Cumulative verified RC4 baseline, schema 028. See [IT](docs/content/modalita-installazione-040rc5.md) / [EN](docs/content/en/installation-modes-040rc5.md). No change to live stack. Run `QA_LOW_MEMORY=1 bash scripts/check_development_040rc5.sh` and isolated PostgreSQL/browser acceptance.

---

# XtraPEC 0.4.0-rc.4 — current checkpoint

**Development only, public gate BLOCKED.** Maintainer reports private RC3 online and requests six acceptance fixes. Exact RC3 REV2 source verified. Schema 027 unchanged, no new mandatory configuration or dependencies. See [IT](docs/content/collaudo-correzioni-040rc4.md), [EN](docs/content/en/acceptance-fixes-040rc4.md), [QA and upgrade](GUIDA_UPGRADE_XtraPEC_v0.4.0-rc.4.md). Development QA runner `QA_LOW_MEMORY=1 bash scripts/check_development_040rc4.sh`; old runners/evidence remain historical. No deployment/publication authorized. Prior QA is not transferable to the changed images.

---

# XtraPEC — 0.4.0-rc.3 development checkpoint

**NON DISTRIBUIRE / DO NOT DEPLOY.** Cumulative RC1 collaboration, RC2 HTML/sent ACL and RC3 administrative read-only impersonation. Baseline RC2 source SHA256 `ba82c32448fdadb943d41b61c58fef46e5626e0f30a34a1fe4c7416c806a5511`, 703 verified checksums. Preserve private stack, data, EML, keys and old images. Additive schema `027_impersonation`. [IT](docs/content/impersonificazione-040rc3.md) / [EN](docs/content/en/impersonation-040rc3.md). Use `QA_LOW_MEMORY=1 bash scripts/check_development_040rc3.sh` on a suitably resourced isolated build host. Unique QA tags, no Compose or real mail. Exit 3 on successful development checks still means release blocked. No separate RC1/RC2 build needed. No published manifest, deployment or approved release. PostgreSQL concurrency, real browser WebAuthn/SPA, PST, strict docs build, new digest-bound security scan and mandatory remediation, publisher/upgrade tests and explicit approval remain open. Full DR deferred, not passed. Demo synthetic/resettable before stable; no real data or live mail. Namespace fdm91 confirmed; public repo availability unverified.

## QA REV1 / Revisione di compilazione

**QA REV1 (25/11/2026):** il primo collaudo Docker ha superato i checksum e `npm ci` (71 pacchetti); `tsc -b` ha interrotto la build Web con TS18047 in `App.tsx:975` (seed potenzialmente null nella callback di find). Corretto il riferimento tramite una costante locale `replySeed`; nessuna asserzione non-null, nessuna modifica ai controlli ACL, lease, destinatari, all'impersonificazione, al backend, alle migrazioni o alle dipendenze. La fixture `node scripts/test_compose_seed_040rc3.cjs` riproduce l'errore originale e verifica sette scenari con TypeScript strict (locale 5.8.3, non la build completa React). Ripristinati i due template Portainer di sola progettazione RC3 richiesti dal controllo branding, mantenendo il blocco di sviluppo e i placeholder storici, NON usare sullo stack personale. Rieseguire il runner dalla nuova directory verificata REV1; la cache Docker può essere riutilizzata, nessun prune/no-cache o cambio di tag sullo stack attivo. Conservare l'archivio originale e le evidenze `qa-040rc3-dev-b5PEva3s.zip`. La build, la regressione Docker e tutti i gate residui restano pendenti; pubblicazione e deploy bloccati.

**QA REV1 (2026-11-25):** initial Docker run passed checksums and npm ci (71 packages), then Web tsc stopped with TS18047 at App.tsx:975 (nullable seed captured by find callback). Fix captures an immutable replySeed; no non-null assertion or change to ACLs, leases, recipients, impersonation, backend, schema or dependencies. The extracted-handler strict TypeScript fixture reproduces the old error and passes seven scenarios (local compiler 5.8.3, not a full React build). Restored both RC3 design-only Portainer templates required by branding checks; retain the development block and historical volume placeholders; NEVER deploy them to the private stack. Rerun the existing runner from the new verified REV1 directory, allow Docker cache, no prune/no-cache or running-stack tag changes. Preserve original source and evidence qa-040rc3-dev-b5PEva3s.zip. Actual Docker build/regression and remaining release gates are pending; no deployment/publication.

## QA REV2 / Ripresa mirata

**QA REV2 (25/11/2026):** QA reale REV1: build API/Web (tsc e Vite) e import PASS, migrazione SQLite 024→026→027 PASS; 307 PASS, 3 FAIL, 2 SKIP, 3 warning in 27,17 s. Due test storici non aggiornati (assegnazione inviata permessa, versione RC3). Il test TOTP HTTP ottiene l'identità target attiva ma GET messages non restituisce total; il log originale non include status/body, quindi la causa effettiva nel runtime candidato non è ancora dimostrata. Corretto il punto fragile dell'allowlist: confronto esplicito del metodo e path effettivo, regex ancorate, UUID canonici e indici allegato numerici; nessun affidamento su request.scope.route.path (può essere assente/relativo). Stesso insieme di rotte ammesse, due POST read-only esatte, niente bypass CSRF, ACL, MFA, scadenza o scritture. Test aggiuntivi con metadati assenti/relativi, route non autorizzata con metadati ingannevoli, path e metodi negativi; verifica della lista PEC anche dopo assertion WebAuthn e diagnostica HTTP esplicita. Aggiornati due test obsoleti mantenendo controlli shared/controlled e utenti senza diritti, OpenAPI e health. Nessun cambiamento UI, testi IT/EN già validi; design v2.16, schema, Dockerfile, lockfile e .env invariati. Test locali mirati 28 PASS/1 SKIP, più test storico estratto 1 PASS (modulo LDAP completo e OpenAPI non eseguibili qui per ldap3 assente); non attestano runtime candidato. Ripresa `QA_LOW_MEMORY=1 bash scripts/resume_development_040rc3_rev2.sh` da nuova directory verificata: 85 hash frontend identici al build REV1, verifica ID API/Web precedenti e basi locali esatte, riusa Web, build API con cache e basi pin (nessun pull esplicito), runner regressione, verifica hash file dentro API, full regression offline e SQLite. Se cache API mancante può ripetere gli step del Dockerfile; nessun deploy o publish. Restituire `qa-040rc3-rev2-*.zip`. Exit 3 solo sviluppo PASS; exit 2 fail. PostgreSQL, browser reale, PST, scan, publisher restano pendenti.

**QA REV2 (2026-11-25):** real REV1 API/Web build (tsc/Vite), API import and SQLite 024→026→027 passed; regression 307 passed, 3 failed, 2 skipped, 3 warnings in 27.17s. Two outdated expectations (sent assignments now allowed; RC3 version). TOTP HTTP test reaches active target identity but message response lacks total; original log has no HTTP status/body, so the exact candidate-runtime cause is not yet established. Fixed fragile allowlist dependency on request.scope.route.path by matching actual path and HTTP method, anchored patterns, canonical UUIDs and numeric attachment indexes. Same explicit allowed endpoints and two exact read-only POSTs; no change to MFA, CSRF, ACL, expiry or mutation denial. Regression cases for missing/relative route metadata, misleading metadata on forbidden paths, path/method negatives, and authorized message list after signed WebAuthn assertion; HTTP status/body diagnostic before JSON indexing. Historical tests now retain shared/controlled and unauthorized-user assertions and verify RC3 OpenAPI/health. No UI/copy changes; both existing translations reviewed, frontend bytes unchanged, design v2.16/schema/dependencies/Dockerfiles/env unchanged. Local 28 pass/1 skip plus one extracted historical test pass; full LDAP module and app metadata test require candidate dependencies unavailable here. Resume from separately verified REV2 sources via `QA_LOW_MEMORY=1 bash scripts/resume_development_040rc3_rev2.sh`: verifies all 85 prior frontend hashes, exact prior image IDs and local pinned bases, reuses Web, builds only API with original bases and cache, validates patched file in image, runs full offline regression and SQLite. API Dockerfile steps may run again if cache is missing; no explicit base pull, no live stack, deployment or publication. Return qa-040rc3-rev2-*.zip. Exit 3 development PASS only; exit 2 failure. PostgreSQL, actual browser, PST, new security scan and publisher remain pending.


## 0.8.2 REV2

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.
