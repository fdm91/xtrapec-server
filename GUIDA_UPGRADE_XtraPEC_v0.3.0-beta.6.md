# XtraPEC 0.3.0-beta.6 - aggiornamento Portainer / Portainer upgrade

**Sorgenti beta di sviluppo: la compilazione completa frontend e il collaudo PostgreSQL sono ancora da confermare prima del deploy.**

## Preflight (server corrente)

- Stack Docker/Portainer esistente **`xtrapec`**. NON creare un secondo stack, NON rinominare il progetto Compose.
- Volumi da verificare nell'installazione corrente: `megapec_postgres_data` (PostgreSQL) e `megapec_mail_data` (EML); i file `config/compose.portainer-0.3.0-beta.6-*` li montano come `external: true`. **Non assumere** che siano giusti su altre installazioni; controllare i mount live.
- Non modificare `APP_ENCRYPTION_KEY`, password PostgreSQL o credenziali PEC. Nessun segreto in repository, allegati o output pubblici.
- Solo un worker IMAP. Sospendere gli invii e fermare **solo il worker XtraPEC** durante il backup. Non arrestare gli altri stack del server.
- La migrazione cumulativa fino a `007_shared_labels` è additiva nei sorgenti; collaudare su copia PostgreSQL di prova prima dell'upgrade reale. La beta.6 non richiede una migrazione oltre 007.

## Sorgenti e build (non modifica container operativi)

Copiato lo ZIP sorgente in `/opt/xtrapec/XtraPEC_v0.3.0-beta.6_SOURCE.zip`:

```bash
cd /opt/xtrapec
unzip -n XtraPEC_v0.3.0-beta.6_SOURCE.zip -d /opt/xtrapec
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.6
bash scripts/build_local_0.3.0-beta.6.sh
```

La build deve concludersi con due immagini locali effettive e `npm run build` (TypeScript/Vite) verde:
`xtrapec-api:0.3.0-beta.6` e `xtrapec-web:0.3.0-beta.6`.

## Backup e upgrade verificabile

**Dopo build e prima della prima migrazione**: verificare dal `docker inspect` dei container database/API i nomi esatti dei volumi montati; eseguire `scripts/preupgrade_backup_0.3.0-beta.6.sh /opt/xtrapec-backups/pre-0.3.0-beta.6` a worker fermo, controllare SHA, archivio PostgreSQL custom e ZIP/archivio EML; provare un ripristino isolato. Il semplice successo del backup non certifica il restore. Conservare la Fernet key al sicuro.

Poi in Portainer **Stacks -> xtrapec -> Editor -> Update stack**, usare `config/compose.portainer-0.3.0-beta.6-preflight.yaml` (senza worker), preservando valori Environment e origin HTTPS. **Non premere Delete this stack**. Aspettare `migrate` exited(0), database healthy, API healthy e web healthy. Controllare `GET /api/health` e `SELECT version_num FROM alembic_version` (atteso 007_shared_labels), login MFA/passkey e 43 messaggi importati se applicabile alla casella esistente.

Testare in browser: HTML PEC senza remote load, etichette chiare/scure, azioni da una selezione, campo nota e conferma, readonly che non possa modificare, export audit, permessi per gruppo e ricerche. In caso di problema, non effettuare `alembic downgrade` e non sostituire immagini/database in modo indipendente: piano di ripristino coerente database+EML+immagini e stessa Fernet.

Solo dopo esito positivo, scegliere `config/compose.portainer-0.3.0-beta.6-sync.yaml` per riattivare **un solo worker**; confermare log IMAP e contatori, senza resettare gli UID.

## Blocco pubblicazione open source

Prima di qualunque tag pubblico: `npm ci` da package-lock versionato (ancora non generato in questo sorgente), `tsc -b && vite build`, 69 test backend, migrazione e restore PostgreSQL, smoke IMAP/SMTP reale, IT/EN/docs, contrasto, UX responsive, security review, build multiarch e attestazioni. **Non sono stati pubblicati** tag GitHub, immagini Docker Hub o portale docs.

## English

Do not create another stack. Keep Compose project `xtrapec`, verify and preserve the original database/EML volume mounts, and never rotate the existing Fernet key as part of an upgrade. Build images locally in `/opt/xtrapec`, stop only the PEC worker, create and restore-test consistent database/EML backups, deploy the *preflight* compose without a worker, verify Alembic 007 and application behavior, then enable exactly one worker with the *sync* manifest. Do not release stable images without frontend, integration, security and recovery gates.
