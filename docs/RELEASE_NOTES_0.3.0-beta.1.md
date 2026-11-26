# MegaPEC 0.3.0-beta.1 — note di rilascio / release notes

**Data / Date:** 23 novembre 2026. **Canale / Channel:** beta, sviluppo, non stable. **Database:** nessuna nuova migrazione; resta `003_inapp_notifications`.

## Italiano — miglioramenti

- **Corpo PEC originale:** riconoscimento protetto di buste con `daticert.xml` e `postacert.eml` (`message/rfc822` o `application/octet-stream`); lettura di mittente, oggetto, destinatari e corpo direttamente nel portale. Gli EML e gli allegati restano conservati e scaricabili, inclusi allegati originali annidati. HTML mostrato come semplice testo non eseguibile.
- **Ricevute:** ricevute tecniche nascoste di default in Posta in arrivo, filtro per mostrarle; dettagli ricevute degli invii chiusi di default e apribili su richiesta. Non vengono cancellate.
- **Ricerca:** filtri backend in arrivo/inviate per testo indicizzato, casella, date incluse, letto/non letto; in inviate filtro per stato di consegna. Stato `delivered` diventa **Consegnata** (EN: Delivered). Per i messaggi già importati è disponibile una reindicizzazione manuale opzionale, *dry-run* predefinito.
- **Interfaccia:** risolti input radio e checkbox/color picker fuori scala, testi di tabella e filtri responsive. Eliminato import CSS vuoto. Nuovo selettore lingua all'accesso e centralizzazione delle stringhe italiane/inglesi.
- **Governance:** test di parità delle traduzioni, controllo documentale per ogni modifica, workflow GitHub Actions per versioni prerelease/stable preparato ma non eseguito.

## English — changes

- **Original PEC body:** safe detection of envelopes containing `daticert.xml` and embedded `postacert.eml` in both MIME representations; displays original sender, subject, recipients and body in the web UI. Original transport EML and nested attachments remain downloadable. HTML is converted to non-executable text.
- **Receipts:** recognized technical receipts hidden in Inbox by default, with a toggle; sent-message receipt details collapsed until expanded. No deletion.
- **Search:** backend-filtered subject, sender, recipients, indexed body, mailbox, inclusive date range, read/unread and sent delivery state. The status `delivered` is labeled **Delivered** (IT: Consegnata). Historic body reindex is optional and defaults to dry-run.
- **UI and localization:** corrected oversize radio/checkbox/color controls, improved responsive filters, removed empty CSS import, bilingual UI strings and sign-in language selector.
- **Release process:** translation/documentation CI gates and prepared GitHub Actions for prerelease/stable images; no remote publication performed.

## Verifiche / Verification

- **36 backend tests PASS** on SQLite/mocked MIME; includes prior initial-sync/operational cases, embedded PEC and search regression tests. Python compile and Compose YAML syntax checked locally.
- **NOT YET VERIFIED:** full `npm run build`/TypeScript on Ubuntu for this new beta; real PostgreSQL integration and provider-specific EML variations; browser layout/UX on desktop and mobile; restore drill. Do not deploy to critical PECs before checks.

## Upgrade / aggiornamento protetto

Keep current source and image tags. Stop only the existing MegaPEC worker and pause outgoing sends, take and verify coherent PostgreSQL + EML backups, keep the same Fernet key, build pinned 0.3.0-beta.1 images under `/root/megapec/MegaPEC_v0.3.0-beta.1`, and update the **existing** Portainer `megapec` stack using `config/compose.portainer-0.3.0-beta.1-preflight.yaml` (without worker). Verify `GET /api/health`, login, mailbox permissions, original PEC rendering and filters, then switch the **same** stack to `...-sync.yaml` for a single IMAP worker after sign-off. Do not delete volumes or roll back the DB blindly.

## Rimane da fare / Still pending

LDAP/LDAPS, user groups/custom RBAC, personalized bulk sends, browser push/Graph/email alerts, cryptographic receipt validation, public GitHub/Docker Hub and docs publication, donations. See `docs/content/roadmap.md` and `docs/content/en/roadmap.md`.
