> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

## Beta.28 — QA low-memory

Il limite rigido di 6 GiB del runner è stato rimosso su richiesta dell’autore (VPS IONOS da 2 GB). Sotto tale soglia viene attivato automaticamente il profilo a memoria ridotta, senza saltare test: build 1024 MiB, regressione e scanner 768 MiB, CPU limitata. I limiti sono configurabili tramite `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS`; `QA_LOW_MEMORY=1` forza il profilo. I limiti della build dipendono dal builder Docker; monitorare RAM, swap e spazio disco, eseguire in una finestra tranquilla e interrompere in caso di pressione sulle risorse. Non eseguire contemporaneamente altre attività pesanti o il full PostgreSQL. Nessun deploy, nessun mount produttivo. Un OOM, un errore di build/test o una scansione incompleta restano bloccanti; nessuna deroga HIGH/CRITICAL.

**Collaudo PostgreSQL (25/11/2026):** l'autore ha inviato l'output del test `full`: la build del runner è riuscita, ma `createdb` ha fallito sul socket Unix prima dell'avvio dei test. Causa più probabile: `pg_isready` ha rilevato il postmaster temporaneo durante l'inizializzazione Docker. Corretto lo script QA: attesa della query `SELECT 1` su TCP autenticato, timeout di connessione, comandi amministrativi TCP e raccolta di log/stato del container prima della pulizia. Controllo sintattico e percorso positivo con Docker simulato riusciti; nessun collaudo PostgreSQL reale completato. Non eseguire smoke/full su un host produttivo con 2 GB di RAM: i limiti dei due container QA raggiungono complessivamente 3,5 GiB, oltre a sistema e servizi esistenti. Preferire un host di laboratorio separato (indicativamente almeno 4–6 GiB per smoke, 8 GiB per full). Nessuna modifica alle immagini o allo schema.

> **Aggiornamento beta.27 (25/11/2026):** lockfile effettivo e SBOM delle immagini acquisiti; audit npm senza segnalazioni, gate vulnerabilità delle immagini bloccato, evidenze PostgreSQL mancanti. Vedere la [roadmap](roadmap.md). repository previsto: https://github.com/fdm91github/xtrapec.

[Requisiti di sistema e dimensionamento](requisiti-sistema.md).

---

## Beta.27 — Build e verifica

Eseguire `bash scripts/build_local_0.3.0-beta.27.sh` (solo build, risolve lockfile npm effettivo, `npm ci`); `bash scripts/qa_pg_030b27.sh smoke` e `bash scripts/security_review_030b27.sh` in laboratorio. Full 500k/15k solo con risorse dedicate. Conservare stack/mount e BACKUP_* esistenti; schema 023 invariato. Nessun deploy senza esiti.

---

## Beta.25 — Aggiornamento

Build `bash scripts/build_local_0.3.0-beta.25.sh`, migrazione 021→022 su clone, stesso stack e chiavi. Log retention/syslog off iniziali. CA personalizzata opzionale tramite `SYSLOG_CA_FILE` percorso nel container e bind mount read-only su API/worker; non cambiare trust TLS. Test rsyslog e verifica persistenza prima dell'attivazione della retention. Backup preupgrade DB+EML e restore isolato restano necessari. Il sistema backup amministrativo è in roadmap.

> **0.3.0-beta.24 — Development preview.** Upgrade schema 021 invariato, conservare stack, EML, UID e chiavi. Default WORKER_MODE=combined e WORKER_IMAP_CONCURRENCY=1; ruoli separati solo in test PG con storage condiviso e tutti beta.24+. Importazione TSR tramite CLI controllata e mount indipendenti. Donate me è link dell’autore nei sorgenti, non env. Seguire guida upgrade beta.24; restore isolato e build/lockfile obbligatori.

---

> **0.3.0-beta.23 — Development preview.** Beta.23 nuova installazione: `python3 scripts/setup_new_instance_030b23.py` crea `.env` privata solo se assente, non avvia container. Non usare per upgrade. Upgrade 020→021 additivo; backup/restore clone, worker unico, preservare chiave/mount e lockfile. Env opzionali PEC_HISTORICAL_BUNDLE, PEC_TSA_BUNDLE, PEC_TIMESTAMP_DIR (RO evidence), AUDIT_CHECKPOINT_DIR/INTERVAL_HOURS (mount indipendente, off default), WORKER_IMAP_CONCURRENCY=1 (non attivare senza collaudo).

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Per beta.22 usare script build_local_0.3.0-beta.22.sh, backup preupgrade corrispondente e verify_restore_030b22.sh; migrazione 019→020 solo su clone prima del preflight. Chiave/mount/EML invariati. SESSION_HOURS resta fallback per durata ordinaria prima del primo salvataggio amministrativo, max 43200 minuti. Cookie Secure/HTTPS in produzione.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Beta.16: usare lo script build_local_0.3.0-beta.16.sh e testare 014→015 su clone; conservare chiave/volumi e versione precedente. Lockfile e build completa pendenti. [Guida completa](identita-ruoli-030b16.md).

