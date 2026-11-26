# Aggiornamento XtraPEC v0.3.0-beta.15 / Upgrade guide

Sorgenti di sviluppo. Prima di qualsiasi aggiornamento verificare versione e mount reali dello stack `xtrapec` e disponibilità backup coerente PostgreSQL+EML. Conservare la chiave Fernet. Non creare un nuovo stack.

## Compilazione senza deploy

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.15
bash scripts/build_local_0.3.0-beta.15.sh
```

Lo script cerca lockfile compatibili nelle beta precedenti oppure genera con Node 22, quindi `npm ci`/TypeScript/Vite in Docker. Il registry non è disponibile nell'ambiente di sviluppo: il file non è ancora nell'archivio. Dopo la build, salvare il SOLO `frontend/package-lock.json` nei sorgenti ufficiali; non inviare `.env` o segreti. `node scripts/check_release_lockfile.cjs` deve passare per il rilascio pubblico.

## Preflight e verifica

Sospendere gli invii e fermare il solo worker per il backup, verificare ripristino isolato e migrazione `013_imap_sources_archive -> 014_branding_settings` su clone PostgreSQL. Aggiornare lo stesso stack con `config/compose.portainer-0.3.0-beta.15-preflight.yaml`; verificare versione, utenti, messaggi, ACL, EML, quote e nuovo logo. Prima di riattivare worker con `-sync.yaml`, provare personalizzazione come admin e diniego come operatore; logo PNG/JPEG/WebP valido, immagine invalida rifiutata, ripristino, fallback; controllare footer immutato. Verificare tutte le pagine in IT/EN, dark/light, desktop/tablet/mobile, zoom 200%, focus, menu e filtri. Se un controllo fallisce non abilitare il worker o proseguire con deploy. Mai `down -v`, prune, reset UID, downgrade schema automatico o rotazione Fernet; rollback coerente tramite backup testato e immagini precedenti.

**English:** build on Ubuntu with the script above; retain the actual resolved lockfile for reproducible releases. Preserve existing stack, database, EML volumes and encryption key; test backup/restore and additive migration 014 on a clone, then preflight without worker. Check admin logo upload/reset, denied operator writes, immutable footer and every page in both themes/languages at target viewport sizes and 200% zoom. Restore matching DB/EML and images if needed. No remote deploy executed.
