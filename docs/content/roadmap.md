> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

**Collaudo PostgreSQL (25/11/2026):** l'autore ha inviato l'output del test `full`: la build del runner è riuscita, ma `createdb` ha fallito sul socket Unix prima dell'avvio dei test. Causa più probabile: `pg_isready` ha rilevato il postmaster temporaneo durante l'inizializzazione Docker. Corretto lo script QA: attesa della query `SELECT 1` su TCP autenticato, timeout di connessione, comandi amministrativi TCP e raccolta di log/stato del container prima della pulizia. Controllo sintattico e percorso positivo con Docker simulato riusciti; nessun collaudo PostgreSQL reale completato. Non eseguire smoke/full su un host produttivo con 2 GB di RAM: i limiti dei due container QA raggiungono complessivamente 3,5 GiB, oltre a sistema e servizi esistenti. Preferire un host di laboratorio separato (indicativamente almeno 4–6 GiB per smoke, 8 GiB per full). Nessuna modifica alle immagini o allo schema.

# Beta.27 — Consolidamento e gate prima di RC1

Ricevuti dall'autore il lockfile npm e l'archivio QA. Il lockfile è stato acquisito byte per byte e validato contro `frontend/package.json`: 121 voci risolte, formato 3 e integrità dei riferimenti al registry. L'audit npm non segnala vulnerabilità; ciò non dimostra l'assenza di vulnerabilità non note. Le scansioni Trivy del 25/11/2026 alle 03:26 UTC hanno prodotto SBOM CycloneDX effettivi (frontend 121, API 166, web 72, PostgreSQL 51 componenti). Il gate è **BLOCKED**: API 8 CRITICAL / 95 HIGH, web 0 / 1, PostgreSQL 1 / 26; contano le occorrenze per pacchetto, non CVE univoche. La directory `qa-pg-smoke-OqvngC2N/` è vuota: nessun log, report o esito di restore disponibile, quindi PostgreSQL non è collaudato. Le immagini scansionate risultano identificate nei report; nessuna attestazione di build pulita ripetuta in questo ambiente. PEC, SMTP personale e Web Push restano collaudi riferiti dall'autore. LDAP, Graph/Exchange, syslog e storage remoto non sono collaudati end-to-end. Nessuna RC1 o pubblicazione autorizzata.

Repository previsto: https://github.com/fdm91github/xtrapec.

---

## Backup e ripristino integrati — requisito approvato, da sviluppare (beta.26 proposta)

**Non disponibile in beta.25.** Priorità prima della RC1. Interfaccia amministrativa in Amministrazione, job durevoli eseguiti da un worker dedicato senza Docker socket, comandi arbitrari o privilegi host. Tre selezioni: sola configurazione, dati/database + archivio EML, entrambi. Distinguere chiaramente backup SQL (include configurazione relazionale) da ripristino solo-dati, che richiede schema, caselle, identità e grant compatibili. Backup configurazione logico versionato: tutte le impostazioni globali (LDAP, SMTP/Graph/Exchange, push, tema/logo, sicurezza, session policy, IP, quote, campagne, audit/syslog, destinazioni backup), utenti e gruppi locali, ruoli/ACL e mapping LDAP, caselle/credenziali/folder mapping, etichette/regole e rubriche/preferenze; niente PEC, EML, allegati, storico audit, sessioni, challenge, cache password, code operative o token di sessione. Gestire MFA/passkey e token API con politica di recupero/revoca esplicita, non copiarli inconsapevolmente. Segreti cifrati nel backup con chiave di recupero separata, preservare chiave Fernet per ripristino completo; mai loggare segreti. Config-restore su installazione esistente non deve cancellare PEC o azzerare UID; mostrare conflitti e anteprima, bloccare incompatibilità.