### Upgrade beta.13

## Build beta.14 e lockfile npm

`bash scripts/build_local_0.3.0-beta.14.sh` riusa un lockfile già risolto di beta.13/.12/.11 se i manifest sono identici o ne genera uno nel container temporaneo Node.js 22. Il Dockerfile frontend verifica `npm ci`. Il lockfile generato deve essere aggiunto ai sorgenti ufficiali prima di pubblicare: `node scripts/check_release_lockfile.cjs` blocca una release senza lockfile. Questa procedura non esegue deploy Portainer.

Eseguire la migrazione `013_imap_sources_archive` **solo dopo backup DB+EML e restore su clone PostgreSQL**. Build richiede `frontend/package-lock.json` incluso nel repository per `npm ci`; lo script `scripts/prepare_lockfile_0.3.0-beta.13.sh` può riutilizzare la risoluzione beta.11/.12 solo se il manifest delle dipendenze coincide; il registry npm non è disponibile in sandbox, quindi la build integrata va verificata su Ubuntu prima del deploy.

### Build e upgrade beta.12

Il log della VM ha confermato la build beta.11 con un `package-lock.json` generato localmente. Il bundle beta.12 richiede **lo stesso lockfile delle dipendenze**, con metadati versione aggiornati, e `npm ci` riproducibile. Consulta `docs/GUIDA_UPGRADE_XtraPEC_v0.3.0-beta.12.md`: backup con restore isolato, clone PostgreSQL, migrazione `011→012`, stesso stack Portainer senza worker prima dei test, quindi worker unico. Nessun deploy automatico.


---

> **Beta.11:** usare solo immagini con tag `0.3.0-beta.11`, migration `011_bulk_access_ui`, lockfile frontend **obbligatorio** con `npm ci`, build Vite completa e test di restore DB+EML su clone prima di aggiornare lo stack `xtrapec`. Vedi guida upgrade inclusa nel sorgente.

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Installazione

**Upgrade 0.3.0-beta.3:** versioni locali delle immagini, nuove migrazioni additive `004_admin_mailbox_rules` e `005_auth_factors`, backup DB+EML+chiave Fernet invariata, prima esecuzione senza worker e collaudo MFA obbligatorio per admin. [Procedura completa](nuove-funzioni-030b2.md).


**Upgrade 0.3.0-beta.1:** da `/opt/xtrapec/XtraPEC_v0.3.0-beta.1/` usare `scripts/preupgrade_backup_0.3.0-beta.1.sh` solo con il worker XtraPEC fermo, poi `scripts/build_local_0.3.0-beta.1.sh`; aggiornare lo stesso stack `xtrapec` con `config/compose.portainer-0.3.0-beta.1-preflight.yaml` e infine con la variante `-sync.yaml`. Nessuna nuova migrazione DB. Collaudare entrambe le lingue, filtri e lettura `postacert.eml`. Backup del database, archivio EML e Fernet invariata obbligatori. [Dettagli](pec-originale-localizzazione-030.md).


## Prerequisiti

Host Linux con Docker Engine e plugin Compose recenti, storage persistente, risoluzione DNS verso i server IMAP/SMTP del provider, backup e proxy HTTPS. Le porte IMAPS (tipicamente 993), SMTPS (465) o STARTTLS (587) dipendono dal provider, non sono valori universali.

## Docker Compose locale

```bash
cp .env.example .env
python3 -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Impostare nel `.env` una password PostgreSQL forte, la chiave Fernet generata, email/password amministratore iniziale. **Non** usare i valori segnaposto e non caricare mai il `.env` in GitHub. Per HTTP locale su loopback impostare `COOKIE_SECURE=false`; per ambienti HTTPS mantenere `true`.

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail 100 api worker
curl -fsS http://127.0.0.1:8088/api/health
```

Aprire la UI su localhost o attraverso il reverse proxy HTTPS. Effettuare il login, cambiare password amministratore e rimuovere le due variabili bootstrap dopo il primo accesso. La chiave Fernet deve rimanere invariata e salvata in luogo sicuro.

## Portainer

La variante `compose.prod.yaml` non compila le immagini e richiede `XTRAPEC_IMAGE_NAMESPACE` e `XTRAPEC_TAG`. Usarla **solo** quando le immagini per la versione selezionata risultano effettivamente pubblicate e verificate. Creare volumi persistenti. I parametri `.env` possono essere inseriti nelle variabili dello stack o nei segreti del deployment.

