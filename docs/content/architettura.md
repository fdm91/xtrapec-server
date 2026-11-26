> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

## Beta.25 — Pipeline log e notifiche

Nuove tabelle `log_policy`, `audit_forward`, `audit_expiry` e indice notifiche. Audit+outbox nella stessa transazione; thread coordinatore inoltra batch su TLS/TCP con ID stabile e backoff, lock destinazione. Retention opt-in, prove HMAC e verifica checkpoint esterno; non elimina PEC. SQL ACL e conteggi prima della paginazione notifiche. Database invariato nei volumi, head 022. Backup gestito pianificato separatamente (roadmap).

> **0.3.0-beta.24 — Development preview.** Coordinatore singolo con eventuali processi IMAP-only sperimentali, lock PG per casella sulla connessione ORM fisica non sostituibile; nessun worker extra di default. Claim campagna univoco EML, CAS e riconciliazione storica verificata. Archivio audit indipendente autenticato prima della successione. Nessuna nuova tabella, schema 021.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: worker unico coordinatore, opzionale pool IMAP PostgreSQL 1–4 sessioni indipendenti, claim campagna row locks, tentativi durevoli e riconciliazione automatica limitata senza replay. Audit snapshot JSONL esatto, indipendente, HMAC; schema 021 settings e preferenza reminder. HA multi-nodo non collaudata.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Migrazione 020 aggiunge session_settings, sessions.remembered/login_ip/user_agent, login_challenges.remember_requested e indice sessioni user_id/expires_at. Nessuna riscrittura EML o credenziali. Emissione sessione e accodamento avviso nello stesso flusso DB; worker posta di sistema rivalida il destinatario. Riuso RBAC, CSRF, MFA e outbox; nessun nuovo servizio.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Migrazione 015: modelli ruolo collegati a grant materializzati, profili JSON, ambiti LDAP e verificatore cache Argon2id, contatore accessi IMAP consecutivi; nessuna riscrittura EML. [Guida completa](identita-ruoli-030b16.md).

### IMAP namespaces — beta.13

## Beta.14 — indicizzazione etichette e ricerca

Il worker mantiene la correlazione tra `MessageImapLocation`/`MessageArchiveLocation` e le `MessageLabel`. La riparazione è idempotente e a batch massimo 500 per invocazione. I filtri di ricerca sono in SQL, sopra la query che applica ACL per casella, utente e gruppo, prima di `COUNT`, ordinamento e `OFFSET/LIMIT`. Non modifica gli EML.

Una casella principale ha una INBOX primaria, eventuali cartelle aggiuntive etichettabili e una Sent; tutte usano UIDVALIDITY indipendente. Un archivio esterno opzionale è **un secondo login IMAP** con una sola relazione per casella e tabelle di cursori separate; nessun SMTP. Vecchi record `kind=archive` nella sorgente principale non sono convertiti.

### Beta.12 — coda e monitor

L'API autorizzata salva la richiesta di refresh quote nel DB; il worker **singolo** gestisce fino a due caselle a ciclo e aggiorna i relativi snapshot ogni sei ore circa. Le email di notifica restano nel sistema outbox, con scope utente/casella/messaggio e ricontrollo ACL/opt-out **prima** della connessione SMTP. SMTP incerto non viene ritentato automaticamente. Nessuna elaborazione parallela HA è ancora supportata. Nuova migrazione `012_email_preferences_quota_jobs`.


---

> **Beta.11:** migrazione additiva `011_bulk_access_ui`, controllo `can_bulk_send` su grant per utente/gruppo, approvazione lato API e worker, filtro rubrica privata e snapshot QUOTA senza call IMAP sincrona nel rendering. UI governata da componenti/tokens centrali.

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Architettura tecnica

**Architettura 0.3.0-beta.3:** nuove tabelle `login_challenges`, `passkeys`; colonne MFA su `users` e `sessions`, descrizione su `mailboxes` e AST JSON su `assignment_rules`. Migrazioni `004→005` additive. Nessun nuovo servizio/container; il worker resta unico. [Dettagli](nuove-funzioni-030b2.md).


**Architettura 0.3.0-beta.1:** nessuna migrazione aggiuntiva; la lettura dei corpi PEC avviene a richiesta dagli EML persistenti. Ricerca nel corpo per vecchi messaggi solo dopo reindicizzazione opzionale. Testi IT/EN centralizzati e controlli CI; distribuzione pubblica predisposta, non effettuata. [Dettagli](pec-originale-localizzazione-030.md).


