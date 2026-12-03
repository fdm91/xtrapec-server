<p align="center"><img src="assets/xtrapec-wide.png" alt="XtraPEC" width="360"></p>

# XtraPEC

Gestione della posta elettronica certificata, open source e self-hosted, per privati e organizzazioni. / Open-source, self-hosted certified email management for individuals and organizations.

**0.8.2 — first public release candidate / candidata alla prima release pubblica.** Le immagini pubbliche e la release non sono ancora disponibili. / Public images and release are not available yet. Do not install this candidate in production.

## Funzionalità / Features

| Italiano | English |
|---|---|
| Caselle PEC multiple IMAP/SMTP, archivio EML e ricevute | Multiple IMAP/SMTP PEC mailboxes, EML archive and receipts |
| Modalità Personal ed Enterprise, utenti e gruppi, ruoli e ACL per casella | Personal and Enterprise modes, users, groups, roles and mailbox ACLs |
| Autenticazione locale o LDAP, MFA e passkey | Local or LDAP authentication, MFA and passkeys |
| Assegnazioni, regole, etichette, audit e statistiche | Assignments, rules, labels, audit and statistics |
| Invii massivi individuali, notifiche e API | Individual bulk deliveries, notifications and APIs |
| Backup selettivi cifrati, PostgreSQL 17 integrato o esterno | Encrypted selective backups, integrated or external PostgreSQL 17 |
| Interfaccia IT/EN, temi e layout responsive | IT/EN UI, themes and responsive layout |

## Installazione / Installation

**Non ancora pubblicata / Not published yet.** The first approved release will provide digest-pinned Compose files and a minimal environment example for Docker Compose and Portainer (Docker Standalone). No local build or install scripts will be needed. The checked-in Compose files are development/reference definitions, not a public release manifest. Use only the approved release assets for a fresh installation.

La documentazione ufficiale sarà disponibile per versione su [docs.xtrapec.it](https://docs.xtrapec.it/). / The official versioned documentation will be available at [docs.xtrapec.it](https://docs.xtrapec.it/). [IT](docs/content/it/index.md) · [EN](docs/content/en/index.md).

## Development and release / Sviluppo e rilascio

- `develop`: changes and CI; `stable`: stable integration branch, not proof of a release.
- CI checks backend/PostgreSQL, frontend, localization and docs. Candidate image builds are explicit, private and non-publishing.
- Public distribution requires immutable reviewed artifacts, real QA, security, backup/restore and verified documentation. See [candidate workflow](docs/content/it/first-release-candidate.md) / [EN](docs/content/en/first-release-candidate.md).
- [0.8.2 release notes](RELEASE_NOTES_0.8.2.md) describe the development candidate.

## Support / Sostegno

XtraPEC's original code is free software under the [MIT License](LICENSE); third-party components retain their own licenses. / Il codice originale è software libero sotto licenza MIT; i componenti terzi conservano le proprie licenze. Donations are voluntary and never unlock features. A verified official campaign will be linked when available. / Le donazioni sono volontarie e non limitano le funzionalità. Nessuna campagna è ancora attiva.

## Third-party licenses / Licenze di terzi

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [LICENSES/](LICENSES/README.md). Preliminary 0.8.3 collection; redistribution and source-availability checks remain required. / Raccolta preliminare per la futura 0.8.3; verifiche di redistribuzione e disponibilità dei sorgenti ancora obbligatorie.

## Disclaimer / Esclusione di responsabilità e non affiliazione

### Italiano

XtraPEC è un progetto software indipendente per la gestione di caselle PEC. Non è un gestore PEC, un prestatore di servizi fiduciari qualificato o un servizio di conservazione digitale a norma. Non è affiliato, sponsorizzato, approvato, autorizzato o gestito da XPEC, Xtranet o altri titolari di marchi, denominazioni o prodotti omonimi o simili. I marchi e le denominazioni di terzi appartengono ai rispettivi titolari; eventuali riferimenti sono esclusivamente identificativi e non implicano approvazione, associazione o concessione di diritti sui marchi.

Il codice originale del progetto è offerto secondo la licenza MIT. I componenti di terzi restano soggetti alle rispettive licenze e avvisi. **IL SOFTWARE È FORNITO "COSÌ COM'È", SENZA GARANZIE DI ALCUN TIPO**, espresse o implicite, comprese commerciabilità, idoneità a uno scopo particolare e non violazione di diritti altrui. Nei limiti consentiti dalla legge applicabile, gli autori e i titolari dei diritti non rispondono di pretese, danni o altre responsabilità derivanti dal software, dal suo uso o da altre operazioni relative ad esso. Nessuna garanzia di disponibilità, integrità, sicurezza, consegna dei messaggi o conformità normativa è prestata. L'utilizzatore deve verificare l'idoneità dell'installazione, custodire i dati e i backup e rispettare gli obblighi applicabili e le condizioni del proprio gestore PEC. Restano impregiudicati i diritti e le responsabilità inderogabili per legge.

### English

XtraPEC is an independent software project for managing PEC mailboxes. It is not a PEC provider, a qualified trust service provider or a legally compliant digital preservation service. It is not affiliated with, sponsored, endorsed, authorized or operated by XPEC, Xtranet or any other owner of an identical or similar mark, name or product. Third-party marks and names belong to their respective owners; references are for identification only and imply no endorsement, association or grant of trademark rights.

The project's original code is offered under the MIT License. Third-party components remain subject to their own licenses and notices. **THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND**, express or implied, including merchantability, fitness for a particular purpose and noninfringement. To the extent permitted by applicable law, the authors and copyright holders are not liable for claims, damages or other liability arising from the software, its use or other dealings in it. No guarantee of availability, integrity, security, message delivery or regulatory compliance is given. Users must assess suitability, safeguard data and backups, and comply with applicable obligations and their PEC provider's terms. Non-waivable statutory rights and liabilities remain unaffected.

## Security / Sicurezza

See [SECURITY.md](SECURITY.md). Never submit PEC content, credentials or personal data in public issues. XtraPEC does not claim legal preservation or regulatory certification.

Official project website: [xtrapec.it](https://xtrapec.it/).

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.
