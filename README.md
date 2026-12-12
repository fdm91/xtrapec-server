<p align="center"><img src="assets/xtrapec-wide.png" alt="XtraPEC" width="360"></p>

# XtraPEC

[Italiano](#italiano) · [English](#english) · [Website](https://xtrapec.it/) · [Documentation](https://docs.xtrapec.it/)

## Italiano

XtraPEC è un software open source e self-hosted per la gestione della posta elettronica certificata (PEC), destinato a privati, professionisti e organizzazioni.

**Stato:** 1.0.0 è la prima stable in preparazione, ancora candidata privata. Le immagini e i tag pubblici descritti sotto costituiscono il contratto di distribuzione previsto: non sono ancora attestati come installabili. Non utilizzare la candidata in produzione.

### Funzionalità

- Caselle PEC multiple IMAP/SMTP, archivio EML originale e correlazione ricevute.
- Modalità Personal ed Enterprise, utenti e gruppi, RBAC e autorizzazioni per casella.
- Autenticazione locale o LDAP/LDAPS, MFA e passkey.
- Assegnazioni, ricerca, etichette, regole, audit e statistiche.
- Composizione, rubrica, invii massivi individuali, notifiche e API.
- Backup selettivi cifrati; PostgreSQL 17 integrato o esterno; UI responsive IT/EN con temi chiaro e scuro.

### Documentazione e requisiti

La documentazione completa, versionata, di installazione, amministrazione, utilizzo, configurazione, API, sicurezza, backup/ripristino e aggiornamento è su **[docs.xtrapec.it](https://docs.xtrapec.it/)**. Selezionare la versione corrispondente alla release. Per la prima release è prevista la piattaforma Linux AMD64, Docker Engine e Docker Compose v2 oppure Portainer Docker Standalone. Dimensionare memoria, CPU e storage secondo i requisiti della versione e il volume di PEC. Configurare DNS, reverse proxy HTTPS, spazio persistente e backup prima di collegare caselle reali.

### Immagini e versioni

| Riferimento richiesto (previsto) | Significato |
|---|---|
| `fdm91/xtrapec:latest` | Ultima stable approvata. |
| `fdm91/xtrapec:stable` | Identico digest di latest per piattaforma. |
| `fdm91/xtrapec:X.X.X` | Versione esatta immutabile; sostituire X.X.X con una versione realmente pubblicata. |

XtraPEC usa Docker Compose, non un container monolitico. `fdm91/xtrapec` è il nome richiesto per un alias API pubblico da implementare e verificare nel publisher. Il contratto attuale prevede `fdm91/xtrapec-api` (API, migrator e worker), `fdm91/xtrapec-web` (interfaccia) e `fdm91/xtrapec-postgres` (database integrato). Nessun alias viene dichiarato disponibile prima del readback del registry. Per installare, usare il Compose della release approvata, che contiene i digest esatti di tutte le immagini, non sostituire arbitrariamente i riferimenti con un singolo tag. Le notifiche push native Android non sono disponibili nella 1.0.0: nessun gateway è richiesto o contattato. Il gateway opzionale self-hosted è pianificato per la 1.1.0; Web Push browser, email e notifiche interne restano distinti.

### Installazione — Docker Compose

Dopo la pubblicazione, scaricare gli asset della versione approvata (Compose integrato, esempio ambiente, manifest e checksum) da [GitHub Releases](https://github.com/fdm91/xtrapec-server/releases) o dai link ufficiali della versione su [docs.xtrapec.it](https://docs.xtrapec.it/). Verificare checksum e digest, creare una directory/progetto nuovi. Salvare il Compose integrato come `compose.yaml` e l'esempio come `.env.example`. Non usare i template interni delle candidate.

```bash
umask 077
cp .env.example .env
chmod 600 .env
# Compilare .env con il proprio editor; non stampare i segreti.
docker compose -p xtrapec-new config --quiet
docker compose -p xtrapec-new config --images
docker compose -p xtrapec-new pull
docker compose -p xtrapec-new up -d --no-build db migrate api web
docker compose -p xtrapec-new ps -a
curl -fsS http://127.0.0.1:8088/api/health
```

Generare password database e bootstrap univoche e una chiave Fernet di 32 byte URL-safe base64, salvandole in un secret manager. Impostare `POSTGRES_PASSWORD`, `APP_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` e le altre variabili richieste dal file della release. Non cambiare chiavi di istanze esistenti. Configurare proxy HTTPS verso web (loopback host 8088 di default, porta interna 8080), cookie secure e origin/RP ID per passkey. Verificare migrator Exited (0), API healthy, accesso iniziale e MFA, quindi attivare un solo worker:

```bash
docker compose -p xtrapec-new up -d --no-build worker
docker compose -p xtrapec-new ps -a
```

Per PostgreSQL esterno usare la variante ufficiale senza db, con TLS verify-full, CA e password file secondo la guida. Lo schema di destinazione della candidata privata 1.0.0 è `038_provider_retention` (qualificazione della nuova versione pendente).

### Installazione — Portainer

In Docker Standalone creare uno stack nuovo, caricare il Compose della release e compilare le variabili senza condividere segreti. Usare il profilo preflight senza worker; per proxy nello stesso Engine usare la variante proxy con rete e alias univoci (web:8080). Verificare migrazione, health, HTTPS, login e MFA prima di passare al profilo completo conservando nome, volumi e chiavi. Non pubblicare porte DB/API. I file e le procedure integrali per ogni topologia sono nella documentazione ufficiale.

### Aggiornamento e sicurezza

Consultare le release notes e le istruzioni della versione; verificare compatibilità/schema, backup coerente di DB, PEC e chiavi, prova di restore e rollback, quindi usare il nuovo Compose con digest approvati. Nessun aggiornamento automatico indiscriminato. Non eliminare volumi né effettuare downgrade del solo tag dopo una migrazione. Segnalare problemi di sicurezza tramite [SECURITY.md](SECURITY.md), senza PEC, credenziali o dati personali nelle issue. XtraPEC non è una certificazione di conservazione digitale a norma.

## English

XtraPEC is open-source, self-hosted certified email (PEC) management software for individuals, professionals and organizations.

**Status:** 1.0.0 is the first stable in preparation, still a private candidate. The public images and tags below describe the intended distribution contract, not verified available downloads. Do not deploy this candidate in production.

### Features

- Multiple IMAP/SMTP PEC mailboxes, original EML archive and receipt correlation.
- Personal and Enterprise modes, users/groups, RBAC and mailbox permissions.
- Local or LDAP/LDAPS authentication, MFA and passkeys.
- Assignments, search, labels, rules, audit and statistics.
- Compose, address book, individual bulk sends, notifications and APIs.
- Encrypted selective backups; integrated or external PostgreSQL 17; responsive IT/EN UI with light and dark themes.

### Documentation and requirements

Complete versioned installation, administration, user, configuration, API, security, backup/restore and upgrade documentation: **[docs.xtrapec.it](https://docs.xtrapec.it/)**. Select the matching release version. The first release targets Linux AMD64, Docker Engine with Docker Compose v2 or Portainer Docker Standalone. Size CPU, memory and storage according to the version's requirements and mailbox workload. Configure DNS, HTTPS reverse proxy, persistent storage and backups before connecting real mailboxes.

### Images and versions

| Requested reference (planned) | Meaning |
|---|---|
| `fdm91/xtrapec:latest` | Latest approved stable. |
| `fdm91/xtrapec:stable` | Same platform digest as latest. |
| `fdm91/xtrapec:X.X.X` | Immutable exact version; replace X.X.X with an actually published version. |

XtraPEC uses Docker Compose, not a monolithic container. `fdm91/xtrapec` is the requested public API alias to implement and verify in the publisher. The current contract uses `fdm91/xtrapec-api` (API, migrator and worker), `fdm91/xtrapec-web` (UI) and `fdm91/xtrapec-postgres` (integrated database). No alias is claimed available before registry readback. Install with the approved release Compose and exact digests for every image, not by replacing all references with one tag. Native Android push is unavailable in 1.0.0: no gateway is required or contacted. An optional self-hosted gateway is planned for 1.1.0; browser Web Push, email and in-app notifications remain separate.

### Installation — Docker Compose

After publication, download the approved version's integrated Compose, environment example, manifest and checksums from [GitHub Releases](https://github.com/fdm91/xtrapec-server/releases) or the official versioned [documentation](https://docs.xtrapec.it/). Verify checksums and digests, create a new directory/project, and save the integrated Compose as `compose.yaml` and the example as `.env.example`. Do not use internal candidate templates.

```bash
umask 077
cp .env.example .env
chmod 600 .env
# Edit .env locally; do not print secrets.
docker compose -p xtrapec-new config --quiet
docker compose -p xtrapec-new config --images
docker compose -p xtrapec-new pull
docker compose -p xtrapec-new up -d --no-build db migrate api web
docker compose -p xtrapec-new ps -a
curl -fsS http://127.0.0.1:8088/api/health
```

Generate unique database and bootstrap passwords and a URL-safe base64 Fernet key of 32 bytes; retain them in a secret manager. Set `POSTGRES_PASSWORD`, `APP_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` and any other required variables from the release example. Preserve existing installation keys. Configure HTTPS reverse proxy to web (host loopback 8088 by default, internal port 8080), secure cookies and passkey origin/RP ID. Verify migrator Exited (0), healthy API, first login and MFA; then enable one worker:

```bash
docker compose -p xtrapec-new up -d --no-build worker
docker compose -p xtrapec-new ps -a
```

For external PostgreSQL, use the official variant without db and TLS verify-full, CA/password files as documented. The private 1.0.0 candidate targets `038_provider_retention` (new-version qualification pending).

### Installation — Portainer

In Docker Standalone, create a new stack and load the release Compose and environment variables without disclosing secrets. Start with the preflight profile without the worker; for a reverse proxy in the same Engine use the proxy variant and a unique network alias (web:8080). Verify migration, health, HTTPS, login and MFA before applying the full profile while retaining stack name, volumes and keys. Do not expose DB/API ports. Complete files and topology-specific procedures are in the official documentation.

### Upgrades and security

Review release notes and version-specific instructions, compatibility/schema, coherent DB/mail/key backups, restore rehearsal and rollback, then use the new approved digest-pinned Compose. Avoid indiscriminate automatic upgrades. Never delete volumes or roll back only the image tag after a migration. Report vulnerabilities through [SECURITY.md](SECURITY.md); never disclose PEC content, credentials or personal data in issues. XtraPEC is not a legal-preservation certification.

## Licenza / License

[MIT License](LICENSE) for original code / per il codice originale. Third-party components retain their own licenses. / I componenti terzi conservano le rispettive licenze. Donazioni volontarie, nessun paywall. / Voluntary donations, no paywall. [Official website](https://xtrapec.it/).

## Third-party licenses / Licenze di terzi

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [LICENSES/](LICENSES/README.md). Preliminary 0.8.3 collection; redistribution and source-availability checks remain required. / Raccolta preliminare per la futura 0.8.3; verifiche di redistribuzione e disponibilità dei sorgenti ancora obbligatorie.

## Disclaimer / Esclusione di responsabilità e non affiliazione

### Italiano

XtraPEC è un progetto software indipendente per la gestione di caselle PEC. Non è un gestore PEC, un prestatore di servizi fiduciari qualificato o un servizio di conservazione digitale a norma. Non è affiliato, sponsorizzato, approvato, autorizzato o gestito da XPEC, Xtranet o altri titolari di marchi, denominazioni o prodotti omonimi o simili. I marchi e le denominazioni di terzi appartengono ai rispettivi titolari; eventuali riferimenti sono esclusivamente identificativi e non implicano approvazione, associazione o concessione di diritti sui marchi.

Il codice originale del progetto è offerto secondo la licenza MIT. I componenti di terzi restano soggetti alle rispettive licenze e avvisi. **IL SOFTWARE È FORNITO "COSÌ COM'È", SENZA GARANZIE DI ALCUN TIPO**, espresse o implicite, comprese commerciabilità, idoneità a uno scopo particolare e non violazione di diritti altrui. Nei limiti consentiti dalla legge applicabile, gli autori e i titolari dei diritti non rispondono di pretese, danni o altre responsabilità derivanti dal software, dal suo uso o da altre operazioni relative ad esso. Nessuna garanzia di disponibilità, integrità, sicurezza, consegna dei messaggi o conformità normativa è prestata. L'utilizzatore deve verificare l'idoneità dell'installazione, custodire i dati e i backup e rispettare gli obblighi applicabili e le condizioni del proprio gestore PEC. Restano impregiudicati i diritti e le responsabilità inderogabili per legge.

### English

XtraPEC is an independent software project for managing PEC mailboxes. It is not a PEC provider, a qualified trust service provider or a legally compliant digital preservation service. It is not affiliated with, sponsored, endorsed, authorized or operated by XPEC, Xtranet or any other owner of an identical or similar mark, name or product. Third-party marks and names belong to their respective owners; references are for identification only and imply no endorsement, association or grant of trademark rights.

The project's original code is offered under the MIT License. Third-party components remain subject to their own licenses and notices. **THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND**, express or implied, including merchantability, fitness for a particular purpose and noninfringement. To the extent permitted by applicable law, the authors and copyright holders are not liable for claims, damages or other liability arising from the software, its use or other dealings in it. No guarantee of availability, integrity, security, message delivery or regulatory compliance is given. Users must assess suitability, safeguard data and backups, and comply with applicable obligations and their PEC provider's terms. Non-waivable statutory rights and liabilities remain unaffected.

## Runtime security — 0.8.3

**Aggiornamento sicurezza 3 dicembre 2026 (candidata privata):** input ufficiali Alpine 3.24 firmati, OpenSSL 3.5.10-r0 e BusyBox 1.37.0-r32; Cryptography 51.0.0 con OpenSSL 4.1.1 e pyOpenSSL 26.5.1. Replay offline sui quattro runtime precedenti e probe di compatibilità Python superati. Il nuovo percorso privato congela SHA256, firme APK e payload nativi, riutilizza gRPC/BoringSSL, libpq e rclone qualificati; non riusa le vecchie librerie custom. Build privata e gate di scansione della candidata 0.8.3 completati; la nuova integrazione per 1.0.0 richiede nuova qualificazione completa. Nessun cambiamento delle funzionalità, schema 037, configurazione o dati. Nessuna pubblicazione o aggiornamento live. Le versioni custom citate nello storico sono quelle della precedente candidata bloccata dal refresh del 3 dicembre.

**Security update 3 December 2026 (private candidate):** signed official Alpine 3.24 inputs, OpenSSL 3.5.10-r0 and BusyBox 1.37.0-r32; Cryptography 51.0.0 with OpenSSL 4.1.1 and pyOpenSSL 26.5.1. Offline replay on the four previous runtimes and Python compatibility probes passed. The new private path freezes SHA256, APK signatures and native payloads, reuses qualified gRPC/BoringSSL, libpq and rclone; it does not reuse obsolete custom libraries. Private 0.8.3 build and raw security gate passed; the new 1.0.0 integration still requires exact-candidate qualification. No functional, schema 037, configuration or data changes. No publication or live update. Custom versions cited historically belong to the previous candidate blocked by the December 3 refresh.
