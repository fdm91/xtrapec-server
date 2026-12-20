<p align="center"><img src="assets/xtrapec-wide.png" alt="xtraPEC" width="360"></p>

# xtraPEC Server 1.2.0

[Italiano](#italiano) · [English](#english) · [Sito / Website](https://xtrapec.it/) · [Manuali / Docs](https://docs.xtrapec.it/) · [Demo](https://demo.xtrapec.it/) · [GitHub Releases](https://github.com/fdm91/xtrapec-server/releases) · [Docker Hub](https://hub.docker.com/u/fdm91)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Latest GitHub release](https://img.shields.io/github/v/release/fdm91/xtrapec-server)](https://github.com/fdm91/xtrapec-server/releases/latest)

## Italiano

xtraPEC è un server open source e self-hosted per gestire le caselle PEC che hai già. Si collega ai gestori via IMAP e SMTP e riunisce posta, ricevute e archivio EML in un'unica interfaccia. In modalità **privata** gestisci le tue caselle. In modalità **aziendale** condividi caselle e flussi di lavoro con utenti e gruppi, assegnazioni, permessi e audit. La modalità si sceglie alla prima configurazione.

### Novità della 1.2.0

- **Antivirus locale facoltativo.** ClamAV può bloccare anteprime, download e invii soggetti a scansione. Se viene rilevata una minaccia, un amministratore autorizzato può ripetere la scansione o usare **Mostra comunque** per leggere il corpo in solo testo. L'accesso è registrato. HTML, allegati ed EML restano in quarantena.
- **Anteprime HTML passive.** Il lettore esclude script, link attivi e richieste a risorse remote.
- **Aggiornamenti.** L'amministratore vede la versione disponibile, le note, il percorso indicato dal manifest di compatibilità e un promemoria per verificare il backup.
- **Gateway push Android facoltativo.** Il server espone la configurazione del gateway HTTPS dell'installazione. Il push richiede un client Android compatibile e una configurazione Firebase corrispondente. Il client segue un ciclo di rilascio separato.

[Note della 1.2.0](RELEASE_NOTES_1.2.0.md) · [Guida amministrativa 1.2.0](docs/ADMIN_1.2.0.md#italiano)

### Funzionalità

| Area | Cosa puoi fare |
| --- | --- |
| Posta | Sincronizzare cartelle, importare lo storico, cercare e filtrare messaggi, conservare originali EML e allegati. |
| Invio | Usare bozze e rubrica, rispondere, inoltrare, inviare PEC separate per destinatario e consultare le ricevute correlate. |
| Lavoro condiviso | Assegnare PEC, aggiungere commenti interni, applicare etichette e regole, consultare lo storico secondo i permessi. |
| Amministrazione | Configurare account locali o LDAP/LDAPS, MFA e passkey, permessi per casella, antispam con punteggi e liste locali, retention sul provider con controlli sullo spazio disco. |
| Notifiche e integrazioni | Usare notifiche interne, email e Web Push, token API revocabili e integrazioni configurabili. |
| Dati e interfaccia | Usare cifratura applicativa per dati sensibili ed EML, backup e ripristino isolato, interfaccia responsive e PWA in italiano e inglese. |

### Immagini e versioni

| Immagine Docker Hub | Servizi Compose |
| --- | --- |
| `fdm91/xtrapec-api` | `api`, `worker`, `migrate` |
| `fdm91/xtrapec-web` | `web` |
| `fdm91/xtrapec-postgres` | `db` |

Il tag di versione esatto è immutabile. Gli alias `stable` e `latest` si aggiornano solo dopo la verifica della release pubblica. Usa il kit e i digest della release.

### Installazione e aggiornamento

Serve un host Linux amd64 con Docker Engine e Docker Compose v2 (`docker compose`) oppure Portainer Docker Standalone. Predisponi spazio persistente per PostgreSQL, EML e backup, un reverse proxy HTTPS e accesso IMAP/SMTP al gestore PEC.

1. Dalla [release ufficiale 1.2.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.2.0) scarica `xtrapec-1.2.0-installation.zip` e `SHA256SUMS.txt`.
2. Nella stessa directory, verifica il checksum prima di estrarre il kit:

   ```bash
   grep -F '  xtrapec-1.2.0-installation.zip' SHA256SUMS.txt | sha256sum --strict -c -
   ```

3. Segui `INSTALLATION.txt` nel kit per scegliere PostgreSQL 17 integrato o esterno e configurare chiavi, credenziali e proxy. Avvia il profilo preflight, verifica migrazione, API e accesso con MFA, poi abilita il profilo completo con il worker.

Per aggiornare dalla **1.1.0**, leggi `UPGRADE-it.md` e `upgrade-manifest.json` nel kit. Verifica un ripristino isolato del backup di database, EML e chiavi prima della migrazione a `042_mail_safety`. Il percorso dalla **1.0.0** (`038_provider_retention`) passa per la **1.1.0**. Dopo una migrazione, per tornare indietro ripristina il backup coerente con le immagini precedenti.

## English

xtraPEC is an open-source, self-hosted server for the certified email (PEC) mailboxes you already use. It connects to providers over IMAP and SMTP and brings mail, receipts and the EML archive into one interface. **Personal** mode is for managing your own mailboxes. **Enterprise** mode adds shared workflows, users and groups, assignments, permissions and audit. Choose the mode during initial setup.

### What's new in 1.2.0

- **Optional local antivirus.** ClamAV can block previews, downloads and outbound mail subject to scanning. When a threat is detected, an authorized administrator can rescan or select **Show anyway** to read the plain-text body. Access is audited. HTML, attachments and EML remain quarantined.
- **Passive HTML previews.** The reader excludes scripts, active links and remote resource requests.
- **Updates.** Administrators see the available version, release notes, the upgrade path specified by the compatibility manifest and a reminder to verify backups.
- **Optional Android push gateway.** The server exposes settings for the installation's HTTPS gateway. Push requires a compatible Android client and matching Firebase configuration. The client has a separate release cycle.

[1.2.0 release notes](RELEASE_NOTES_1.2.0.md#english) · [1.2.0 administration guide](docs/ADMIN_1.2.0.md#english)

### Features

| Area | What you can do |
| --- | --- |
| Mail | Sync folders, import history, search and filter messages, and retain original EML files and attachments. |
| Sending | Use drafts and contacts, reply, forward, send individual bulk messages and view correlated receipts. |
| Shared workflows | Assign messages, add internal comments, apply labels and rules, and view history according to your permissions. |
| Administration | Configure local or LDAP/LDAPS accounts, MFA and passkeys, mailbox permissions, score-based spam filtering with local lists, and provider retention with disk-space safeguards. |
| Notifications and integrations | Use in-app notifications, email and Web Push, revocable API tokens, and configurable integrations. |
| Data and interface | Use application encryption for sensitive data and EML, backups and isolated restore, and a responsive interface and PWA in Italian and English. |

### Images and versions

| Docker Hub image | Compose services |
| --- | --- |
| `fdm91/xtrapec-api` | `api`, `worker`, `migrate` |
| `fdm91/xtrapec-web` | `web` |
| `fdm91/xtrapec-postgres` | `db` |

Use the release kit and image digests with immutable exact-version tags. The `stable` and `latest` aliases are updated only after public release verification.

### Installation and upgrades

Use a Linux amd64 host with Docker Engine and Docker Compose v2 (`docker compose`) or Portainer Docker Standalone. Prepare persistent storage for PostgreSQL, EML and backups, an HTTPS reverse proxy and connectivity to your PEC provider over IMAP and SMTP.

1. Download `xtrapec-1.2.0-installation.zip` and `SHA256SUMS.txt` from the [official 1.2.0 release](https://github.com/fdm91/xtrapec-server/releases/tag/v1.2.0).
2. In the same directory, verify the checksum before extracting the kit:

   ```bash
   grep -F '  xtrapec-1.2.0-installation.zip' SHA256SUMS.txt | sha256sum --strict -c -
   ```

3. Follow `INSTALLATION.txt` in the kit to choose integrated or external PostgreSQL 17 and configure keys, credentials and the proxy. Start the preflight profile, verify migration, API health and MFA login, then enable the full profile with the worker.

To upgrade from **1.1.0**, read `UPGRADE-en.md` and `upgrade-manifest.json` in the kit. Test an isolated restore of the database, EML and keys before migrating to `042_mail_safety`. Upgrade from **1.0.0** (`038_provider_retention`) via **1.1.0**. After a migration, roll back by restoring a consistent backup with the previous images.

## Supporto e contributi / Support and contributions

Consulta i [manuali](https://docs.xtrapec.it/) e apri una [issue](https://github.com/fdm91/xtrapec-server/issues) per bug e proposte, indicando versione e passaggi riproducibili senza dati PEC o credenziali. Per vulnerabilità segui [SECURITY.md](SECURITY.md). Per contribuire leggi [AGENTS.md](AGENTS.md).

See the [manuals](https://docs.xtrapec.it/) and open an [issue](https://github.com/fdm91/xtrapec-server/issues) for bugs and feature requests. Include the version and reproduction steps with PEC data and credentials removed. For vulnerabilities, see [SECURITY.md](SECURITY.md). Read [AGENTS.md](AGENTS.md) before contributing.

## Licenza / License

Il Server è distribuito con [licenza MIT](LICENSE). Licenze di terze parti, avvisi, SBOM e sorgenti corrispondenti sono disponibili negli [asset della 1.2.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.2.0).

The Server is distributed under the [MIT License](LICENSE). Third-party licenses, notices, SBOMs and corresponding source are available in the [1.2.0 release assets](https://github.com/fdm91/xtrapec-server/releases/tag/v1.2.0).

## Esclusione di responsabilità / Disclaimer

xtraPEC è un progetto indipendente, non un gestore PEC, un prestatore di servizi fiduciari qualificato o un servizio di conservazione digitale a norma. Non è affiliato, sponsorizzato, approvato, autorizzato o gestito da XPEC, Xtranet o altri titolari di marchi, denominazioni o prodotti omonimi o simili. I marchi di terzi appartengono ai rispettivi titolari; eventuali riferimenti sono identificativi e non implicano approvazione, associazione o concessione di diritti sui marchi.

Il software è fornito **così com'è, senza garanzie**, secondo la licenza MIT. Nei limiti consentiti dalla legge applicabile, gli autori e i titolari dei diritti non rispondono di pretese, danni o altre responsabilità derivanti dal software o dal suo utilizzo. Non è garantita disponibilità, integrità, sicurezza, consegna dei messaggi o conformità normativa. L'utilizzatore deve verificare l'idoneità dell'installazione, custodire dati e backup e rispettare gli obblighi applicabili e le condizioni del proprio gestore PEC. Restano impregiudicati diritti e responsabilità inderogabili per legge.

xtraPEC is an independent project, not a PEC provider, a qualified trust service provider or a legally compliant digital preservation service. It is not affiliated with, sponsored, endorsed, authorized or operated by XPEC, Xtranet or other owners of identical or similar marks, names or products. Third-party marks belong to their respective owners; references are for identification only and imply no endorsement, association or trademark grant.

The software is provided **as is, without warranty**, under the MIT License. To the extent permitted by applicable law, authors and copyright holders are not liable for claims, damages or other liability arising from the software or its use. Availability, integrity, security, message delivery and regulatory compliance are not guaranteed. Users must assess suitability, safeguard data and backups, and comply with applicable obligations and their PEC provider's terms. Non-waivable statutory rights and liabilities remain unaffected.