## Proxy HTTPS

L'immagine web pubblica solo `127.0.0.1:${APP_HTTP_PORT:-8088}`. Se il proxy è su un container separato, progettare una rete Docker privata condivisa prima di cambiare il binding. Abilitare TLS, HSTS lato proxy se appropriato, protezione dagli accessi e backup. Non esporre PostgreSQL.

## Verifiche di accettazione

1. `/api/health` restituisce `status: ok`.
2. Accesso con primo amministratore, cambio password, logout e login successivo.
3. Creazione casella di test, modalità IMAP/SMTP, selezione policy primo import, connessioni riuscite.
4. Messaggi storici classificati correttamente, nuova mail come *Da gestire*.
5. Assegnazione, restrizione accessi, download EML/allegati con audit.
6. Invio PEC da casella di test con verifica del log lato provider; non confondere `submitted` e ricevuta PEC.
7. Backup e prova di ripristino separata prima dell'utilizzo di caselle operative.

**Stato storico 0.1.0:** il server personale dell'operatore è stato successivamente avviato in Portainer (evidenza comunicata dall'utente). I test integrativi per **0.2.0** sono ancora da eseguire su quel server.


## Aggiornamento da 0.1.0 a 0.2.0 (preview)

La versione 0.2.0 introduce due migrazioni additive Alembic. **Prima** dell'aggiornamento, verificare i volumi `xtrapec_postgres_data` e `xtrapec_mail_data`, arrestare il worker, effettuare backup PostgreSQL+EML+chiave Fernet e validare il ripristino. Compilare le immagini con tag `0.2.0`, quindi aggiornare **lo stesso** stack Portainer `xtrapec` usando `config/compose.portainer-0.2.0-preflight.yaml` (worker assente). Verificare HTTP 200, migrazione completa, accesso e dati esistenti. Abilitare il worker solo dopo collaudi tramite `config/compose.portainer-0.2.0-sync.yaml`. Non eseguire downgrade DB automatici.

## Correzione build beta.3 (FIX1)

Nel primo ZIP beta.3, i pin `webauthn==3.0.1` e `cryptography==46.0.4` erano incompatibili. FIX1 imposta `cryptography==49.0.0`. Usare `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`, non la vecchia directory `/root/megapec`. Prima dell’upgrade conservare lo stack tecnico `megapec`, i volumi persistenti e la stessa Fernet key.


## Beta.4 — utenti, gruppi e passkey

Consultare [Identità, gruppi, LDAP e passkey](identita-gruppi-ldap-030b4.md). Il permesso operativo dipende dalla singola casella e dalle appartenenze ai gruppi. Passkey: accedere tramite origine HTTPS corrispondente al RP ID configurato.


## Beta.15 — Personalizzazione e Design Policy

Beta.15: `bash scripts/build_local_0.3.0-beta.15.sh` riusa o genera lockfile sul build host. Testare migrazione 014 su clone PostgreSQL; conservare stack e volumi esistenti, backup DB+EML e chiave Fernet. Lockfile da includere nel sorgente ufficiale.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

La RC3 introduce solo lo schema runtime 027; [procedura e vincoli](impersonificazione-040rc3.md). Checkpoint di sviluppo, non installare in produzione.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

0.7.0: migrazione additiva 033, stessi volumi cifrati e chiavi. Verificare backup e prova PostgreSQL prima del deploy. Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: upgrade

Migrazione 034 additiva. Conservare volumi e chiavi cifrati, eseguire QA isolato e backup prima di approvare il deploy. Non modificare Compose reale con quello di sviluppo; vedere guida upgrade.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1

Schema additivo 036; nessun nuovo parametro env o volume. Verificare backup coerente, clone e collaudo prima dell’aggiornamento. Vedere [guida 0.8.1](novita-081.md).


## Aggiornamento 0.8.2

Verificare su dati sintetici rifiuto, accesso Admin/Manager diretto e tramite gruppo, negazione operatore/Read Only, nuova assegnazione/annullamento, retention, lista e dettaglio IT/EN, hover/focus/touch, nessun HTML eseguibile. Conservare immagini 0.8.1 e backup coerente; non modificare database, rete, env o chiavi. Eseguire build e QA isolate dal nuovo SOURCE; non aggiornare Portainer o pubblicare prima dei gate previsti. Il rollback applicativo 0.8.1 non richiede downgrade di schema se la configurazione e i dati sono rimasti compatibili; in caso di incidente valutare backup e scritture successive. Nessun intervento su Personal, website, demo o NPM. Pubblicazione e produzione bloccate fino a tutti i gate, inclusa documentazione HTTPS approvata per commit/digest esatti.
