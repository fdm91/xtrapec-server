# XtraPEC v0.3.0-beta.9 — Guida upgrade Portainer / Upgrade guide

**Beta di sviluppo: NON distribuire su produzione senza build, test restore e collaudi reali.** Questa guida non certifica che gli eseguibili siano stati costruiti o installati.

## Stato e compatibilità

- Esiste **un solo stack Portainer `xtrapec`**: aggiornare quello, non crearne un secondo. La configurazione porta `name: xtrapec`.
- Server di riferimento: sorgenti in `/opt/xtrapec/XtraPEC_v0.3.0-beta.9/`, backup separati in `/opt/xtrapec-backups/`.
- **Verificare con `docker inspect`** i volumi fisici: in precedenza `megapec_postgres_data` e `megapec_mail_data`; non presumere che siano uguali su altri host.
- Non rigenerare `APP_ENCRYPTION_KEY`, non cambiare password, `POSTGRES_DB`, `POSTGRES_USER`, host PEC o UID.
- Revision Alembic nuova: `009_enterprise_ops`. Feature opt-in: cartelle IMAP aggiuntive disabilitate, SMTP notifiche disabilitato, `disable_missing_users` LDAP disabilitato.

## Preflight: nessuna modifica ai container operativi

```bash
cd /opt/xtrapec
unzip -n XtraPEC_v0.3.0-beta.9_SOURCE.zip -d /opt/xtrapec
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.9
bash scripts/build_local_0.3.0-beta.9.sh
```

La build deve produrre `xtrapec-api:0.3.0-beta.9` e `xtrapec-web:0.3.0-beta.9`, con `tsc -b && vite build` riusciti. **Il lockfile npm è ancora assente** e deve essere creato da un registry affidabile e inserito nel repository prima di rilasci pubblici riproducibili; non sostituire `npm ci` con un install non bloccato in stable.

## Backup e migrazione controllati

1. Inventariare container, mount esatti, tag e checksum di immagini in uso. Sospendere gli invii ed arrestare **solo il worker XtraPEC**.
2. Salvare DB PostgreSQL `pg_dump -Fc` più tutti gli EML/attachments, in backup coerente e privato. Usare `bash scripts/preupgrade_backup_0.3.0-beta.9.sh /opt/xtrapec-backups/pre-0.3.0-beta.9` dopo la verifica dei mount e delle opzioni dello script.
3. **Provare il restore su database PostgreSQL/volume EML isolati**, senza collegarli alla produzione; verificare account, messaggi, UID, allegati e chiave Fernet.
4. Prima di migrare il database in uso, eseguire `alembic upgrade head` su una copia di test e controllare `SELECT version_num FROM alembic_version` atteso `009_enterprise_ops` e il conteggio dei messaggi.
5. In Portainer **Stacks → xtrapec → Editor → Update stack**, aggiornare con `config/compose.portainer-0.3.0-beta.9-preflight.yaml` (senza worker), preservando le variabili `Environment` e i volumi. Non usare **Delete stack**, `down -v` o `prune`.
6. Verificare `GET /api/health`, login MFA/passkey, inbox con 43 PEC se applicabile, ACL legacy, bozze, invii e integrità file originali. Testare le nuove UI con dati sintetici prima di attivare Sent/archivi, SMTP e LDAP automatizzato.
7. Solo dopo esito positivo, aggiornare **lo stesso stack** con `config/compose.portainer-0.3.0-beta.9-sync.yaml` per avviare **un unico worker**. Abilitare le cartelle IMAP aggiuntive **una alla volta**, monitorando UID e quota. Verificare email notifiche/LDAP solo su account di test.

## Rollback

Non fare downgrade Alembic automatico. Prima di un cambio schema annotare immagini, EML e dump associati. Se il rollback è necessario, isolare worker/invii e ripristinare l'insieme coerente **PostgreSQL + EML + versioni immagini + stessa Fernet key**. Non sostituire soltanto il container API su uno schema non compatibile.

## English — deployment safety

Build pinned local images first. Inspect and preserve the **existing** `xtrapec` stack, live volumes, DB credentials and Fernet key. Pause PEC sends and stop only the XtraPEC worker; create a consistent PostgreSQL+EML backup and **prove isolated recovery**. Run migration `009_enterprise_ops` against a copied PostgreSQL DB before modifying live data. Update the same Portainer stack with the worker-free preflight manifest; smoke-test login, mail, permissions and existing UID cursors before enabling the single-worker manifest. Enable extra IMAP folders, platform SMTP and LDAP deactivate policy only after provider-specific testing. No `down -v`, volume prune, blind schema downgrade or public stable release without a full frontend build and recovery drill.
