# XtraPEC 0.3.0-beta.3 - aggiornamento sicuro / safe upgrade

**Non avviare un secondo stack; conserva quello esistente chiamato `megapec`.**

1. Su Portainer fermare solo `megapec-worker-1`, assicurarsi che non vi siano PEC in invio e conservare la configurazione attuale dello stack.
2. In `/opt/xtrapec/XtraPEC_v0.3.0-beta.3` eseguire `bash scripts/preupgrade_backup_0.3.0-beta.3.sh /opt/xtrapec-backups/pre-0.3.0-beta.3`. Controllare i checksum e fare una prova di ripristino isolata. Salvare la Fernet key **già esistente** nel password manager; non inserirla nel progetto.
3. Eseguire `bash scripts/build_local_0.3.0-beta.3.sh` (costruisce soltanto `xtrapec-api:0.3.0-beta.3` e `xtrapec-web:0.3.0-beta.3`). Non rimuovere immagini precedenti o altri container.
4. In Portainer, **Stacks > megapec > Editor**, sostituire il Compose con `config/compose.portainer-0.3.0-beta.3-preflight.yaml` (senza worker). Conservare *tutte* le variabili esistenti, in particolare `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `APP_ENCRYPTION_KEY`, `COOKIE_SECURE`; non rinominare lo stack, i servizi o i volumi. Deploy/Update stack, senza re-pull delle immagini locali.
5. Verificare `docker ps -a --filter label=com.docker.compose.project=megapec`, migrazione `005_auth_factors` exit 0, `curl -fsS http://127.0.0.1:8088/api/health` versione `0.3.0-beta.3`; verificare login, MFA admin, PEC e brand XtraPEC.
6. Per le passkey definire **solo se il sito è HTTPS verificato**: `APP_WEBAUTHN_RP_ID=xtrapec.it` e `APP_WEBAUTHN_ORIGIN=https://xtrapec.it` (oppure la vera origine HTTPS dell'installazione). Verificare login passkey in test. Non lasciare admin senza TOTP/passkey funzionanti.
7. Dopo i collaudi, aggiornare lo **stesso** stack con `config/compose.portainer-0.3.0-beta.3-sync.yaml` e monitorare il worker IMAP unico.

**Rollback:** non usare `docker compose down -v`, `docker volume prune`, `alembic downgrade` o re-inizializzare il DB. Per ripristinare una versione precedente con schema differente serve il backup abbinato di DB e EML, con la stessa Fernet key, su un ambiente verificato prima del cutover.

**English:** Back up PostgreSQL and EML together, keep the legacy `megapec` Compose project/volumes/secrets, build the pinned `xtrapec-*` images, apply the preflight manifest, verify the API and mandatory admin MFA, then enable exactly one worker with the sync manifest. Public Docker Hub images are not available until CI release has passed.


### Correzione build Python, 23/11/2026 / Python build dependency fix

**IT:** il primo archivio sorgente 0.3.0-beta.3 conteneva un pin incompatibile: `cryptography==46.0.4` e `webauthn==3.0.1` (`cryptography>=49.0.0` richiesto da WebAuthn). Il presente artefatto di correzione FIX1 imposta `cryptography==49.0.0`. La modifica riguarda esclusivamente il dependency resolver e le note tecniche; non richiede migrazioni, modifiche ai segreti o variazioni al Compose. Sul server sorgente attivo `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/` applicare una sola volta la patch o aggiornare `backend/requirements.txt`. La build Docker e i flussi passkey reali devono ancora essere collaudati. **L'archivio sorgente originale non è' stato sovrascritto**, per preservare le evidenze.

**EN:** the initial beta.3 source archive had conflicting pins (`cryptography==46.0.4`, `webauthn==3.0.1` requiring `cryptography>=49.0.0`). FIX1 pins `cryptography==49.0.0`. No schema, Docker Compose or Fernet secret change is required. Rebuild from `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/`; live Docker and WebAuthn browser validation remain pending. The original source artifact remains archived for traceability.


**IT — test CI:** sistemata anche la chiave Fernet *di prova* negli workflow GitHub Actions (prima decodificava 35 byte; Fernet ne richiede 32). Nessuna credenziale reale o chiave degli utenti è coinvolta. I test locali con chiave di prova valida passano: 49/49. Il resolver pip su PyPI non può essere eseguito nell'ambiente sandbox senza DNS: la nuova risoluzione va confermata dalla build Docker sul server.

**EN — CI test fixture:** GitHub Actions' non-secret dummy Fernet key was also corrected (previously decoded to 35 bytes; Fernet requires 32 bytes). This does not change existing secrets. Local tests with a valid test key pass: 49/49. The dependency resolver must still be confirmed on the server because the development sandbox has no access to PyPI.

### FIX2 frontend build repair / Riparazione build frontend

**IT:** il backend `xtrapec-api:0.3.0-beta.3` risulta compilato sul server dopo FIX1. La build web del sorgente precedente fallisce su `contactsTotal` non letto (TS6133) e due tipi `BufferSource` in `webauthn.ts` (TS2345). Applicare la patch FIX2 **una sola volta** nella cartella `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`, verificare `node scripts/test_webauthn_encoding.mjs` (richiede `tsc` disponibile), quindi ripetere `bash scripts/build_local_0.3.0-beta.3.sh`. Il comando di build NON aggiorna Portainer. Tenere il Compose project legacy `megapec`, il volume EML/PostgreSQL e la chiave Fernet invariati.

**EN:** after FIX1 the backend image compiles on the Ubuntu host. The previous web source fails with one unused state variable (TS6133) and two JSON/WebAuthn buffer typing errors (TS2345). Apply FIX2 once in `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`, run the mocked WebAuthn regression with TypeScript available, and rebuild both local images. The build itself never deploys or changes data. Keep the existing `megapec` Compose project, persistent volumes and encryption key unchanged.
