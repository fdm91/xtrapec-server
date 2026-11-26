# Aggiornamento XtraPEC v0.3.0-beta.16 / Upgrade guide

Development beta. Non aggiornare lo stack `xtrapec` finché build e test sul clone non sono conclusi. Accertare versione, health, mount e schema effettivi; mantenere stack, credenziali, volumi PostgreSQL/EML e chiave Fernet esistenti. Nessun nuovo stack.

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.16
bash scripts/build_local_0.3.0-beta.16.sh
```

Lo script verifica o recupera un lockfile compatibile da beta.15/.14/.13/.12/.11 o lo genera in Node 22; poi esegue `npm ci`/build nel container. Conservare il **solo** `frontend/package-lock.json` generato per archiviarlo e versionarlo, senza .env o segreti. Registry non disponibile entro timeout nell'ambiente di sviluppo; lockfile non incluso.

## Preflight

1. Sospendere invii, fermare solo worker per backup coerente PostgreSQL+EML, verificare restore isolato. Testare Alembic `014_branding_settings → 015_identity_roles_health` su clone PostgreSQL. Le precedenti migrazioni devono essere già applicate o collaudate in sequenza.
2. Verificare conservazione UID, EML, utenti, grant, gruppi, audit, stati PEC. Nuovi ruoli preset non vengono assegnati automaticamente; i grant storici conservano diritti legacy. Gli utenti già inattivi restano bloccati fino a esplicita riattivazione.
3. Usare lo stesso stack e Compose `config/compose.portainer-0.3.0-beta.16-preflight.yaml` senza worker; verificare login, MFA, ACL negative/positive, ruolo custom, lettura senza download, API scopes, profili e LDAP con account test. Lasciare cache off fino a collaudo, esplicita accettazione rischio e test di revoca.
4. Provare In arrivo default, filtro Gestite, KPI e tre fallimenti/recupero IMAP in ambiente isolato. Verificare UI reale IT/EN, light/dark, mobile/desktop, focus. Se tutti i gate passano, abilitare worker singolo con `-sync.yaml`. Monitorare health e log senza divulgare segreti.
5. Se un gate fallisce, non procedere. Rollback dopo migrazione tramite restore coerente **DB+EML** e immagini precedenti; mai downgrade distruttivo automatico, down -v, prune o reset UID.

**EN:** build using the script, retain only the resolved npm lockfile. Verify actual running stack/version/mounts, freeze sends and stop worker for coherent backup, prove restore on PostgreSQL clone and migration 014→015. Existing ACL/UID/EML/history remain. Test role assignment/revocation, denied downloads and cross-mailbox access, strong auth/LDAP with cache disabled until explicitly validated, workflow and offline threshold, API scope and browser themes/languages. Preflight same stack without worker; enable single worker only after checks. Restore matching prior database/files/images on failure, never delete volumes or rotate Fernet. No live deployment executed.
