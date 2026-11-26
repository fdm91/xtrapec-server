# XtraPEC 0.3.0-beta.7 — guida di upgrade in Portainer / Upgrade guide

**SORGENTI PREPARATI, NON DEPLOYATI.** Questo documento non autorizza una modifica automatica dello stack. Prima verificare che gli EML e i database reali siano ripristinabili.

## 1. Stato e preflight

- Mantieni il progetto Compose/Portainer **`xtrapec`**, senza creare nuovi stack e senza rinominare o eliminare i volumi.
- Verifica tramite `docker inspect` i mount dei container `xtrapec-db-1` e `xtrapec-api-1`. Sulla VM precedente erano `megapec_postgres_data` e `megapec_mail_data`: non presumere che siano ancora identici.
- Non cambiare mai `APP_ENCRYPTION_KEY`, password o credenziali del provider; non includerli nei report.
- Migrazione DB più recente: **007_shared_labels**. Beta.7 non introduce migrazioni né modifica IMAP, UID o storage.
- **Blocco build:** in questa consegna manca ancora `frontend/package-lock.json`; non pubblicare finché `npm ci`, `tsc -b && vite build`, build Docker e pipeline non siano verdi. Genera il lockfile sulla VM Ubuntu con connettività npm, versionalo senza installare globalmente pacchetti arbitrari.

## 2. Preparazione senza modificare i container

Estrai il pacchetto in `/opt/xtrapec/XtraPEC_v0.3.0-beta.7/`, separato dalle versioni precedenti; usa la cartella backup `/opt/xtrapec-backups/`. Compila con `bash scripts/build_local_0.3.0-beta.7.sh` **senza aggiornare Portainer**. Richieste immagini locali `xtrapec-api:0.3.0-beta.7` e `xtrapec-web:0.3.0-beta.7`. La build include la verifica dei moduli backend e del frontend.

## 3. Backup, restore test e aggiornamento

A worker fermo e invii sospesi: esegui `scripts/preupgrade_backup_0.3.0-beta.7.sh /opt/xtrapec-backups/pre-beta7` verificando mount e destinazione, poi controlla archivio DB custom, EML e SHA, e **prova il ripristino isolato**. Mantieni un'istantanea coordinata delle immagini e del DB. Se il restore fallisce, NON aggiornare.

In Portainer modifica **lo stesso stack `xtrapec`** usando `config/compose.portainer-0.3.0-beta.7-preflight.yaml`, **senza worker**. Verifica `migrate exited(0)`, `/api/health` versione beta.7, login MFA/passkey, presenza del numero atteso di PEC, assenza di errori DB. Testa nella GUI: `Azioni` singola su PEC già gestita -> `Segna non gestita` deve agire subito, no toolbar; `Segna gestita` deve chiedere una nota; etichette; 2 PEC -> `Azioni massive`, modifiche atomiche e ZIP; readonly e ricevute (download sì, modifica no); autorizzazioni controlled; ZIP non autorizzato/oltre 50 PEC deve essere rifiutato. Solo dopo, Compose `config/compose.portainer-0.3.0-beta.7-sync.yaml` con **un singolo worker** e controlli su UID e sincronizzazione.

## 4. Ripristino

Non usare `down -v`, `docker volume prune` o downgrade Alembic. In caso di regressione, non riportare soltanto le immagini su una versione più vecchia senza verificare corrispondenza di schema/DB/EML; ripristinare, se necessario, lo snapshot coerente e la **stessa chiave Fernet** in una procedura controllata.

## English

Development source only. Preserve the existing `xtrapec` Portainer stack, legacy volumes verified from live mounts, and encryption key. This beta has no new migration beyond 007. Build and validate pinned images, test the DB+EML backup restore in isolation, deploy the preflight Compose without a worker, verify direct row actions, bulk menu, note requirement, ACL and ZIP download, then enable exactly one IMAP worker. Never run `down -v`, prune, blind downgrades, or switch to a new stack. Release stays blocked until full Vite/Docker/browser/provider/security tests pass.
