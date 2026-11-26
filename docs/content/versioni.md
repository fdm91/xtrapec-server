> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

> **Aggiornamento beta.27 (25/11/2026):** lockfile effettivo e SBOM delle immagini acquisiti; audit npm senza segnalazioni, gate vulnerabilità delle immagini bloccato, evidenze PostgreSQL mancanti. Vedere la [roadmap](roadmap.md). repository previsto: https://github.com/fdm91github/xtrapec.
---

## 0.3.0-beta.27 — Development preview

UI backup, policy sicurezza, Vite corretto, script lockfile/SBOM/vulnerability gate/PG reale. Schema 023 invariato. Gate reali e hardening pendenti, nessuna pubblicazione.

---

## 0.3.0-beta.25

Logging aziendale opt-in, notifiche paginabili e dismiss, ricerca uniforme, footer donazioni e warning caselle. Schema 022. Backup amministrativo pending. Development preview; QA e upgrade nel pacchetto.

> **0.3.0-beta.24 — Development preview.** Beta.24 development preview: tre fix UI, Donate me statico, prove storiche/claim/worker/checkpoint/reputazione/OAuth consolidati. Schema 021 invariato; nessun deploy o pubblicazione.

---

> **0.3.0-beta.23 — Development preview.** 0.3.0-beta.23: completion preview, 021_client_ip. Verifiche locali parziali, nessun deploy/pubblicazione. Vedere roadmap e guida upgrade.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Beta.22 include Sicurezza personale, session policy, revoca, email login e Design Policy 2.6. Migrazione additiva 020. Verificare rapporto QA per distinguere test reali e simulati.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Beta.16: ruoli, profili, LDAP scope/cache, API manage, workflow e caselle offline. Migrazione 015; development preview. [Guida completa](identita-ruoli-030b16.md).

### 0.3.0-beta.13 — sviluppo (24/11/2026)

## 0.3.0-beta.14 (24/11/2026) — sviluppo

Layout IMAP uniforme con UI/UX gate, etichette automatiche corte e colori distinti modificabili, riconciliazione per messaggi già indicizzati, filtri server-side Inbox/Inviate/Bozze/Campagne. Lockfile gestito automaticamente in build locale ma NON ancora versionato nel ZIP ufficiale; nessuna migrazione dopo `013`. 148 test backend SQLite PASS, browser/npm/PostgreSQL/provider ancora da verificare.

IMAP LIST e mappatura INBOX/Sent, etichette da cartelle, archivio IMAP esterno uno-a-uno, corretta attribuzione invii importati e QUOTA fallback; migration `013_imap_sources_archive`, 141 test SQLite PASS. Non pubblicata/deployata.

## 0.3.0-beta.12 (24/11/2026) — notifiche email, quote e Azioni utenti

Sorgente di sviluppo: menu Azioni popup con Permessi per casella, policy MFA effettiva e non fissa, monitor quote IMAP su richiesta worker, preferenze email per utente e casella, coda autorizzata con verifica opt-out, Segna tutte come lette, UI/CSS v1.2. Migrazione `012_email_preferences_quota_jobs`. Test SQLite completi 130/130 e upgrade 011→012 PASS; Vite/Docker beta.12 e PostgreSQL/provider reali da verificare. Nessun deploy beta.12.


---

## 0.3.0-beta.11 (24/11/2026) — sviluppo UI/UX e permessi

Vedi [guida interfaccia](interfaccia-audit-030b11.md) e note di rilascio incluse nei sorgenti. Nuova revisione additiva 011 e grant invii massivi default deny.

## 0.3.0-beta.10 (24/11/2026)

Sviluppo sorgenti: campagne PEC personalizzate e policy MFA/passkey globali/per utente/per gruppo. Nuova migration 010. Non distribuita: test reali ancora pendenti. [Novità](invii-massivi-030b10.md) · [MFA](policy-autenticazione-030b10.md).

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

> **Ancora aperto:** invii massivi, Web Push, Graph/Exchange, ruoli personalizzati, verifica firma PEC, scaling/HA, build TypeScript, collaudi e rilascio pubblico. Le sezioni storiche sotto riflettono versioni precedenti e non il riepilogo dello stato corrente.

# Versioni e aggiornamenti

**0.3.0-beta.3 (23/11/2026, DEVELOPMENT BETA):** fix login e UI, card KPI cliccabili, destinatari a chip, 20/100 MB allegati, filtri/paginazione server, regole annidate, gestione connessioni PEC, MFA TOTP, implementazione WebAuthn ancora da collaudare, migrazioni `004` e `005`. Non stable né pubblicata. [Note release](nuove-funzioni-030b2.md).


