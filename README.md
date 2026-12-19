<p align="center"><img src="assets/xtrapec-wide.png" alt="xtraPEC" width="360"></p>

# xtraPEC

[Italiano](#italiano) · [English](#english) · [Website](https://xtrapec.it/) · [Documentation](https://docs.xtrapec.it/) · [Demo](https://demo.xtrapec.it/) · [Releases](https://github.com/fdm91/xtrapec-server/releases) · [Docker Hub](https://hub.docker.com/u/fdm91)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![GitHub release](https://img.shields.io/github/v/release/fdm91/xtrapec-server)](https://github.com/fdm91/xtrapec-server/releases/latest)

> Branch di sviluppo 1.1.0 / 1.1.0 development branch: [CHANGELOG.md](CHANGELOG.md). These changes are not part of the published 1.0.0 release; QA, security and publication remain pending.

## Italiano

**Candidata 1.1.0** · [Novità e aggiornamento](RELEASE_NOTES_1.1.0.md)

In **Amministrazione → Antispam**, abilita il filtro e il punteggio. La soglia iniziale è 6. Per l'indirizzo originale scegli **Indirizzo del mittente** nelle regole. In **Amministrazione → Gateway push Android** configura l'origine HTTPS e il client Firebase, poi verifica il gateway. La cancellazione dal provider è sospesa se manca il monitoraggio disco, la misura è scaduta o l'uso supera il 95%. [Guida operativa](docs/ADMIN_1.1.0.md).

**xtraPEC è un software open source e self-hosted per gestire la posta elettronica certificata (PEC) da un'unica interfaccia.** Si installa sulla propria infrastruttura e si collega alle caselle già fornite dai gestori PEC tramite IMAP e SMTP: non richiede la creazione di un nuovo indirizzo PEC.

La prima versione stabile, [1.0.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0), è stata pubblicata il 15 dicembre 2026 per Linux amd64. Il codice in `develop` può differire dalla release pubblicata: per installare il software usare sempre gli artefatti della versione scelta, non i template di sviluppo.

### A chi si rivolge

- **Privato:** consulta, organizza e gestisci più caselle PEC da una sola interfaccia.
- **Aziendale:** condividi la gestione delle PEC tra utenti e gruppi, con ruoli, permessi per casella, assegnazioni e audit.

La modalità viene scelta durante la configurazione iniziale. Non cambiare modalità su un database esistente modificando semplicemente una variabile.

### Funzionalità della 1.0.0

| Area | Funzionalità |
| --- | --- |
| Posta | Sincronizzazione IMAP, invio SMTP, cartelle, importazione dello storico, ricerca, filtri ed etichette; archivio EML originale e allegati. |
| Invio | Composizione, bozze, rubrica, risposte, inoltri, invii massivi con una PEC separata per destinatario e correlazione delle ricevute di accettazione e consegna. |
| Organizzazione | Assegnazioni, smistamento, regole, operazioni massive autorizzate e audit secondo i permessi. |
| Accesso | Utenti locali o LDAP/LDAPS, MFA TOTP, passkey, ruoli e autorizzazioni per casella. |
| Integrazioni | API con token revocabili, notifiche interne, Web Push browser, SMTP di sistema, Exchange e Microsoft Graph. |
| Dati e ripristino | Cifratura applicativa di dati sensibili ed EML, indici ciechi, backup selettivi e completi, destinazioni locali/NAS e remote supportate, ripristino isolato. |
| Interfaccia | Italiano e inglese, temi chiaro/scuro/sistema, layout responsive e PWA. |

Le funzionalità dipendono dalla modalità, dai permessi e dalle integrazioni configurate. La PWA non è un archivio offline. Il client Android ha un ciclo di distribuzione indipendente: **il push nativo Android non è disponibile nella 1.0.0**. La candidata 1.1.0 include la configurazione del gateway self-hosted opzionale. Non è necessario installarlo per usare il server. Web Push browser, email e notifiche interne restano disponibili secondo configurazione.

### Immagini e versioni

xtraPEC utilizza più servizi Docker Compose; non è un container monolitico.

| Immagine Docker Hub | Servizi Compose e compito |
| --- | --- |
| `fdm91/xtrapec-api` | `api`: autenticazione, autorizzazioni e logica applicativa; `worker`: sincronizzazione e processi in background; `migrate`: migrazione dello schema, termina dopo l'esecuzione. |
| `fdm91/xtrapec-web` | `web`: interfaccia e punto di accesso per il reverse proxy. |
| `fdm91/xtrapec-postgres` | `db`: PostgreSQL 17 integrato, sostituibile con PostgreSQL esterno tramite il profilo ufficiale. |

Le tre immagini della 1.0.0 sono pubblicate su [Docker Hub](https://hub.docker.com/u/fdm91). Non esiste un'immagine all-in-one. Il tag di versione esatto è immutabile (es. `1.0.0`); gli alias mobili `stable` e `latest` sono aggiornati solo dopo la verifica della release pubblica. Usa i digest del manifest e i file Compose della versione scelta per installazioni riproducibili.

### Installazione e requisiti

- Host Linux amd64 con Docker Engine e Docker Compose v2 (comando `docker compose`), oppure Portainer Docker Standalone.
- Spazio persistente per database, EML e backup, dimensionato in funzione di numero e dimensione delle PEC.
- DNS e reverse proxy HTTPS, accesso ai server IMAP/SMTP del proprio gestore e, se necessario, alle integrazioni configurate.
- Password forti, chiave di cifratura applicativa e chiave di recupero dei backup custodite separatamente. Non esporre al pubblico API o PostgreSQL.

1. Leggi i [requisiti](https://docs.xtrapec.it/v/1.0.0/it/requirements.html) e scegli una topologia: PostgreSQL integrato o esterno; Docker Compose o [Portainer](https://docs.xtrapec.it/v/1.0.0/it/portainer.html).
2. Scarica il [kit di installazione 1.0.0](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/xtrapec-1.0.0-installation.zip) e [SHA256SUMS.txt](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/SHA256SUMS.txt) dalla [release ufficiale](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0).
3. Nella stessa directory, verifica il checksum dell'archivio prima di estrarlo:

   ```bash
   awk '$2 == "xtrapec-1.0.0-installation.zip"' SHA256SUMS.txt | sha256sum --strict -c -
   ```

   Il file `xtrapec-1.0.0-installation.zip` deve risultare OK. Non usare il kit in caso di errore.

4. Segui le istruzioni della [documentazione 1.0.0](https://docs.xtrapec.it/v/1.0.0/it/) e usa i file della topologia scelta. Compila le variabili richieste, tra cui `POSTGRES_PASSWORD` (per il DB integrato), `APP_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_EMAIL` e `BOOTSTRAP_ADMIN_PASSWORD`. Non riutilizzare i valori di esempio; non stampare i segreti nei log. Con PostgreSQL esterno usa TLS verify-full, CA attendibile e password file come documentato.
5. Avvia il profilo preflight, senza worker. Verifica che il migrator termini con codice 0, l'API sia healthy e HTTPS, primo accesso e MFA funzionino. Configura [reverse proxy](https://docs.xtrapec.it/v/1.0.0/it/proxy.html) e [proxy attendibili](https://docs.xtrapec.it/v/1.0.0/it/proxy-trust.html). La porta interna del Web è 8080; il profilo host usa di default 8088 sul loopback.
6. Attiva il profilo completo conservando nome del progetto, volumi, reti e chiavi. Mantieni un solo worker combinato salvo esplicita qualifica di altre configurazioni. Collega una casella di prova e verifica il funzionamento prima di importare lo storico.

Per Portainer, importa il file preflight e le variabili del profilo scelto nel nuovo stack Docker Standalone (ad esempio `portainer.integrated.preflight.yaml` ed `env.portainer.integrated.txt` per il profilo integrato con proxy). Dopo le verifiche passa al corrispondente profilo completo mantenendo lo stesso stack. Le guide ufficiali contengono i file e i passaggi specifici di ogni topologia.

### Sicurezza, backup e aggiornamenti

- Configura HTTPS, MFA e permessi minimi; proteggi le credenziali PEC/LDAP, i token e i dati persistenti.
- Custodisci database, EML, configurazione, chiave applicativa originale e chiave indipendente di backup. Verifica il ripristino in un ambiente isolato. [Gestione chiavi](https://docs.xtrapec.it/v/1.0.0/it/disaster-keys.html).
- La retention sul provider è disattivata per impostazione predefinita. Attivala solo dopo aver verificato compatibilità del provider, vault indipendente e ripristino completo. [Guida retention](https://docs.xtrapec.it/v/1.0.0/it/provider-retention.html).
- Prima di aggiornare leggi release notes e [migrazioni e rollback](https://docs.xtrapec.it/v/1.0.0/it/upgrade.html), controlla la compatibilità e crea backup coerenti verificati. La 1.0.0 utilizza lo schema `038_provider_retention`. Non eliminare volumi o eseguire il downgrade del solo tag dopo una migrazione.
- Ogni installazione richiede un proprio [collaudo](https://docs.xtrapec.it/v/1.0.0/it/acceptance.html). La 1.0.0 è la prima release pubblica: non presumere un percorso di upgrade da build private precedenti o la compatibilità universale dei provider.
- Segnala vulnerabilità in privato seguendo [SECURITY.md](SECURITY.md); non inserire dati PEC reali, token o credenziali nelle issue.

### Documentazione, supporto e contributi

- [Manuali ufficiali](https://docs.xtrapec.it/) — installazione, amministrazione, utilizzo, API, sicurezza, backup e ripristino. Seleziona la versione installata.
- [GitHub Releases](https://github.com/fdm91/xtrapec-server/releases) — kit, note, checksum, SBOM, avvisi e sorgenti supplementari.
- [GitHub Issues](https://github.com/fdm91/xtrapec-server/issues) — bug e proposte, con versione, contesto e riproduzione sanificata.
- [Sito ufficiale](https://xtrapec.it/) — informazioni sul progetto e donazioni volontarie.

I contributi sono benvenuti; leggi [AGENTS.md](AGENTS.md) e le policy pertinenti prima di proporre modifiche. Il progetto non offre uno SLA commerciale.

## English

**1.1.0 candidate** · [Changes and upgrade](RELEASE_NOTES_1.1.0.md#english)

Enable filtering and scoring under **Administration → Spam filtering**. The initial threshold is 6. Choose **Sender email address** to match the original address in rules. Set the HTTPS origin and Firebase client under **Administration → Android push gateway**, then check readiness. Provider deletion pauses when disk monitoring is absent, stale or above 95% usage. [Operations guide](docs/ADMIN_1.1.0.md#english).

**xtraPEC is open-source, self-hosted software for managing certified email (PEC) from a single interface.** Install it on your own infrastructure and connect existing PEC mailboxes over IMAP and SMTP; no new PEC address is required.

The first stable release, [1.0.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0), was published on 15 December 2026 for Linux amd64. The `develop` branch may differ from the published version. Always install from the selected release artifacts, not development templates.

### Who is it for?

- **Personal:** read, organize and manage multiple PEC mailboxes from one interface.
- **Enterprise:** share PEC workflows across users and groups using roles, mailbox permissions, assignments and audit.

Choose the mode during initial setup. Do not convert an existing database simply by changing an environment variable.

### Features in 1.0.0

| Area | Features |
| --- | --- |
| Mail | IMAP synchronization, SMTP sending, folders, historical import, search, filters and labels; original EML archive and attachments. |
| Sending | Compose, drafts, address book, replies, forwarding, individual bulk messages and acceptance/delivery receipt correlation. |
| Organization | Assignments, routing, rules, authorized bulk actions and permission-aware audit. |
| Access | Local or LDAP/LDAPS users, TOTP MFA, passkeys, roles and mailbox permissions. |
| Integrations | Revocable API tokens, in-app notifications, browser Web Push, system SMTP, Exchange and Microsoft Graph. |
| Data and recovery | Application encryption for sensitive data and EML files, blind indexes, selective/full backups, supported local/NAS and remote targets, isolated restore. |
| Interface | Italian/English, light/dark/system themes, responsive layout and PWA. |

Features depend on mode, permissions and configured integrations. The PWA is not an offline archive. The Android client has an independent release cycle: **native Android push is unavailable in 1.0.0**. The 1.1.0 candidate supports optional self-hosted gateway configuration. Browser Web Push, email and in-app notifications remain separate.

### Images and versions

xtraPEC consists of multiple Docker Compose services, not a monolithic container.

| Docker Hub image | Compose services and purpose |
| --- | --- |
| `fdm91/xtrapec-api` | `api`: authentication, authorization and application logic; `worker`: synchronization and background processing; `migrate`: one-shot schema migration. |
| `fdm91/xtrapec-web` | `web`: interface and reverse-proxy entry point. |
| `fdm91/xtrapec-postgres` | `db`: integrated PostgreSQL 17, replaceable with external PostgreSQL using the official profile. |

The three 1.0.0 images are published on [Docker Hub](https://hub.docker.com/u/fdm91). There is no all-in-one image. Use immutable exact-version tags (e.g. `1.0.0`); movable aliases `stable` and `latest` are updated only after public release verification. Use the release manifest's digests and Compose files for reproducible installations.

### Installation and requirements

- Linux amd64 host with Docker Engine and Docker Compose v2 (`docker compose` CLI), or Portainer Docker Standalone.
- Persistent storage for the database, EML and backups, sized for the number and size of messages.
- DNS and an HTTPS reverse proxy, connectivity to your PEC provider's IMAP/SMTP servers and any configured integrations.
- Strong passwords, an application encryption key and a separately protected backup recovery key. Do not expose the API or PostgreSQL publicly.

1. Read the [requirements](https://docs.xtrapec.it/v/1.0.0/en/requirements.html) and choose a topology: integrated or external PostgreSQL; Docker Compose or [Portainer](https://docs.xtrapec.it/v/1.0.0/en/portainer.html).
2. Download the [1.0.0 installation kit](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/xtrapec-1.0.0-installation.zip) and [SHA256SUMS.txt](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/SHA256SUMS.txt) from the [official release](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0).
3. In the same directory, verify the archive checksum before extraction:

   ```bash
   awk '$2 == "xtrapec-1.0.0-installation.zip"' SHA256SUMS.txt | sha256sum --strict -c -
   ```

   The result for `xtrapec-1.0.0-installation.zip` must be OK. Do not use the kit if verification fails.

4. Follow the [1.0.0 documentation](https://docs.xtrapec.it/v/1.0.0/en/) and use the files for your selected topology. Set the required variables, including `POSTGRES_PASSWORD` (integrated DB), `APP_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD`. Replace sample values and never log secrets. For external PostgreSQL, use verify-full TLS, a trusted CA and a password file as documented.
5. Start the preflight profile without the worker. Confirm migration exit code 0, healthy API, HTTPS, first login and MFA. Configure the [reverse proxy](https://docs.xtrapec.it/v/1.0.0/en/proxy.html) and [trusted proxies](https://docs.xtrapec.it/v/1.0.0/en/proxy-trust.html). Web listens internally on 8080; the host profile defaults to loopback port 8088.
6. Enable the full profile while retaining project name, volumes, networks and keys. Run one combined worker unless another configuration has been explicitly qualified. Connect a test mailbox and validate it before importing history.

For Portainer, import the selected preflight file and variables into a new Docker Standalone stack (for example, `portainer.integrated.preflight.yaml` and `env.portainer.integrated.txt` for the integrated proxy profile). After validation, apply the matching full profile to the same stack. The official guides provide topology-specific files and instructions.

### Security, backups and upgrades

- Configure HTTPS, MFA and least-privilege permissions; protect PEC/LDAP credentials, tokens and persistent data.
- Preserve the database, EML, configuration, original application key and independent backup key. Verify restoration in isolation. [Key management](https://docs.xtrapec.it/v/1.0.0/en/disaster-keys.html).
- Provider retention is disabled by default. Enable it only after provider compatibility, independent recovery vault and full restore have been verified. [Retention guide](https://docs.xtrapec.it/v/1.0.0/en/provider-retention.html).
- Before upgrading, read the release notes and [migration and rollback guide](https://docs.xtrapec.it/v/1.0.0/en/upgrade.html), check compatibility and create verified consistent backups. Version 1.0.0 uses schema `038_provider_retention`. Never delete volumes or downgrade only image tags after a migration.
- Every installation requires its own [acceptance tests](https://docs.xtrapec.it/v/1.0.0/en/acceptance.html). Version 1.0.0 is the first public release; do not assume upgrade support from private builds or universal provider compatibility.
- Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md); do not post real PEC data, tokens or credentials in issues.

### Documentation, support and contributions

- [Official manuals](https://docs.xtrapec.it/) — installation, administration, user guides, API, security, backup and recovery. Select the installed version.
- [GitHub Releases](https://github.com/fdm91/xtrapec-server/releases) — installation kits, notes, checksums, SBOMs, notices and source supplements.
- [GitHub Issues](https://github.com/fdm91/xtrapec-server/issues) — bug reports and feature requests, with version, context and sanitized reproduction steps.
- [Official website](https://xtrapec.it/) — project information and voluntary donations.

Contributions are welcome; read [AGENTS.md](AGENTS.md) and applicable policies before proposing changes. The project does not provide a commercial SLA.

## Licenza / License

Il codice originale del Server è distribuito con [licenza MIT](LICENSE), preservando le attribuzioni esistenti. I componenti di terzi mantengono le proprie licenze. Gli avvisi e i sorgenti corrispondenti della versione distribuita sono disponibili tra gli [asset della release 1.0.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0), inclusi [notices](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/xtrapec-1.0.0-notices.zip) e [source supplement](https://github.com/fdm91/xtrapec-server/releases/download/v1.0.0/xtrapec-1.0.0-source-supplement.zip). Le raccolte storiche nel repository non sostituiscono i materiali della release effettiva.

The original Server code is distributed under the [MIT License](LICENSE), preserving existing attribution. Third-party components retain their own licenses. Refer to the [actual 1.0.0 release assets](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0) for release-specific notices and corresponding source materials. Historical repository collections do not replace the release-specific materials.

Nessun paywall; le donazioni sono volontarie. / No paywall; donations are voluntary.

## Esclusione di responsabilità / Disclaimer

xtraPEC è un progetto indipendente, non un gestore PEC, un prestatore di servizi fiduciari qualificato o un servizio di conservazione digitale a norma. Non è affiliato, sponsorizzato, approvato, autorizzato o gestito da XPEC, Xtranet o altri titolari di marchi, denominazioni o prodotti omonimi o simili. I marchi di terzi appartengono ai rispettivi titolari; eventuali riferimenti sono identificativi e non implicano approvazione, associazione o concessione di diritti sui marchi.

Il software è fornito **così com'è, senza garanzie**, secondo la licenza MIT. Nei limiti consentiti dalla legge applicabile, gli autori e i titolari dei diritti non rispondono di pretese, danni o altre responsabilità derivanti dal software o dal suo utilizzo. Non è garantita disponibilità, integrità, sicurezza, consegna dei messaggi o conformità normativa. L'utilizzatore deve verificare l'idoneità dell'installazione, custodire dati e backup e rispettare gli obblighi applicabili e le condizioni del proprio gestore PEC. Restano impregiudicati diritti e responsabilità inderogabili per legge.

xtraPEC is an independent project, not a PEC provider, a qualified trust service provider or a legally compliant digital preservation service. It is not affiliated with, sponsored, endorsed, authorized or operated by XPEC, Xtranet or other owners of identical or similar marks, names or products. Third-party marks belong to their respective owners; references are for identification only and imply no endorsement, association or trademark grant.

The software is provided **as is, without warranty**, under the MIT License. To the extent permitted by applicable law, authors and copyright holders are not liable for claims, damages or other liability arising from the software or its use. Availability, integrity, security, message delivery and regulatory compliance are not guaranteed. Users must assess suitability, safeguard data and backups, and comply with applicable obligations and their PEC provider's terms. Non-waivable statutory rights and liabilities remain unaffected.
