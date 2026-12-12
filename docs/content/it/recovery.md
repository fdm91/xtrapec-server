# Disaster recovery e backup nativo

## Backup nativo coerente (PostgreSQL integrato)

Questa procedura richiede una finestra autorizzata: durante il freeze, blocca nuove richieste sul proxy, ferma API e worker del solo progetto, lascia DB avviato. Verifica che non siano presenti job attivi o altri writer. Non eseguire su uno stack di cui non conosci nomi, mount o topologia. Per DB esterno concorda snapshot/dump con il DBA.

Esempio dalla directory della propria installazione integrata; sostituisci progetto e file con quelli reali, non riutilizzare un template di nuova installazione su produzione:

```bash
umask 077
mkdir -p /secure/backups/xtrapec-test
# Freeze autorizzato, dopo aver bloccato ingress e verificato i job
docker compose -p xtrapec-new -f compose.integrated.yaml stop worker api web
docker compose -p xtrapec-new -f compose.integrated.yaml exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > /secure/backups/xtrapec-test/db.dump
```

Controlla codice di uscita, `pg_restore --list` con client compatibile e dimensioni; se fallisce non proseguire. Copia il volume EML reale tramite snapshot storage coerente o un container temporaneo approvato con il volume montato read-only, preservando metadati e permessi. Includi Compose, env protetto, chiave, file segreti, configurazioni esterne, manifest immagini/schema; non inviarli su Drive in chiaro. Crea hash, proteggi e trasferisci la copia su destinazione indipendente. Dopo backup verificato ripristina i servizi originali nell'ordine DB/API/web/worker, controllando health e coda. Non rigenerare chiave.

## Ripristino su clone isolato

1. Crea progetto, database, rete e volumi nuovi; nessun worker, nessun accesso a provider reali e nessun DNS pubblico.
2. Usa le immagini e lo schema compatibili con il backup; verifica hash, chiave e autorizzazioni. Ripristina il DB in target vuoto e i file EML coerenti nello storage clone, preservando permessi. Non importare su DB attivo.
3. Avvia API/web senza worker, verifica schema, conteggi, decrittazione, login/MFA, un EML campione con hash, ricevute, ACL, audit e configurazioni. Rileva job sospesi o incerti senza inviarli.
4. Registra tempi, errori e risultati. Se una verifica fallisce, conserva originale e backup; correggi sul clone.
5. Un cutover reale richiede autorizzazione, freeze, ultimo backup, riconciliazione dati/queue ed eventuale rollback. La chiave originale deve essere disponibile; non effettuare downgrade automatico.

RPO/RTO sono misurabili soltanto con prove effettive. Il restore applicativo selettivo richiede la configurazione di recovery dedicata descritta in [backup](backup.md).

## Parametri — RestoreIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `groups` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=len(GROUPS)` | Categorie backup ammesse da contratto; selezionare dipendenze coerenti. |
| `confirmation` | `str` | `Obbligatorio` | — | Testo conferma richiesto dal flusso di ripristino, non automatizzare alla cieca. |

## Runbook di recupero su macchina separata

Prima della prova identifica il backup scelto, versione/schema, immagini esatte, configurazione, chiavi applicative e di backup, inventory EML e data ultimo punto recuperabile. Predisponi progetto, DB e volumi nuovi e isolati; impedisci accesso a SMTP/IMAP/LDAP e code reali. Verifica checksum dell'archivio e disponibilità chiavi senza stamparle. Ripristina secondo formato e procedura prevista: backup applicativo e copia fisica PostgreSQL non sono intercambiabili. Per copia fisica garantire versione PostgreSQL compatibile e arresto pulito al momento della copia; per dump logico ripristinare oggetti e owner secondo piano. Confronta revisioni schema e dati; avvia senza worker, verifica login, EML originali, allegati, audit, ACL e ricevute campione. Non usare backup config-only per dichiarare recuperato l'archivio.

Registra tempo dalla richiesta di recupero alla disponibilità verificata (RTO) e differenza tra ultimo punto dati recuperato e incidente simulato (RPO). Prima di qualsiasi cutover reale congelare i writer, valutare nuovi messaggi e invii in corso o incerti, riconciliare con provider; non avviare worker su copie duplicate. Se un controllo fallisce, preserva clone ed evidenze e correggi la causa; non toccare gli originali. Un restore riuscito non autorizza il ritorno automatico alla produzione.

## Controllo dei job dopo il ripristino

Per backup applicativo controllare che non siano stati ripristinati job e report transitori di regole. Nel clone fisico 036 possono esistere record operativi precedenti: mantenere i worker isolati, esaminare stato e ACL senza riavviare elaborazioni o invii. Validare separatamente l’archivio PEC e i documenti scaricati.