**0.3.0-beta.1 (23/11/2026, PREVIEW):** lettura del `postacert.eml`, filtri avanzati con ricevute nascoste di default, stato `Consegnata`/`Delivered`, layout responsive, traduzioni IT/EN e preparazione pipeline GitHub/Docker Hub. Nessuna nuova migrazione. **Non stable**, test live e build frontend Ubuntu ancora da eseguire. [Note complete](pec-originale-localizzazione-030.md).


## 0.2.0 (23 novembre 2026) — preview sviluppo

Nuove bozze, rubrica, allegati, regole/etichette, ricevute osservate, API token granulari, notifiche interne e CSV audit.

**Non installare senza backup**; migrazioni `002_operational_workflow` e `003_inapp_notifications`; verifica ancora necessaria su PostgreSQL, Docker e provider reali. Consultare `RELEASE_NOTES_0.2.0.md` nel pacchetto.

# Versioni e roadmap

## 0.1.0 — Prima base applicativa · 21 novembre 2026

**Stato:** sorgente predisposto, anteprima tecnica non ancora pubblicata/deployata; nessun tag remoto, immagine Docker Hub o docs online dichiarato.

### Funzioni incluse

- React/TypeScript, palette XtraPEC blu notte/turchese, layout responsive.
- API FastAPI, PostgreSQL, Alembic e worker di polling read-only IMAP.
- Account locali, ruoli iniziali, permessi per casella, assegnazioni, audit.
- Importazione EML, consultazione, download EML/allegati, invio testo via SMTP.
- **Regola prima sincronizzazione:** storico tutto gestito, gestito fino a data inclusa o non gestito, con snapshot persistente IMAP UIDNEXT/UIDVALIDITY e protezione dalle nuove PEC.
- Cookie di sessione, CSRF, cifratura credenziali PEC, avvio con Docker Compose.

### Qualità e convalida

- 8 test automatici del comportamento iniziale completati con successo su SQLite/IMAP simulato.
- Compilazione Python riuscita, analisi sintattica TSX riuscita, migrazione Alembic iniziale verificata su SQLite.
- Da verificare in un ambiente con connettività/npm/Docker: build frontend, build immagini, test integrazione PostgreSQL e test IMAP/SMTP su provider PEC.

### Requisiti successivi non completati

I moduli implementati in 0.2.0 rimangono preview e vanno verificati sul provider e PostgreSQL. Per l'elenco dei requisiti **non ancora sviluppati**, consultare la pagina [Roadmap](roadmap.md): LDAP/LDAPS, gruppi e RBAC avanzato, invii massivi CSV/XLSX, notifiche Push/Graph/SMTP, localizzazione completa, verifica crittografica delle ricevute e pubblicazione stabile.


## XtraPEC 0.3.0-beta.4

User/group scoped mailbox permissions, protected bootstrap owner, LDAP/LDAPS manual sync and auth, passkey HTTPS-origin diagnostics. See docs/RELEASE_NOTES_0.3.0-beta.4.md and localized identity guides.

## XtraPEC 0.3.0-beta.5

[Operazioni PEC, etichette e regole](operazioni-pec-030b5.md). Stato: sorgenti preparati; build Docker e deploy non verificati.

## 0.3.0-beta.6 - 24/11/2026 (sorgenti di sviluppo)

Vista HTML PEC isolata, etichette a contrasto, azioni singole e massive, ricerca conversazioni, audit Da -> A / CSV, permessi ricerca utente e gruppi, design system obbligatorio. Schema invariato rispetto alla beta.5 (`007_shared_labels`). 69 test backend isolati PASS; Docker/Vite, browser e PostgreSQL non ancora verificati. [Guida beta.6](interfaccia-azioni-030b6.md).


## 0.3.0-beta.7 — sorgenti di sviluppo

Azioni dirette dalla riga, menu Azioni massive e ZIP degli EML selezionati con ACL per messaggio, limite 50/100 MiB e audit. Migrazione invariata 007. Build e deploy reali pendenti. [Guida IT](azioni-massive-030b7.md) · [English](en/bulk-actions-030b7.md).


## Beta.15 — Personalizzazione e Design Policy

0.3.0-beta.15 (development): gap e padding condivisi, filtri avanzati, picker compatto, Personalizzazione, footer statico, 014_branding_settings. 155 test backend SQLite, 10 fixture Chromium; build e deploy non verificati.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.


- [0.3.0-beta.18 — development preview](pec-avanzata-030b18.md)

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

**0.4.0-rc.3 (sviluppo):** [impersonificazione amministrativa con TOTP/passkey](impersonificazione-040rc3.md). Cumulativa, non approvata per deploy/pubblicazione.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1

0.8.1 — candidata di sviluppo, schema 036_rule_run_reports; gate pubblico bloccato. [Novità](novita-081.md).


## Aggiornamento 0.8.2

[0.8.2](novita-082.md) — candidata di sviluppo, schema 036 invariato.
