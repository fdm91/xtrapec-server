# XtraPEC 0.8.2 — installation candidate / Candidato installazione

**Non è un download pubblico installabile:** i Compose finali verranno generati da `upgrade-manifest.json` con i digest effettivi collaudati. Non usare i template interni né inventare digest. Non usare i volumi storici MegaPEC/XtraPEC. Il kit non modifica gli stack esistenti.

## Quick start — IT

Dopo pubblicazione e verifica, chi installa scarica `compose.yaml` e `.env.example` dalla release GitHub `v0.8.2`. Docker Engine con Compose v2 su Linux amd64; Portainer su ambiente Docker Standalone. La compatibilità arm64 non è ancora certificata. Prima dell'installazione dimensionare lo storage delle PEC, DB, allegati e backup, consultando i requisiti ufficiali verificati. Per il primo collaudo usare Engine/VM dedicato, senza caselle o volumi produttivi; scegliere stack/progetto univoco `xtrapec-public-qa`. La porta 8088 è un default modificabile.

Variabili obbligatorie alla prima installazione:

| Variabile | Valore |
|---|---|
| POSTGRES_PASSWORD | Password univoca e robusta del DB integrato; preferire stringa casuale alfanumerica o URL-safe. |
| APP_ENCRYPTION_KEY | Chiave Fernet URL-safe base64 di 32 byte, nuova per ogni istanza. Conservarne copia protetta e non cambiarla sulle installazioni esistenti. |
| BOOTSTRAP_ADMIN_EMAIL | Indirizzo email valido, controllato dall'amministratore iniziale. |
| BOOTSTRAP_ADMIN_PASSWORD | Password forte, almeno 10 caratteri e maiuscole/minuscole/cifre/simbolo; raccomandati almeno 20. Usare una password distinta da quella DB. |

Per generare i segreti sulla propria workstation, non in chat o repository:

```sh
openssl rand -hex 32
openssl rand -base64 32 | tr '+/' '-_'
```

Il primo comando genera password DB; il secondo genera chiave Fernet. La password bootstrap va creata con il proprio password manager. Non usare i valori di esempio, non condividere `.env`. `COOKIE_SECURE=true` per TLS; `false` soltanto laboratorio locale via loopback. Per passkey configurare RP ID e origin HTTPS effettivi. `UPDATE_IMAGE_NAMESPACE=fdm91`, `UPDATE_CHANNEL=stable`, `UPDATE_AUTO_CHECK=true` sono già predefiniti. `POSTGRES_DB` e `POSTGRES_USER` hanno default `xtrapec` nelle nuove installazioni; non rinominare il DB di una istanza esistente.

### Docker Compose

```sh
cp .env.example .env
chmod 600 .env
# Compilare .env con il proprio editor; non stampare segreti.
docker compose config --quiet
docker compose up -d
docker compose ps -a
```

Nessuna build locale; il servizio `migrate` esegue `alembic upgrade head` automaticamente prima dell'API. Il worker aspetta API healthy e migrazione terminata con successo. Solo web pubblica la porta su `127.0.0.1`; configurare reverse proxy HTTPS sull'host verso `127.0.0.1:8088`. Per una prova locale senza TLS accedere con tunnel SSH e `COOKIE_SECURE=false`, mai esporre pubblicamente HTTP.

### Portainer

1. Ambiente Docker Standalone di laboratorio → Stacks → Add stack. Nome nuovo `xtrapec-public-qa`, mai `xtrapec` se già esistente. Se il reverse proxy è un container nello stesso Engine, usare `compose.proxy.yaml` invece del file con porta loopback. Configurare `XTRAPEC_PROXY_NETWORK` con il nome reale della rete e `XTRAPEC_PROXY_ALIAS` con un alias univoco come `xtrapec-public-qa-web`. Solo web partecipa alla rete proxy; nessuna porta DB/API pubblicata.
2. Incollare/caricare il Compose della release. Caricare la variante `.env.example` corrispondente, compilare variabili, scegliere deploy. Per prova controllata iniziare con `compose.preflight.yaml` o `compose.proxy.preflight.yaml` (stessi volumi scoped allo stack, nessun worker); dopo verifica e onboarding aggiornare con il Compose completo senza cambiare nome/chiavi/volumi.
3. Attendere `migrate` Exited (0), db/api/web healthy; worker running solo nel profilo completo. Configurare HTTPS con dominio distinto da produzione, ad esempio `qa.example.org` sostituito dal proprio dominio; nel proxy container upstream `xtrapec-public-qa-web:8080`, non riutilizzare l'alias produttivo. Il certificato deve essere valido.
4. Effettuare accesso iniziale, MFA, scelta definitiva modalità Personal/Enterprise, configurazione GUI e una casella di test dedicata; cancellare dal contesto di deployment le variabili bootstrap dopo il primo accesso riuscito. Non collegare PEC produttive durante QA.

