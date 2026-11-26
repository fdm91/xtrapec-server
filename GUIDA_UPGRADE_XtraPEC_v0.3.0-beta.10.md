# XtraPEC 0.3.0-beta.10 — guida upgrade Portainer / Portainer upgrade

**Sorgenti beta non pronti per produzione. NON avviare un upgrade finché i test bloccanti non sono stati completati.** Nessun deploy viene eseguito dal pacchetto.

## Identificazione ambienti e protezione dati

1. Verificare `GET /api/health`, immagini e migrazione attualmente in esecuzione **prima** di qualunque cambiamento. Lo stack esistente è `xtrapec`: modificare **solo quello** in Portainer, senza crearne un secondo. Il suo percorso di sviluppo è `/opt/xtrapec/XtraPEC_v0.3.0-beta.10/` e i backup vanno in `/opt/xtrapec-backups/`.
2. Verificare tramite `docker inspect` i montaggi reali di database e archivi PEC. Sull'installazione storica i volumi fisici erano `megapec_postgres_data` e `megapec_mail_data`, da riusare come `external: true` **solo se confermati dai container live**. Non utilizzare `down -v`, volume prune, cancellazione stack, reset UID, rinomina indiscriminata dei volumi o cambio della chiave Fernet.
3. Sospendere gli invii, disabilitare globalmente le campagne ed arrestare **solo il worker XtraPEC**, non il database né gli altri servizi ospitati. Prima della migrazione creare backup coerente `pg_dump -Fc` e archivio EML, verificare checksum, eseguire un **restore di prova isolato**, conservare segreti e chiave Fernet al sicuro senza copiarli in log o documentazione.

## Build e preflight

1. Estrarre il pacchetto sorgente completo in `/opt/xtrapec` preservando le directory di versione, quindi: `cd /opt/xtrapec/XtraPEC_v0.3.0-beta.10 && bash scripts/build_local_0.3.0-beta.10.sh`.
2. Bloccare il deploy se `frontend/package-lock.json` non è presente e versionato, se `npm ci`, `tsc -b && vite build`, test Python, dependency checks o immagini Docker non passano. La presenza di `openpyxl==3.1.5` deve essere verificata nell'immagine API/worker.
3. Provare `009_enterprise_ops -> 010_campaigns_auth` su **clone PostgreSQL** prima dell'ambiente reale; confrontare numero PEC, percorsi EML, cursori INBOX e Sent/archivi, utenti/gruppi e grant. Non effettuare downgrade automatico: per recupero usare il restore coerente del DB+EML+immagini con la stessa Fernet.
4. Nel medesimo stack Portainer scegliere `config/compose.portainer-0.3.0-beta.10-preflight.yaml` **senza worker**; verificare migrazione 010, API/web healthy, login locale/LDAP, TOTP/passkey, filtri, messaggi, EML, assegnazioni, notifiche e autorizzazioni per casella. Le campagne rimangono disabilitate per default.
5. Solo dopo smoke test e consenso operativo, scegliere `config/compose.portainer-0.3.0-beta.10-sync.yaml` con **un singolo worker**. Usare account e caselle PEC di prova e controllare manualmente la campagna con un destinatario, poi con più destinatari, correlazione ricevute, esito incerto e ripartenza. Testare anche le nuove policy MFA da una **seconda sessione admin** per evitare lockout.

## English checklist

Development only. Verify the existing `xtrapec` Portainer stack and actual volume mounts, preserve `APP_ENCRYPTION_KEY` and the historic database/EML volumes, stop only the PEC worker, take and restore-test matched backups, build the frontend and backend from version-pinned sources, migrate a **PostgreSQL clone** to Alembic `010_campaigns_auth`, update the existing stack first with the **no-worker preflight** Compose, perform HTTPS/LDAP/MFA/PEC smoke tests, and only then enable **one** worker. Bulk campaigns are opt-in and never retried automatically after uncertain SMTP outcomes. Never run `down -v`, volume prune, destructive downgrades or a second stack. Missing npm/Vite/restore/provider gates block the deploy.