- Manuale o schedulato giornalmente all'ora e fuso scelti; non sovrapporre job, gestire DST, retry/backoff, quota e spazio, progresso, manifest schema/versione, SHA256, cifratura autenticata e pubblicazione atomica del file completo. Config locale: retain 1–7 giorni (max7), elenco, download autenticato e integrità; storage dedicato non dentro EML. DB+EML deve essere un punto coerente, freeze controllato scritture/invii o snapshot/backup consistente; archivio cifrato, DB e EML sempre abbinati con inventario hash. Non promettere ripristino completo da solo SQL.
- Download DB manuale sulla postazione admin via streaming, file temporaneo non esposto pubblicamente e rimosso dopo trasferimento server-side concluso; TTL cleanup per fallimenti/disconnessioni, verificare hash lato client. HTTP non dimostra la persistenza effettiva sul disco del browser: esplicitare il limite, nessuna copia permanente DB sul server per questo modo.
- Destinazioni remote selezionabili via dropdown con campi dinamici: volume dedicato montato read/write (NFS/SMB/altro filesystem configurato sull'host Docker, senza mount privilegiato in container), S3-compatible (endpoint HTTPS, bucket/prefix, access key/secret, CA, multipart e verifica, Object Lock/versioning opzionale), SFTP (host/port/user, chiave, host-key pinning), SharePoint via Graph (tenant/client secret o certificato, sito/libreria/cartella, scope minimo), Google Drive via OAuth/service account e cartella autorizzata. Integrazioni cloud da collaudare e consentire per configurazione/DB/entrambi secondo limiti del provider. Nessuna credenziale predefinita, nessun accesso ai connettori aziendali del progetto, nessun trasferimento reale. Retention remota configurabile giorni >=1 senza cap applicativo oppure nessuna; eliminare esclusivamente backup completi creati dall'istanza sotto il prefix autorizzato, mai file estranei, mai ultima copia valida prima di un nuovo backup riuscito. Rispetto WORM/legal hold e storage esterno gestito dall'admin. Test connessione e verifica upload/download, quote, scope, integrità dopo upload; supporto a storage indipendente/offline.
- Ripristino manuale solo admin con step-up MFA/passkey, preflight, compatibilità versioni, validazione manifest/firma/hash e chiave, prova su staging/clone e piano rollback. Config-only non elimina storico, DB-only con mapping validato o rifiuto, entrambi ripristino coerente DB+EML+config. Vietare replay di invii incerti, revocare sessioni/token secondo policy, ripristinare ACL e fare smoke test prima di riaprire. Nessun restore automatico o sovrascrittura live silenziosa.
- Monitoraggio se configurato: ultimo/ prossimo backup, esito, durata, dimensione, destinazione, integrità, ultimo restore testato, errori. Fallimento automatico genera notifica pannello amministratori (evento globale senza casella con ACL admin), email a tutti gli admin attivi tramite trasporto sistema configurato, dedup e audit. Guida RPO/RTO, backup offline/immutabile, prove periodiche restore e documentazione NIS2. Test reali per ciascun backend storage e scenari interruzione/restore obbligatori prima RC1.

> **0.3.0-beta.24 — Development preview.** Stato corrente beta.24: rettifiche UI, Donate me statico (URL titolare da fornire), importazione e verifica TSR, hash EML, ruoli worker IMAP-only opzionali con lock per casella, singolo binding EML e CAS, riconciliazione storica, successione checkpoint, anteprima antispam e OAuth hardening. Restano test PostgreSQL lock/fault/load 500k/15k, backup/restore effettivo, build/lockfile e SPA, materiale reale PEC/TSA/CRL e provider, security/CI/CD/pubblicazione/docs/pilot. OCSP storico, acquisizione automatica evidenze e reputazione esterna non implementati; non dichiarare HA. Non promuovere RC1 prima dei gate.

---

> **0.3.0-beta.23 — Development preview.** Stato corrente beta.23 (development preview): implementati nei sorgenti fix UI, IP fidato, gruppi, sospensione PEC, reminder push, local reputation, Exchange OAuth, donate URL/setup CLI, verifica RFC3161 con materiale esplicito, snapshot audit e riconciliazione automatica limitata, concorrenza IMAP in unico coordinatore. Pending: trust reale gestori e acquisizione evidenza storica/OCSP (non dichiarare conservazione a norma), reputazione esterna solo se richiesta, archiviazione indipendente operativa, multi-node/fault test PG, build lockfile, test reali PostgreSQL/restore/provider/SPA, stress/security/CI/CD, GitHub/Docker Hub/docs, link donate effettivo e pilot. Non promuovere a RC1 prima dei gate.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Beta.22: richieste UI/sessioni implementate nei sorgenti. Restano full build con lockfile versionato, collaudo SPA su ogni ruolo/tema/lingua e browser reali, PostgreSQL/restore, login LDAP/passkey e SMTP/Graph reali, trust PEC storico, concorrenza sicura worker, security assessment, CI/CD e pilot. Nessuna promozione RC1 finché i gate non sono chiusi.

---

# Stato corrente — 0.3.0-beta.21

Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.

## Gate ancora aperti
- Trust e revoca storica, concorrenza distribuita e validazione anti-duplicazione, PostgreSQL/stress/restore, provider reali, build/lockfile, SPA, security assessment, distribuzione e pilot. Antispam reputazionale non implementato; checkpoint indipendente manuale.

## Storico (beta precedenti)

**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


[Integrazioni e campagne](integrazioni-030b19.md): tema globale/preview, footer, disclosure, zoom mobile senza opzione, allegati e scheduling, rubrica aziendale, Graph, Exchange SMTP TLS, Web Push implementati nei sorgenti. Nessun deploy. Provider e full build non verificati.

## Pending per RC1

- beta.20: PostgreSQL full-text/indici/paginazione e query, concorrenza worker con claim/lock/idempotenza, monitoraggio, integrità audit e accessi, benchmark obiettivo 500.000 PEC/15.000 utenti, stress test e backup/restore realmente provato. Prima di worker concorrenti dimostrare protezione da invio duplicato.
- Completare trust/revoca/validità temporale delle firme PEC e correlazione storica, MIME nested byte-exact e inoltro allegati originali, riconciliazione esiti incerti e antispam avanzato. Exchange nativo OAuth/EWS solo se richiesto oltre al relay TLS; verificare provider reali.
- RC1: collaudo reale PostgreSQL, provider PEC/LDAP/MFA/passkey, Graph/Exchange/Web Push, UI desktop/mobile IT/EN, security assessment, scansione dipendenze e immagini, CI/CD e lockfile, GitHub/Docker Hub, portale docs, installazione/upgrade/rollback guidati, Donate me, SECURITY.md/processo vulnerabilità, prova installazione azienda pilota. Pubblicare solo previa approvazione e gate.

## Storico

# Stato corrente — 0.3.0-beta.18 (24/11/2026)

Sorgenti development preview, non pubblicati né deployati: [PEC avanzata e personalizzazione](pec-avanzata-030b18.md). Sei rettifiche e funzioni PEC avanzate implementate nei sorgenti. Restano: trust del certificato gestore/revoca/tempo di firma, esatta estrazione MIME RFC822 e allegati in risposta/inoltro, ricorrelazione storica prudente e collaudo provider. Presa visione personale esplicita separata, nessuna modifica al workflow condiviso. Nuove regole destinatario/wildcard; ulteriori azioni spam e criteri da valutare.

## Roadmap proposta (numerazione riallineata dopo la beta.17 mobile/PWA)

- **beta.19:** Web Push, Microsoft Graph, Exchange, campagne con allegati e pianificazione, rubrica aziendale condivisa.
- **beta.20:** PostgreSQL, full-text, worker concorrenti, integrità audit, monitoraggio, benchmark e stress test, backup/restore.
- **rc.1:** GitHub, Docker Hub, portale documentazione, CI/CD completa, Donate me, installazione guidata, security assessment.

Prima della distribuzione: full build e lockfile versionato, PostgreSQL reale/restore, IMAP/SMTP/LDAP e ricevute reali, QA SPA e PWA su dispositivi, test di autorizzazione e sicurezza. Questi sono gate, non attività dichiarate completate.

---

Le sezioni seguenti sono storiche.

# Stato corrente — 0.3.0-beta.16 (24/11/2026)

**Implementato nei sorgenti:** ruoli riutilizzabili per casella (tre preset e custom), ACL granulari download/stati, anagrafica estesa locale/LDAP, ambiti LDAP, cache opzionale con MFA e revoca, API manage scoped, workflow condiviso senza letti/non letti e stato offline dopo tre tentativi. Vedere [Identità, ruoli PEC e sicurezza](identita-ruoli-030b16.md). Gli stati individuali di lettura/gestione non sono backlog: l'utente ha scelto un unico stato operativo condiviso; conservare audit degli accessi. Non dichiarare collaudo reale completato.

**Rimane:**
- PEC: thread RFC, MIME/CID e allegati originali in risposta/inoltro; validazione crittografica ricevute e correlazione multi-destinatario; regole/pattern/spam avanzati; collaudo lifecycle completo caselle e provider.
- Campagne: allegati (comuni/differenziati), pianificazione, riconciliazione esiti incerti e ricevute per destinatario.
- Integrazioni: Web Push, Graph M365, Exchange, preferenze canali; rubrica condivisa opzionale; API per ulteriori moduli ove richiesto (campagne, operazioni avanzate).
- Sicurezza e prestazioni: copertura audit completa e integrità verificabile, full-text PostgreSQL e indici/keyset, worker concorrenti/metriche, test 500k PEC e 15k utenti; validare AD/OpenLDAP reale, MFA/passkey, revoca cache e soglie, protezione e isolamento ACL, restore DB+EML, test browser; ulteriore granularità oltre i sei diritti se richiesta, non dichiarare HA.
- Distribuzione: lockfile versionato, full build/CI/CD, GitHub/Docker Hub pubblici, docs.xtrapec.it, Donate me, SECURITY.md e procedura vulnerabilità, installazione/upgrade riproducibili.

Le sezioni seguenti sono **storico**, non lo stato corrente.

---

### Realizzato nei sorgenti beta.13

## Stato beta.14

Filtri server-side principali e gestione colori/etichette nei sorgenti; nessun nuovo schema. Rimangono: blocchi frontend TypeScript/Vite su host, prova grafica browser, provider IMAP/LDAP reali, migrazione PostgreSQL clone e ripristino EML, validazione QA per distribuzione stable.

Discovery IMAP LIST, mappature INBOX/Sent/altri inbound con etichette, attribuzione corretta della posta inviata, archivio IMAP separato con una credenziale per PEC e parser QUOTA più completo. Restano test provider Aruba/pec.it, restore PostgreSQL e pubblicazione.

### Stato integrazioni dopo beta.12 (24/11/2026)

- **Implementato nei sorgenti, E2E non verificato:** IMAP INBOX+Sent+archivi con cursori, LDAP manuale/schedulato e gruppi nested, SMTP sistema con coda autorizzata e preferenze personali, invii massivi PEC con per-mailbox grant, MFA TOTP/passkey e REST token API per read/download/send.
- **Parziale:** audit/integrità, correlazione ricevute e MIME, API RBAC custom, performance archivi grandi, notifiche per preferenze complesse e HA.
- **Non implementato:** Web Push, Microsoft 365 Graph, Exchange dedicato, ruoli custom granulari, verifica crittografica ricevute, threading RFC completo, GitHub/Docker Hub/docs.xtrapec.it pubblicati, donazioni.
- **QA prima della distribuzione:** lockfile beta.12 incorporato, Vite/TypeScript, PostgreSQL clone+restore EML, collaudi reali IMAP/SMTP/LDAP/PEC, UX responsive e security review.


---

> **0.3.0-beta.11:** UI/audit/identity redesign and explicit bulk-send access developed in source. Still open: full legacy-CSS cleanup, browser visual QA, custom RBAC, graph notifications, complete MIME/CID threads, cryptographic PEC verification, PostgreSQL scale testing, public releases.

> **Aggiornamento 0.3.0-beta.10 (24/11/2026):** campagne PEC CSV/XLSX/testo con placeholder, coda prudente e policy MFA/passkey globali/utente/gruppo sono implementate nei **sorgenti**, non collaudate in produzione. Restano aperti: RBAC personalizzabile, WebPush/Exchange/Graph, anagrafiche avanzate, firma PEC, thread MIME/CID, HA e benchmark PostgreSQL, distribuzione GitHub/Docker Hub e collaudi. Le sezioni storiche sottostanti restano per confronto.

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

> **Ancora aperto:** invii massivi, Web Push, Graph/Exchange, ruoli personalizzati, verifica firma PEC, scaling/HA, build TypeScript, collaudi e rilascio pubblico. Le sezioni storiche sotto riflettono versioni precedenti e non il riepilogo dello stato corrente.

# Roadmap — requisiti non ancora completati

**Aggiornamento beta 2:** implementati in sorgente TOTP obbligatoria agli admin e opzionale per utente, passkey WebAuthn da collaudare HTTPS, editor di regole AND/OR/NOT, paginazione e navigazione KPI. **Non implementati**: directory LDAP, gruppi e policy MFA globali/di gruppo, campagne mass mail, notifiche esterne, firma PEC verificata. [Dettagli](nuove-funzioni-030b2.md).


**Aggiornamento 0.3.0-beta.1:** UI IT/EN, lettura del messaggio originale PEC e filtri avanzati implementati nel sorgente; rimangono da collaudare prima di promuovere la release. La pipeline pubblicazione GitHub/Docker Hub è predisposta ma non eseguita. LDAP/LDAPS, gruppi/RBAC, invii massivi, Web Push/Graph/email, verifica delle firme e donate restano **non implementati**. [Dettagli](pec-originale-localizzazione-030.md) · [English](en/roadmap.md).


**Stato 23/11/2026:** questa pagina elenca attività *non implementate* nella preview 0.2.0. L'ordine è tecnico, non una promessa di date o disponibilità futura.

1. **Directory LDAP/LDAPS e RBAC:** credenziali bind cifrate, TLS/CA e filtro BaseDN, query sicure, anteprima/dry-run, mapping attributi (default e custom), gruppi, sync manuale/schedulata, password in cache facoltativa, utenti locali estesi. Necessari test contro AD/OpenLDAP e policy di disattivazione utenti senza perdere audit.
2. **Invii massivi personalizzati:** import CSV/XLSX/multiriga, validazione placeholder e indirizzi, una PEC per destinatario, coda e rate limit, ID univoco per riga, log incertezza SMTP, sospensione/ripresa manuale e monitoraggio ricevute. Necessari test anti-duplicazione SMTP.
3. **Notifiche esterne:** browser Web Push con consenso e subscription revocabili, notifiche via SMTP/Exchange/Graph con OAuth/MSAL e secret storage, preferenze utente/admin e policy per casella, deduplica.
4. **Ruoli avanzati:** modelli ruolo personalizzati con permessi granulari, gruppi di sicurezza, più assegnatari e ACL nei sistemi di audit e token.
5. **Usabilità e interfaccia:** traduzione completa IT/EN, etichette avanzate, thread di risposte con MIME originale, rubrica condivisa opzionale, filtri spam migliorati, caricamento allegati via streaming.
6. **Sicurezza PEC:** validazione di firma/timestamp/certificati delle ricevute, test e fixture da provider reali, backup/ripristino provati; conservazione digitale a norma mediante servizio esterno certificato, non surrogabile da XtraPEC.
7. **Release/marketing:** repository GitHub open source con develop/stable, CI lint/build/E2E, DockerHub multi-arch, portale `docs.xtrapec.it`, donate link configurabile, dichiarazione vulnerabilità e policy contributi.

Non utilizzare v0.2.0 su caselle PEC sensibili finché i test di integrazione e backup non siano documentati e verificati.

**Aggiornamento beta.7:** l'esportazione ZIP di fino a 50 EML selezionati e le azioni dirette/massive sono state implementate nei sorgenti, ma non ancora collaudate nel browser e sul server Ubuntu. Restano irrisolte le altre attività della roadmap.


## Beta.15 — Personalizzazione e Design Policy

Beta.15: sviluppo revisione UI globale, logo sidebar, policy v2.0 e regressione layout; runtime React completo, zoom reale, accessibilità, PostgreSQL, lockfile e provider ancora da collaudare.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).

**Stato corrente beta.26:** implementazione sorgente backup/restore selettivo, collaudo reale pending. La specifica beta25 sopra e storica. Prossime tranche approvate in ordine: copertura completa eventi sicurezza, alert/integrazione SIEM, drill di ripristino e DR (RPO/RTO, cutover e rollback), SBOM e scansione vulnerabilità, security assessment, guida hardening/checklist NIS2. Full build/PG/provider, restore e security review bloccano RC1.


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Roadmap approvata — 25/11/2026

Beta.29: sicurezza e hardening, gate residui aperti. Beta.30: PostgreSQL esterno, modale versione autenticata con release notes e verifica Docker Hub, monitoraggio spazio host (>80% arancione, >90% rosso). RC1 solo dopo collaudo manuale e approvazione: GitHub pre-release, Docker Hub tag versione e latest, stable separato; script da implementare.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.
