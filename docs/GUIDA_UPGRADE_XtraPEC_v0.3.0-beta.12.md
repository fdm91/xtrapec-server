# XtraPEC 0.3.0-beta.12 — Guida di aggiornamento / Upgrade guide

**Sorgenti beta: NON aggiornare ancora lo stack `xtrapec` senza backup+restore isolato e verifica della migrazione PostgreSQL.** La build locale beta.11 ha esito PASS secondo il log dell'operatore; il deploy beta.12 non è' stato effettuato.

## 1. Preflight lettura e versione

- Verificare `/api/health`, `docker compose ls -a`, `docker inspect` dei container effettivi, volumi PostgreSQL ed EML, versione Alembic e immagine corrente. Annotare tag/ID delle immagini; non presumere che la beta.11 sia in esercizio solo perché è compilata.
- Proteggere la chiave Fernet e i secret esistenti senza stamparli o esportarli in report. Conservare lo stesso progetto Compose/Portainer `xtrapec` e nomi fisici reali dei volumi esistenti.

## 2. Lockfile npm riproducibile sulla VM

I pacchetti `frontend/package.json` di beta.11 e beta.12 usano lo stesso set di dipendenze. Sulla VM, dopo estrazione dello ZIP beta.12 in `/opt/xtrapec/XtraPEC_v0.3.0-beta.12`:

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.12
cp -n ../XtraPEC_v0.3.0-beta.11/frontend/package-lock.json frontend/package-lock.json
python3 - <<'PYLOCK'
import json
from pathlib import Path
p = Path('frontend/package-lock.json')
if not p.is_file():
    raise SystemExit('Lockfile beta.11 mancante: genera lockfile npm sulla VM')
v = json.loads(p.read_text())
if v.get('name') != 'xtrapec-web' or not isinstance(v.get('packages'), dict) or '' not in v['packages']:
    raise SystemExit('Lockfile inatteso, nessuna modifica')
v['version'] = '0.3.0-beta.12'
v['packages']['']['version'] = '0.3.0-beta.12'
p.write_text(json.dumps(v, indent=2) + '\n')
PYLOCK
node scripts/check_i18n.cjs
node scripts/check_design_contract.cjs
node scripts/check_brand.cjs
bash scripts/build_local_0.3.0-beta.12.sh
```

La `cp -n` non sovrascrive il lockfile già presente. **Conservare questo lockfile nell'archivio sorgente canonico e nel futuro repository Git**, altrimenti una nuova estrazione dello ZIP non può riprodurre la build senza il passaggio descritto. Se manca la beta.11 sulla VM, generare il lockfile tramite `node:22-alpine npm install --package-lock-only --ignore-scripts` su un host con registry raggiungibile, e verificarlo con `npm ci`.

## 3. Backup coerente e clone PostgreSQL

Congelare gli invii e le campagne, fermare soltanto il worker XtraPEC, preparare un dump custom PostgreSQL **e** copia EML coerente con `scripts/preupgrade_backup_0.3.0-beta.12.sh` dopo averne verificato volumi e destinazione; fare una prova di ripristino isolata e validare UID, percorsi, utenti, grants e allegati. Su **clone**, testare `alembic upgrade head` da `011_bulk_access_ui` a `012_email_preferences_quota_jobs` (tabelle user/mailbox email prefs, nuovi campi outbox e quota, notifiche). Verificare che vecchie PEC, snapshot quota, UID e grants siano invariati. I vecchi item email outbox senza scope verificabile vengono soppressi per sicurezza.

## 4. Portainer nello stack esistente, senza worker

Solo dopo collaudo DB/restore: aggiornare la definizione **esistente** `xtrapec` usando `config/compose.portainer-0.3.0-beta.12-preflight.yaml`, verificando prima mounts, secret e config esistenti. Il preflight NON contiene il worker. Validare health API `0.3.0-beta.12`, schema, login MFA/passkey, ACL utenti/gruppi, apertura modal Permessi, disattivazione utente, quota richiesta e stati, notifiche/email per casella, audit e traffico rete. Eseguire una sessione con utente non admin per confermare che nessuna MFA sia obbligatoria senza policy esplicita.

## 5. Worker singolo e test caselle

Solo con approvazione operativa attivare un unico worker tramite `config/compose.portainer-0.3.0-beta.12-sync.yaml`. Usare una PEC di prova per IMAP QUOTA supportato/unsupported, errori provider, email nuove/assegnazioni, preferenze per casella e revoca accesso prima della coda SMTP. Su provider senza QUOTA verificare lo stato "non supportato" anziché 0%. Controllare i log solo per classe d'errore, non credenziali.

**Rollback:** nessun downgrade Alembic automatico. Se la migrazione ha modificato lo schema, ripristinare **insieme** database ed EML con immagini precedenti, volumi veri e la **stessa** Fernet key. Vietati `down -v`, prune e duplicazione stack.

**English:** use the exact same `xtrapec` stack and real volume mounts, retain the Fernet key, copy and version the beta.11 npm lockfile (same dependencies), run `npm ci`/Vite and backend image builds, prove coherent DB+EML restore, test the additive `011→012` migration on a PostgreSQL clone, preflight *without* a worker, then enable just one worker for provider tests. Never run destructive Compose or Alembic rollback automatically.
