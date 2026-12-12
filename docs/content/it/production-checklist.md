# Messa in produzione e controlli

## Condizioni di ingresso

Release stable approvata, manifest con digest effettivi, documentazione HTTPS della stessa release, QA installazione e migrazioni, sicurezza e restore. Una candidata mostrata nel selettore non è autorizzata alla produzione. Definire titolare servizio, finestra, RPO/RTO e piano incidenti; conservare configurazione e chiavi fuori dal server in un secret manager. Nessun `latest` flottante.

## Runbook nuova installazione

| Ordine | Azione | Evidenza richiesta | STOP se |
|---|---|---|---|
| 1 | Inventario host, progetto, rete, volumi, DNS e spazio | Nessun conflitto, versione supportata, digest | Risorse insufficienti, tag assente |
| 2 | Prepara file e segreti | YAML validato, env protetto, CA/chiave corrette | Placeholder, DB non dedicato |
| 3 | Avvia DB/migrator/API/web, niente worker | Exit 0 migrator, schema atteso, health | Migrazione/health/ID errati |
| 4 | Proxy TLS e access list privata | HTTPS verificato, no porta DB/API | Certificato o route errata |
| 5 | Owner/MFA, modalità definitiva, policy | Login separato riuscito, accesso non autorizzato negato | Lockout, modo errato |
| 6 | Casella di prova, grant e config | Test IMAP/SMTP consentiti, nessun accesso extra | ACL o connessione fallita |
| 7 | Backup e restore di prova | Copia indipendente, hash, clone leggibile | Restore non verificato |
| 8 | Attiva worker, prova sync e invio autorizzato | Un solo coordinatore, ricezione e stato ricevute | Unknown, duplicati, coda in crescita |
| 9 | Apri utenti autorizzati e osserva | SLA interno e baseline monitoraggio | Errori nuovi o risorse critiche |

## Verifiche su host

Esempi per progetto `xtrapec-new`; sostituire il nome reale. Non stampare env o configurazioni con segreti. Per Portainer aprire lista container, controllare stato ed exit code del servizio migrate; per CLI usare stesso `-f`, `-p` e `--env-file` del deploy.

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new --format 'table {{.Names}}	{{.Image}}	{{.Status}}'
docker stats --no-stream
free -h
df -h
```

Per verificare schema dal solo API attivo (non modificare DB):

```bash
docker exec NOME_API alembic current
```

Sostituisci `NOME_API` dopo inventario. Verifica UID/mount e storage marker, immagine tramite `docker inspect --format '{{.Image}}' NOME_API` senza leggere env. Il servizio health non prova la raggiungibilità dei provider. Esegui prova end-to-end con dati autorizzati e controlla EML originale, ACL, audit, ricevute, notifiche e restore.

## Accettazione e gestione giorno 2

Registra data, versione, schema, digest, responsabile, esiti e limiti. Giornalmente controllare errori, code, quota, spazio DB/EML, backup e ultima sync; periodicamente provare restore, rinnovo TLS, revoca utenti, privilegi e vulnerabilità. Su 5xx o errore migrazione, non riavviare ciclicamente né cancellare volumi: bloccare accessi e worker, salvare evidenze protette, seguire [troubleshooting](troubleshooting.md) e [rollback](upgrade.md). Se invio incerto, riconciliare col provider prima di nuova PEC. Non cambiare solo tag dopo migrazione.

## Matrice di accettazione prima di abilitare gli utenti reali

| Prova | Risultato richiesto |
|---|---|
| Login owner e operatore | MFA, cambio password temporanea e sessione corretti; nessun accesso PEC prima del completamento |
| ACL con due utenti | Lettore autorizzato legge; estraneo non vede né scarica conoscendo ID; permessi risposta/invio/download distinti |
| PEC inbound di test | Una acquisizione, EML integro, stato e assegnazioni corretti, nessun duplicato |
| Invio singolo autorizzato | Tentativo unico, originale e ID, ricevute per destinatario; nessun replay su timeout |
| Campagna se abilitata | Due destinatari di prova, due EML, report e gestione pausa/errore |
| Notifiche | Solo soggetti autorizzati, preferenze e consenso browser rispettati |
| Backup e restore | Copia coerente verificata su clone con chiavi, schema, EML, ACL e audit; RPO/RTO registrati |
| Browser e proxy | HTTPS valido, tema/lingua, mobile, download/upload, nessuna porta DB/API pubblica |

Le prove devono riferirsi agli esatti digest candidati e al DB di prova, non a un'esecuzione precedente su altri artefatti. Registra orario, identità di test e risultato; STOP se anche una verifica obbligatoria fallisce o manca. Abilita il worker solo dopo smoke senza worker e prova di recupero. In produzione controlla che esista un coordinatore previsto e che code, quote e spazio siano stabili. Il gate documentale approvato precede il rilascio e la produzione; la presenza di questa guida non costituisce approvazione.
