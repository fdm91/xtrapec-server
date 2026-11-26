> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

> **Aggiornamento beta.27 (25/11/2026):** lockfile effettivo e SBOM delle immagini acquisiti; audit npm senza segnalazioni, gate vulnerabilità delle immagini bloccato, evidenze PostgreSQL mancanti. Vedere la [roadmap](roadmap.md). repository previsto: https://github.com/fdm91github/xtrapec.

[Requisiti di sistema e dimensionamento](requisiti-sistema.md).

---

> **0.3.0-beta.27 — Development preview.** Revisione UI backup, policy SECURITY.md, Vite 6.4.6, collaudi PostgreSQL e supply chain predisposti. Nessuna release pubblica, lockfile/scansioni/PG reale ancora da completare.

---

> **0.3.0-beta.25 — Development preview.** Ricerca uniforme, Donate me solo footer, notifica X/Elimina tutte, syslog TLS/TCP e retention audit opt-in. Schema 022; backup integrato in roadmap, collaudi reali pendenti.

> **0.3.0-beta.24 — Development preview.** Azioni caselle esplicite, tabelle membri compatte, Donate me statico dell’autore, verifica hash e importazione TSR, claim SMTP più robusti, checkpoint con verifica precedente, test reputazione, worker IMAP opzionali. Schema 021, collaudi reali pendenti.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: completamento operatività, gruppi, IP client, promemoria push, reputazione locale, Exchange OAuth, firme storiche, checkpoint. Development preview, collaudi reali e RC1 pendenti.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

La nuova voce Sicurezza è disponibile per ogni account; Preferenze contiene solo personalizzazione utente e notifiche.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


### Beta.12: utenti, quote e preferenze (24/11/2026)

- In **Utenti e gruppi > Elenco utenti**, aprire **Azioni** su una riga per **Modifica**, **Permessi**, **Disattiva** o **Riattiva**. **Permessi** apre un modal con le autorizzazioni per singola casella. Le identità LDAP rimangono amministrate dalla directory. L'owner non si può disattivare.
- L'autenticazione forte mostrata nel modal è quella **effettiva**: l'utente normale è facoltativo senza policy, l'amministratore ha sempre un fattore forte e le policy possono imporre TOTP, passkey o entrambi a utenti/gruppi.
- In **Amministrazione > Quote e spazio caselle PEC**, **Verifica quote IMAP** richiede al worker l'aggiornamento del provider (stati in attesa/verifica/supportato/non supportato/errore). Le card casella mostrano l'ultimo snapshot, non una quota stimata. Il pulsante non opera se il worker non viene eseguito.
- La configurazione **SMTP e notifiche** contiene solo impostazioni operative essenziali. Ogni utente decide in **Preferenze** quali email ricevere (nuove PEC, assegnazioni, errori, soglie quota), poi abilita/disabilita email nuove PEC e assegnazioni per ciascuna PEC autorizzata; le impostazioni globali di invio del sistema prevalgono.
- Quando una PEC è ad accesso controllato, le email dei messaggi arrivano solo ai veri assegnatari con accesso. **Segna tutte come lette** in Notifiche modifica solo quelle visibili e autorizzate. Gli originali EML non cambiano.
- **Stato:** beta.12 preparata e verificata localmente su SQLite, non testata su provider/VM PostgreSQL o nel browser; non deployata automaticamente.


---

> **Sorgenti beta.10 (24/11/2026), non pubblicati né collaudati in produzione:** [Campagne PEC personalizzate](invii-massivi-030b10.md) e [policy MFA/passkey](policy-autenticazione-030b10.md) disponibili in development preview.

# XtraPEC 0.3.0-beta.3

**Aggiornamento 0.3.0-beta.3:** nuove card di Panoramica cliccabili, paginazione, destinatari a chip, allegati 20 MB/file e 100 MB totali, regole AND/OR/NOT, controllo stato caselle e MFA TOTP per amministratori. Passkey WebAuthn da collaudare su browser HTTPS reale. [Guida beta 2](nuove-funzioni-030b2.md) · [English](en/beta-2-updates.md).


**Novità 0.3.0-beta.1:** buste PEC leggibili direttamente, filtri avanzati, ricevute nascoste di default e UI IT/EN; [guida dettagliata](pec-originale-localizzazione-030.md).


![Marchio XtraPEC](assets/xtrapec-icon.png)

XtraPEC è un'applicazione open source per centralizzare più caselle di **posta elettronica certificata** (PEC) in un'unica interfaccia web. La release 0.2.0 estende la base 0.1.0 con: utenti locali, caselle IMAP/SMTP, sincronizzazione read-only, permessi per casella, assegnazioni, invio SMTP e audit.

!!! warning "Anteprima tecnica"
    Questa versione non è stata collaudata contro un provider PEC reale e non sostituisce la conservazione digitale a norma. Il solo esito SMTP non è prova di accettazione o consegna PEC.

L'interfaccia utilizza il blu notte e il turchese del marchio XtraPEC. Il pannello amministrativo permette la configurazione delle PEC senza riavviare il sistema; le variabili `.env` servono per il bootstrap e i segreti infrastrutturali.

## In questa guida

- [Installazione](installazione.md) con Docker Compose o stack Portainer.
- [Prima sincronizzazione](prima-sincronizzazione.md): trattamento dei messaggi storici, confini UID e recupero in caso di errore.
- [Amministrazione](amministrazione.md): caselle, permessi e utenti.
- [Operatore](operatore.md): leggere, assegnare, gestire, inviare e scaricare PEC.
- [Architettura](architettura.md), [sicurezza](sicurezza.md), [API](api.md) e [versioni](versioni.md).

La 0.2.0 include nuove bozze, rubrica personale, regole ed etichette, correlazione tecnica delle ricevute PEC **senza verifica della firma**, token API granulari e notifiche in-app. Non sono ancora operative LDAP/LDAPS, gruppi e RBAC avanzato, invii massivi, browser push/Graph/SMTP di notifica o interfaccia EN completa: vedi [Roadmap](roadmap.md).

## 0.3.0-beta.7 (sorgenti, non deployata)

[Azioni singole dirette, azioni massive e download ZIP degli EML](azioni-massive-030b7.md). Le modifiche ai messaggi non passano più dalla toolbar superiore; i download multipli applicano controlli per singolo messaggio. Build e collaudi reali pendenti.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1

[Regole, assegnazioni e report 0.8.1](novita-081.md), candidata di sviluppo.


## Aggiornamento 0.8.2

[0.8.2](novita-082.md) — candidata di sviluppo, schema 036 invariato.
