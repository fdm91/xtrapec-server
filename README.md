<p align="center"><img src="assets/xtrapec-wide.png" alt="XtraPEC" width="360"></p>

# XtraPEC

Gestione della posta elettronica certificata, open source e self-hosted, per privati e organizzazioni. / Open-source, self-hosted certified email management for individuals and organizations.

**0.8.3 — private Android push integration candidate / candidata privata integrazione push Android.** Le immagini pubbliche e la release non sono ancora disponibili. / Public images and release are not available yet. Do not install this candidate in production.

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

XtraPEC is free software under the [MIT License](LICENSE). Donations are voluntary and never unlock features. A verified official campaign will be linked when available. / Le donazioni sono volontarie e non limitano le funzionalità. Nessuna campagna è ancora attiva.

## Security / Sicurezza

See [SECURITY.md](SECURITY.md). Never submit PEC content, credentials or personal data in public issues. XtraPEC does not claim legal preservation or regulatory certification.

Official project website: [xtrapec.it](https://xtrapec.it/).

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.


## Android push 0.8.3
Backend registration and outbox implemented for a scoped central gateway contract. No shared FCM sender key is distributed; gateway and compatible Android client are not operational yet. / Registrazione e coda backend implementate; gateway centrale e APK compatibile ancora da completare. Nessuna chiave di invio distribuita. See [release notes](RELEASE_NOTES_0.8.3.md).


### Central push gateway / Gateway push centrale

Separate maintainer-only service in `push-gateway/`, version 0.1.0 candidate. No public image, sender secret or production deployment. / Servizio autonomo per il manutentore, nessuna immagine pubblica, credenziale di invio o deploy. [IT](docs/content/it/push-gateway.md) · [EN](docs/content/en/push-gateway.md).