### PostgreSQL esterno

Usare un singolo file `compose.external.yaml` o variante `.proxy.yaml` (non overlay di quello integrato). Richiede PostgreSQL 17, database/ruolo dedicati, host TLS verificabile, password file e CA file montati in sola lettura e leggibili dall'UID 10001, senza disattivare `verify-full`. Le variabili `EXTERNAL_POSTGRES_HOST`, `EXTERNAL_POSTGRES_PORT`, `EXTERNAL_POSTGRES_PASSWORD_FILE`, `EXTERNAL_POSTGRES_CA_FILE`, `POSTGRES_DB`, `POSTGRES_USER` sono nella variante env. Preparare server, DNS e file prima del deploy. Nessuna migrazione di un database già in uso senza backup/restore e upgrade testato.

## Portainer QA — evidence checklist

Use a new isolated Docker Standalone environment (amd64). Do not use production volumes or mailboxes. Before deploy, ensure the exact public digest references are readable without registry credentials. `docker --config` with a fresh empty temporary directory on the QA host and `docker pull docker.io/fdm91/xtrapec-...@sha256:...` should succeed for all three exact digests; verify the digests against the signed release manifest. Never treat a local image ID as a registry manifest digest. Do not remove images from a production Engine. Capture only non-sensitive results.

```sh
# Read-only, after new Portainer stack is deployed:
docker ps -a --filter label=com.docker.compose.project=xtrapec-public-qa \
  --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
# Replace the URL with the actual valid HTTPS test host.
curl --fail --silent --show-error https://qa.example.org/api/health
```

Check schema with `docker exec` on the exact QA database container: query `SELECT version_num FROM alembic_version;` expected `036_rule_run_reports`. Verify PG major 17, migrate exit 0, all healthy, no unexpected restart; browser login, owner MFA/passkey, installation mode, upload/send/receive/test receipts, ACL, sync, logout, persistent volumes across restart, backup/restore in isolated clone. Test Personal and Enterprise on **separate** fresh stacks because mode is permanent. Review secret-free logs. Test integrated/external and local/proxy profiles before claiming supported. Check the footer version `0.8.2`, channel stable, “current” once both API and web stable aliases match the release. Manual check in version dialog; also verify automatic check. On error do not alter aliases to simulate a newer version: synthetic tests cover that case. No automatic upgrade is performed. For genuine upgrade, use verified `upgrade-manifest.json`, fresh backup and approved procedure; if no tested path, refuse.

## Quick start — EN

After approval and publication download `compose.yaml` and `.env.example` from v0.8.2. Docker Compose v2 or Docker Standalone Portainer on Linux amd64 (arm64 not yet approved). Use a new named project, independent named volumes and an unused loopback port or a unique reverse-proxy alias. Set database password, independent 32-byte URL-safe Fernet encryption key, initial administrator email and strong password; protect `.env` and back up the key. Set HTTPS, WebAuthn relying party/origin as needed. The database and user default to `xtrapec`; stable update channel is configured. `docker compose config --quiet` and `docker compose up -d` are sufficient for a normal new integrated deployment. For Portainer upload the Compose and environment, Deploy the stack. For controlled acceptance start with the preflight file and then switch to the full file without renaming the stack or changing volumes. Migrations are automatic, API health gates web and worker. The proxy variant attaches only web to an existing proxy network and uses an explicit unique alias. External PostgreSQL has its own standalone file, dedicated DB/role and verified TLS CA/password files. First login requires MFA, then permanent mode selection. Remove bootstrap credentials after successful first login. Never deploy this candidate with invented digests or reuse production storage. Follow the complete verified official documentation and checklist before opening the instance to real users.

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.
