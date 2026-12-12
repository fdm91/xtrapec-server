# PostgreSQL esterno

## Preparare un database dedicato

Usa PostgreSQL 17, hostname raggiungibile dal container, DNS coerente con il certificato e CA verificata. Crea un database e un ruolo dedicato con proprietà del proprio schema; non usare superuser o database condiviso. Consenti la connessione solo dalla rete applicativa prevista e verifica con il DBA regole TLS, backup, spazio, connessioni e migrazioni. Per una nuova installazione, da una sessione psql amministrativa autorizzata:

```sql
CREATE ROLE xtrapec LOGIN;
\password xtrapec
CREATE DATABASE xtrapec OWNER xtrapec;
```

Il comando `\password` è un metacomando psql interattivo; non mettere la password in SQL o shell history. Per installazioni esistenti non ricreare ruolo, database o schema.

## File e variabili

Usa [Compose esterno](../downloads/compose.external.yaml) o la coppia [Portainer](portainer.md). Prepara password senza newline superflue e CA PEM in file protetti sull'host, leggibili dall'utente runtime del container; mount read-only, nessun contenuto in Git/Drive. Compila `EXTERNAL_POSTGRES_HOST`, `EXTERNAL_POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `EXTERNAL_POSTGRES_PASSWORD_FILE`, `EXTERNAL_POSTGRES_CA_FILE`. Il Compose imposta `DATABASE_MODE=external`, `POSTGRES_PASSWORD_FILE` e `POSTGRES_SSLROOTCERT` e monta i file su migrate, API, worker. Non sovrapporre YAML integrato ed esterno. Verifica TLS con `sslmode=verify-full` dal percorso di rete effettivo, senza esporre credenziali. Il migrator deve terminare correttamente; se fallisce, non saltare la migrazione e non inizializzare altrove. I volumi EML e backup restano locali all'applicazione e vanno salvati insieme al DB. Il failover PostgreSQL e le procedure HA sono responsabilità del DBA e richiedono collaudo dedicato.

## Collaudo con il DBA prima del migrator

Concorda PostgreSQL 17, database vuoto dedicato, ruolo proprietario degli oggetti necessari e nessun privilegio superuser per XtraPEC. Il migrator deve poter creare/aggiornare gli oggetti nel database previsto: un ruolo con sola lettura non è sufficiente. Conserva CA e password in file separati protetti, non in YAML pubblico. Usa hostname che risolve dal network dei container e coincide con il certificato, non un IP scelto per evitare un errore TLS.

Esegui una prova `psql` da un client autorizzato nella stessa zona di rete, con `sslmode=verify-full` e CA configurata; inserisci la password attraverso il prompt o un meccanismo protetto. `SELECT current_database(), current_user;` deve indicare database e ruolo attesi. Una query su `pg_stat_ssl` per il proprio PID permette di verificare TLS effettivo. Non disabilitare verify-full per un mismatch; correggi DNS, CA o certificato. Non stampare il DSN completo. Verifica connessioni e limite di pool con il DBA, backup indipendente e restore coerente anche del volume EML. Dopo migrate controlla revisione schema e integrità; non consentire accesso PostgreSQL pubblico. I file esterni usano mount password/CA: verifica i percorsi dall'host Docker e i permessi dell'utente container senza stamparne il contenuto.
