> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

> **Aggiornamento beta.27 (25/11/2026):** lockfile effettivo e SBOM delle immagini acquisiti; audit npm senza segnalazioni, gate vulnerabilità delle immagini bloccato, evidenze PostgreSQL mancanti. Vedere la [roadmap](roadmap.md). repository previsto: https://github.com/fdm91github/xtrapec.
---

## Beta.27 — Politica e verifica preliminare

SECURITY.md bilingue, canale GitHub privato da attivare; Vite 6.4.6 per [GHSA-p4f5-76q4-ffq7](https://github.com/vitejs/vite/security/advisories/GHSA-p4f5-76q4-ffq7), dev/preview localhost. Inventario dichiarato incompleto, lockfile reale e scansioni immagini con gate HIGH/CRITICAL da eseguire. Nessuna attestazione di conformità; hardening e assessment conclusivo nel prossimo passaggio.

---

## Logging aziendale e riferimenti normativi (beta.25)

D.Lgs. 138/2024 [art.24](https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2024-09-04;138) attua NIS2. Le specifiche ACN Determinazione 379907/2025, allegati 1/2, PR.PS-04 richiedono registrazione degli accessi remoti e privilegiati, disponibilità sicura dei log di sicurezza, preferibilmente centralizzata, tempi definiti e documentati in base al rischio; PR.DS-11 riguarda backup, protezione, copie offline per i sistemi rilevanti e verifica del ripristino. Il [Garante, docweb 1577499](https://www.garanteprivacy.it/home/docweb/-/docweb-display/docweb/1577499), par.4.5 prescrive almeno sei mesi per access log amministratori di sistema quando applicabile, completezza/inalterabilità/verificabilità; non tutti gli eventi applicativi. [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) riguarda ISMS organizzativo e valutazione del rischio, non durata fissa. Verificare applicabilità settoriale, obblighi privacy, finalità/minimizzazione e tempi con DPO/security officer. 184 giorni minimo prudenziale XtraPEC, 0 default nessuna cancellazione, 365 raccomandazione da approvare, non presunzione di conformità. Distinguere log audit XtraPEC da log PEC del gestore, da conservazione digitale a norma e log sistema.

Amministrazione > Registro log e syslog configura retention e collector. TLS preferito, host certificato, 6514, CA di sistema; TCP non cifrato solo su rete protetta; eventuale `SYSLOG_CA_FILE` e mount CA read-only per API/worker. Rsyslog deve ricevere RFC5424 con framing octet-counting (TCP/TLS), separare XtraPEC per app-name e ID evento, coda su disco, proteggere accessi e retention indipendente; monitorare archiviazione effettiva, capacità, perdita, duplicati, latenza. Esempio solo ricezione di test TCP su rete privata: `module(load="imtcp")` + `input(type="imtcp" port="514")`; in esercizio configurare TLS con certificati e ACL secondo documentazione rsyslog e non esporre la porta a Internet. Test GUI controlla handshake, non memorizzazione. Invio audit metadati strutturati, niente corpo/segreti, no storico automatico, coda transazionale e ID per dedup. Invio riuscito non è ACK di persistenza; backlog in caso di outage. Monitoraggio mostra snapshot ultimo check, ultimo invio, errore e arretrato. Worker coordinatore necessario; un solo coordinatore rimane default. In assenza di successo non cancellare queue; retention preserva prove invii incerti e vecchi non esportati se syslog attivo. Checkpoint esterni e prove scadenza HMAC non sostituiscono storage immutabile. Evitare cancellazione automatica se legal hold (0 disabilita); futuro hold granulare e gestione prove ancora da sviluppare.

**Gap aziendali prima di dichiarare aderenza:** completare copertura eventi di sicurezza (inclusi errori MFA, accessi API e amministrativi), logs OS/reverse proxy/PostgreSQL/Docker, monitoraggio NTP/clock, accessi e integrità end-to-end collector, retention e legal hold documentati, alert SIEM/incident response, incidenti NIS2 e procedure di notifica, backup DB+EML+config indipendente con restore periodico/RPO/RTO, gestione vulnerability e patch, SBOM/CI/CD/security assessment, threat model, RBAC e test. XtraPEC non può certificare il sistema informativo o l'azienda. Non attestare conformità senza verifiche e evidenze.

> **0.3.0-beta.24 — Development preview.** Donate me immutabile via UI/API. Verifica hash e snapshot CA/CRL/TSR; importazione validata e non sovrascrivente; nessuna marca retroattiva. Checkpoint successivo solo dopo verifica precedente. Claim SMTP singolo e CAS senza replay; worker IMAP dedicati sperimentali su PG con lock per casella e connessione non sostituibile. Token OAuth2 Bearer e TLS obbligatori. Gate reali ancora aperti.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: header IP validi solo da proxy esplicitamente attendibili; XFF da destra, Uvicorn no proxy headers, no modifica storico. Niente conversione automatica legacy role, nessun replay incerto. Audit checkpoint HMAC esatto insieme ID su storage indipendente, legacy baseline non autenticazione retroattiva. Trust storico CA/CRL e TSR RFC3161 esatti richiesti. Real provider/PG/security gate aperti.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Sessioni server-side con scadenza assoluta; cookie HttpOnly Secure (produzione), SameSite Strict, CSRF per mutazioni; Ricordami esplicito solo se autorizzato, max 30 giorni, non rinnovo automatico né bypass MFA. Prima configurazione fattori obbligatori resta sessione ordinaria limitata. Disabilitazione Ricordami revoca persistenti; cambio password revoca altre sessioni/challenge, la normale variazione TTL è prospettica. Email security_login in lingua utente via outbox dopo autenticazione completa, anche dopo enrollment obbligatorio; nessun token o link. Indirizzo/account rivalidati al dispatch, non replay SMTP incerto. IP peer e user-agent dichiarato non sono identità affidabili; valori legacy sconosciuti, non si fidano header proxy arbitrari. Conservazione DB da proteggere; nessuna geolocalizzazione.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Cache LDAP off, massimo 24 ore, MFA, nessun fallback su bind/TLS rifiutati. I ruoli PEC non elevano a admin; download/workflow e ACL server-side. Verificare su LDAP/PG reali. [Guida completa](identita-ruoli-030b16.md).

### Archivi PEC esterni — beta.13

## Beta.14 — integrità e accesso ai filtri

La rinomina e il ricollegamento sono limitati alle etichette automatiche, senza cancellazioni o riscritture di EML e cursori UID. Il colore di etichetta richiede privilegi di gestione e genera audit. Filtri messaggi/campagne/bozze verificano permessi lato backend prima della paginazione. Mancano ancora E2E su PostgreSQL/provider e browser.

I parametri di archivio contengono una seconda credenziale IMAP, cifrata tramite la chiave Fernet invariata. Il backend non restituisce la password e impedisce cambio identificativo remoto con storico già importato. Il restore deve includere DB, EML e segreti fuori dal repository. La migrazione `013` è additiva.

### Beta.12: utenti, quote e preferenze (24/11/2026)

- In **Utenti e gruppi > Elenco utenti**, aprire **Azioni** su una riga per **Modifica**, **Permessi**, **Disattiva** o **Riattiva**. **Permessi** apre un modal con le autorizzazioni per singola casella. Le identità LDAP rimangono amministrate dalla directory. L'owner non si può disattivare.
- L'autenticazione forte mostrata nel modal è quella **effettiva**: l'utente normale è facoltativo senza policy, l'amministratore ha sempre un fattore forte e le policy possono imporre TOTP, passkey o entrambi a utenti/gruppi.
- In **Amministrazione > Quote e spazio caselle PEC**, **Verifica quote IMAP** richiede al worker l'aggiornamento del provider (stati in attesa/verifica/supportato/non supportato/errore). Le card casella mostrano l'ultimo snapshot, non una quota stimata. Il pulsante non opera se il worker non viene eseguito.
- La configurazione **SMTP e notifiche** contiene solo impostazioni operative essenziali. Ogni utente decide in **Preferenze** quali email ricevere (nuove PEC, assegnazioni, errori, soglie quota), poi abilita/disabilita email nuove PEC e assegnazioni per ciascuna PEC autorizzata; le impostazioni globali di invio del sistema prevalgono.
- Quando una PEC è ad accesso controllato, le email dei messaggi arrivano solo ai veri assegnatari con accesso. **Segna tutte come lette** in Notifiche modifica solo quelle visibili e autorizzate. Gli originali EML non cambiano.
- **Stato:** beta.12 preparata e verificata localmente su SQLite, non testata su provider/VM PostgreSQL o nel browser; non deployata automaticamente.


---

> **Beta.11:** i grant esistenti hanno `can_bulk_send=false` dopo migrazione, e il worker ricontrolla il diritto subito prima di ogni messaggio. Aggiornamento locale identità con protezione owner/ultimo admin. I nomi rubrica sono privati; visualizzazione del mittente non altera EML.

## Beta.10 — sicurezza invii massivi e autenticazione

Le campagne sono disabilitate di default e ogni tentativo SMTP viene persistito prima della connessione, senza retry automatici per gli esiti ambigui. Le policy MFA/passkey di utente, gruppo e globale si cumulano; l'accesso alle PEC è negato durante la configurazione obbligatoria dei fattori. Sono richiesti test E2E e restore PostgreSQL prima del deploy. [Campagne](invii-massivi-030b10.md) · [Policy](policy-autenticazione-030b10.md).

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Sicurezza, backup e rollback

**Sicurezza 0.3.0-beta.3:** MFA TOTP obbligatoria per gli amministratori dopo onboarding, sessioni precedenti prive di verifica forte limitate; segreti cifrati con Fernet, OTP monouso, sfide brevi e rate limit. WebAuthn richiede HTTPS con origin/RP ID, verifica browser reale non ancora eseguita. Upload grandi consumano più RAM. [Guida](nuove-funzioni-030b2.md).


**Sicurezza 0.3.0-beta.1:** la busta PEC originale non viene alterata; il corpo `postacert.eml` viene presentato come testo non eseguibile. Le ricevute nascoste sono comunque conservate e non verificano firme digitali. La reindicizzazione dei messaggi storici è disattivata per impostazione predefinita; usare solo dopo backup con worker fermo. [Procedure](pec-originale-localizzazione-030.md).


## Principi adottati

- IMAP/SMTP obbligatoriamente cifrati via TLS (SSL o STARTTLS).
- Credenziali PEC cifrate nel database (`APP_ENCRYPTION_KEY` / Fernet); chiave da custodire e sottoporre a backup separato dal DB.
- Password utenti locali verificate via Argon2id.
- Cookie di sessione `HttpOnly`, `Secure` per HTTPS e `SameSite=Strict`; antifrode CSRF con header `X-CSRF-Token` validato su ogni API mutativa autenticata.
- RBAC per casella e accesso ai messaggi controllato sul backend.
- Audit con data/operatore, mailbox e ID messaggio; non contiene password o testo PEC.
- Nginx con intestazioni di sicurezza e rate limit sull'accesso; accesso HTTP pubblico non previsto senza reverse proxy TLS.
- Nessuna eliminazione/cambio flag IMAP da parte del worker.

## Misure necessarie all'operatore

1. Pubblicare **solo** dietro HTTPS con proxy configurato e `COOKIE_SECURE=true`. Non aprire il database a Internet.
2. Eseguire test su PEC non critiche prima di usare caselle produttive.
3. Gestire e ruotare i segreti tramite strumenti dedicati, mai nei repository o negli issue.
4. Restrizioni firewall di egress verso i provider IMAP/SMTP previsti, patch regolari delle immagini e monitoraggio di spazio/risorse.
5. Verificare che i log applicativi e reverse proxy non raccolgano credenziali o corpi PEC.

## Backup minimo e recupero

```bash
# Dump solo su storage affidabile e con adeguata protezione accessi
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > xtrapec-db.dump
```

Oltre al dump, salvare **in modo consistente** il volume `mail_data` (snapshot a servizi quiescenti), il segreto Fernet, i manifest Compose e la versione dei container. Proteggere e cifrare i backup, applicare retention e testare periodicamente il ripristino su un ambiente isolato. Un backup del solo DB **non** permette di scaricare gli EML; un backup del solo EML **non** conserva assegnazioni e audit.

## Upgrade e rollback

Prima di aggiornare: confermare la versione applicativa, effettuare backup DB + EML + secret, leggere release notes e migrazioni, testare in staging. Dopo deploy: verificare health, login, sync e invio di prova. In caso di regressione, ripristinare immagini precedenti **e** backup del database compatibile. Non utilizzare `alembic downgrade` in produzione senza un piano esplicito: può distruggere dati.

!!! danger "Stato della release"
    La 0.2.0 è una preview tecnica, non ha un audit di sicurezza indipendente né un test di resilienza su provider PEC reali. Non distribuire come sistema primario per posta legalmente rilevante senza verifica e hardening aggiuntivi.


## Sicurezza 0.2.0 e limiti

Token esterni salvati con hash SHA-256 e limitati a caselle/scope espliciti; audit, revoca e scadenza. Gli allegati di bozza usano percorsi opachi, verifica tipo/limiti/filename. In caso di timeout SMTP il sistema non ritenta automaticamente. Le notifiche ricontrollano i permessi prima di mostrare i contenuti.

Le ricevute PEC correlate **non** costituiscono validazione crittografica: verificare firma/certificato su provider o processo indipendente. Il backup PostgreSQL+EML va testato, non basta crearne i file.


## Beta.4 — autorizzazioni

Vedere [ACL gruppi e LDAP](identita-gruppi-ldap-030b4.md): autorizzazioni server-side deny-by-default, owner protetto, LDAP senza password caching e TLS validato.

## Beta.5 — sicurezza

Conferma e nota obbligatorie vengono validate sul server; readonly non può modificare stato o etichette. La migrazione `007_shared_labels` è additiva e necessita backup e verifica PostgreSQL prima del deploy.

## Beta.6 - corpo HTML e audit

Il messaggio HTML deve essere sanificato lato server e visualizzato esclusivamente in iframe senza origine privilegiata, con CSP che nega script, form e richieste remote. Non usare `dangerouslySetInnerHTML` per MIME sconosciuto. Originale EML immutabile. Export audit e ricerca conversazioni sono sottoposti a controllo ACL server-side. Vedere `docs/UX_UI_DESIGN_SYSTEM.md`.


## Beta.15 — Personalizzazione e Design Policy

Logo: scritture solo admin autenticato con CSRF; immagine raster ricodificata tramite Pillow, metadati rimossi, nessun SVG/HTML/URL remoto, limite 1 MiB/1600×600; risposta autenticata PNG e nosniff. Audit senza contenuto immagine. Il backup database comprende il logo.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.


- [Verifica CMS: integrità, non attendibilità](pec-avanzata-030b18.md)

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.

## RC2: revisione del rischio residuo

Report scanner originali intatti, prove per singolo finding associate al digest, nessuna esclusione automatica. Applicabilità incerta o confermata, evidenze incomplete o scadute e correzioni obbligatorie mancanti bloccano il rilascio. Verificare gli advisory OpenSSL CMS/CRL, anche se di severità inferiore. Le prove sintetiche non attestano conformità o sicurezza assoluta.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

[Impersonificazione amministrativa](impersonificazione-040rc3.md): prova TOTP/passkey monouso, durata ≤15 minuti, ACL effettive, nessun token target, scritture bloccate, audit dell’attore reale e revoca/expiry fail-closed.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

Prova MFA amministrativa fresca legata a sessione, attore, target e operazione; niente OTP email o bypass di login recente. Placeholder HTML solo testo, escaping e sanitizzazione, ACL per distribuzione e invio. Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: credenziali temporanee

Flag persistente, non aggirabile via API, policy complessità applicata, niente remember me. MFA prima del cambio; verifica amministrativa avviata prima dei moduli, consumata atomicamente alla mutazione e limitata a 90s. Nessuna prova o password salvata nel browser.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1

Report delle esecuzioni: accesso al solo autore con ACL attuali, audit download, dati minimizzati e scadenza di sette giorni. Nessuna formula Excel o accesso pubblico. Rifiuto limitato alla propria assegnazione. Vedere [guida 0.8.1](novita-081.md).


## Aggiornamento 0.8.2

`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.



### 0.8.2 REV2 — condizioni del rifiuto

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati. `can_reject_assignment` e il POST reject-assignment condividono le condizioni; HTTP 409 con lease attivo, 403 se non autorizzato. Nessuna modifica allo schema o ampliamento ACL.
