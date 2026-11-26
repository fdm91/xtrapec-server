# Upgrade XtraPEC 0.3.0-beta.13 — procedura prudente

Stato: sorgenti sviluppo pronti, **non deployare direttamente su PEC in produzione** senza i gate elencati. Stack esistente **`xtrapec`**; nessun secondo stack. La migrazione `013_imap_sources_archive` è additiva ma deve essere collaudata su clone PostgreSQL prima della produzione.

1. Verificare versione corrente `curl -fsS http://127.0.0.1:8088/api/health` e mount reali `docker inspect xtrapec-db-1 xtrapec-api-1`, senza mostrare segreti; verificare la configurazione `xtrapec` in Portainer.
2. Sospendere nuove campagne/invii e fermare **soltanto il worker XtraPEC** durante snapshot; creare backup coerente DB (`pg_dump -Fc`) e volume EML, salvare i checksum, verificare **ripristino isolato** di entrambi. Conservare APP_ENCRYPTION_KEY invariata in secret management e non in file di release.
3. Usare un clone PostgreSQL per testare Alembic `012 -> 013`; contare caselle/messaggi e confrontare UID, raw_path, stato storico e labels prima e dopo. Verificare `alembic_version` sul clone.
4. Per la build su Ubuntu, preparare `frontend/package-lock.json` coerente con `frontend/package.json` e **salvarlo nel controllo versione**. Se sul server è già presente il lockfile della beta.12 o beta.11, eseguire `bash scripts/prepare_lockfile_0.3.0-beta.13.sh`: lo script confronta tutte le dipendenze prima di riutilizzarlo, aggiornando solo la versione del pacchetto. In assenza di lockfile precedente, generazione isolata senza installare Node sull'host, dalla directory `XtraPEC_v0.3.0-beta.13`:

   ```sh
   docker run --rm -v "$PWD/frontend:/workspace" -w /workspace node:22-alpine \
     npm install --package-lock-only --ignore-scripts --no-audit --no-fund
   test -s frontend/package-lock.json && bash scripts/build_local_0.3.0-beta.13.sh
   ```

   Se il file viene generato, conservarne l'hash e pubblicarlo assieme ai sorgenti; non affidarsi a un download dipendenze non versionato a ogni nuova beta.
5. Controllare staticamente `config/compose.portainer-0.3.0-beta.13-preflight.yaml` e volumi legacy effettivamente montati; aggiornare **lo stesso** stack Portainer SENZA worker e con tag immagini locali pinned beta13, dopo backup/restauro verificato.
6. Smoke test login/admin, ACL, caselle INBOX, Sent senza workflow, vecchi EML/UID, nuove label, quota, archivio esterno su account prova, privilegi e audit; soltanto dopo abilitare il Compose `-sync` con worker singolo.
7. In caso di guasto, non forzare downgrade schema: ricorrere al ripristino coordinato di backup DB+EML e immagini precedenti. **Non usare `down -v` o `volume prune`.**

L'archivio esterno è disabilitato finché non è configurato e finché non siano mappate cartelle; le cartelle storiche del server principale non sono convertite automaticamente.
