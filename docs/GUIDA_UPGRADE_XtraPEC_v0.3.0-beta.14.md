# Aggiornamento XtraPEC v0.3.0-beta.14 / Upgrade guide

**Stato:** sorgenti di sviluppo; nessun deploy eseguito da ChatGPT. Lo stack esistente è `xtrapec`; non crearne uno nuovo e non rinominare/eliminare i volumi.

## 1. Build su Ubuntu, senza modifica dello stack

Estrarre i sorgenti in `/opt/xtrapec/XtraPEC_v0.3.0-beta.14`, verificare i checksum e mantenere intatte le credenziali e `APP_ENCRYPTION_KEY`. Nella cartella estratta:

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.14
bash scripts/build_local_0.3.0-beta.14.sh
```

Lo script cerca `frontend/package-lock.json` nelle beta.13/.12/.11 precedenti, verifica la corrispondenza di tutte le dipendenze e copia l'intera risoluzione npm aggiornando SOLO il campo versione. Se non trova un lockfile valido, esegue automaticamente `npm install --package-lock-only --ignore-scripts --no-audit --no-fund` in un container effimero `node:22-alpine`, valida il risultato e procede alla build delle due immagini. **Non è richiesto generare manualmente il file ogni volta.** Se la rete npm fallisce, lo script termina senza intervenire sull'installazione.

L'immagine frontend usa `npm ci` nel Dockerfile e compila `tsc -b && vite build`. Completata la build, copiare/versionare il lockfile generato nell'archivio sorgente ufficiale e nel repository; verificarlo con `node scripts/check_release_lockfile.cjs`. Fino a quel momento lo ZIP di sviluppo non è una release riproducibile pubblicabile.

## 2. Preflight e continuità operativa

Prima dell'aggiornamento verificare versione live `/api/health`, immagini, mount e singolo worker. Fermare il solo worker e sospendere gli invii per il backup coerente DB+EML; eseguire e **verificare ripristino in ambiente isolato**. Provare la migrazione `013` su un clone PostgreSQL se l'attuale installazione non è ancora a schema 013. La beta.14 non aggiunge migrazioni.

Aggiornare lo **stesso stack** `xtrapec` in Portainer prima tramite `config/compose.portainer-0.3.0-beta.14-preflight.yaml` (senza worker), controllare health API, permessi, lista messaggi ed etichette, poi eventualmente tramite `-sync.yaml` riabilitare **un solo worker**. Mantenere montati gli stessi volumi fisici già verificati; nessun `docker compose down -v`, `volume prune`, downgrade Alembic, reset UID o rigenerazione Fernet.

## 3. Collaudo funzionale della correzione

Su una PEC di prova, creare/mappare una cartella `INBOX.Contratti` con etichetta automatica; verificare l'etichetta `Contratti` e il colore differente dalla UI, riaprire Etichette e regole e modificarne il colore. Per le mappature beta.13, dalla card Cartelle IMAP usare "Ricollega etichette" e controllare il filtro etichetta in In arrivo. Se erano presenti più di 500 associazioni, ripetere finché i nuovi collegamenti sono zero. Verificare separatamente storico Sent e utente mittente, privacy di utenti readonly e filtri prima della paginazione.

**English:** run `bash scripts/build_local_0.3.0-beta.14.sh` on the build host; it auto-reuses a compatible existing lockfile or generates one in an ephemeral Node 22 container. Commit the produced lockfile to the official source before a public release. Preserve the same `xtrapec` stack and verified DB/EML volumes. Take and test an isolated backup/restore, preflight the unchanged latest schema 013 without workers, test labels/filters and reactivate a single worker only after checks.