```text
Browser (HTTPS al reverse proxy)
             |
      Nginx + React
             |
         FastAPI ───────── PostgreSQL 17
             |                  |
    storage EML (volume)  utenti, grant, messaggi,
             |            cursori, sessioni, audit
       worker IMAP --------------+
             |
      IMAP TLS read-only
             |
          PEC provider

    FastAPI ─── SMTP TLS ──> PEC provider (submission only)
```

## Componenti

- `db`: PostgreSQL 17 con volume persistente `postgres_data`, senza port pubblica.
- `migrate`: job one-shot Alembic che deve terminare con esito positivo prima di avviare API e worker.
- `api`: FastAPI Python, session cookie autenticata e token CSRF distinto.
- `worker`: un'istanza, sincronizzazione per UID read-only, una casella alla volta, polling configurabile.
- `web`: React compilato staticamente e servito da Nginx, reverse proxy verso `/api/`.
- `mail_data`: volume con EML originali, permessi restrittivi, percorsi per mailbox e UIDVALIDITY.

Il **confine iniziale dello storico** usa UIDNEXT/UIDVALIDITY IMAP: [prima sincronizzazione](prima-sincronizzazione.md). Non si usano chiamate IMAP che spostano, cancellano o marcano `Seen`.

## Dati e backup

Le tabelle di base sono `users`, `sessions`, `mailboxes`, `mailbox_grants`, `messages`, `message_reads`, `audit_events`; la 0.2.0 aggiunge `contacts`, `drafts`, `draft_attachments`, `labels`, `message_labels`, `assignment_rules`, `pec_receipts`, `api_tokens`, `notifications`. Il contenuto EML è su volume separato: database ed EML devono essere recuperabili **insieme** da un backup consistente. Il DB contiene la password IMAP/SMTP **cifrata**, mentre la chiave rimane in configurazione esterna.

## Limitazioni tecniche dichiarate

In 0.2.0 le ricevute PEC sono correlate ai messaggi in uscita sulla base di `daticert.xml` e Message-ID, **ma le firme digitali dei gestori non sono verificate**. L'app non sposta o elimina messaggi dal provider. È prevista una sola cartella IMAP configurata per casella (predefinita INBOX). Non esistono ancora job queue distribuite, HA worker, indicizzazione full text avanzata o directory LDAP. Sono disponibili API Bearer limitate alle caselle e agli scope assegnati.


## Beta.15 — Personalizzazione e Design Policy

La migrazione additiva 014 aggiunge `branding_settings` singleton nel PostgreSQL. Logo normalizzato PNG e revisione SHA-256; nessun file/volume o credenziale nuova. CSS condiviso tramite tokens/components, con policy v2.0 e AGENTS.md nel repository.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

[Impersonificazione](impersonificazione-040rc3.md): sessione parent dell’amministratore con identità effettiva target risolta centralmente, contesto richiesto e route allowlist; stato runtime escluso dai backup.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

033 aggiunge restricted e signature_audiences; backup mantiene supporto agli archivi cifrati 032. Nessuna ricifratura EML. Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: schema 034

Colonna users.password_change_required additiva, default false; gate in current_user, serializer auth, token API e lock su reset/cambio password. Binding e default firma serializzati sulla casella. Backup 034 e import legacy 033/032.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1


Le rotte esistenti `/api/v1/workflow/mailboxes/{box_id}/rules/{rule_id}/preview`, `/rule-runs/latest`, `/rule-runs/{run_id}/confirm` e `/cancel` (relative alla casella) mantengono il contratto precedente. Campi aggiuntivi: `total` (intero o null per legacy), `confirmed_at` (timestamp o null), `failed_count` (intero), `error_code` (codice o null), `report_available` (booleano). Nuovo GET `/api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it|en` (default it): sessione e autorizzazioni del job; 409 se report non disponibile. `completed` con fallimenti indica completamento con errori; `failed` indica arresto del job. Nessun replay automatico. Schema `036_rule_run_reports` additivo da `035_rule_runs`: quattro colonne e tabella `rule_run_results`; nessuna riscrittura PEC. I backup applicativi accettano schema 035 compatibile e non esportano i job/report temporanei; nel ripristino vengono azzerati. Backup fisici coerenti includono i job. Concludere/annullare i job prima del freeze. Nessun downgrade automatico; rollback coerente dati/immagini/configurazione/chiavi, riconciliare scritture e invii successivi.



## Aggiornamento 0.8.2

`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.



### 0.8.2 REV2 — condizioni del rifiuto

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati. `can_reject_assignment` e il POST reject-assignment condividono le condizioni; HTTP 409 con lease attivo, 403 se non autorizzato. Nessuna modifica allo schema o ampliamento ACL.
