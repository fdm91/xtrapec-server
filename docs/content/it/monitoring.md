# Monitoraggio e salute servizi

## Controlli quotidiani

Apri Amministrazione → Monitoraggio e integrità. Controlla stato e data ultimo aggiornamento dei servizi, quote delle PEC, errori di sync, code e audit. Uno snapshot vecchio non prova che il sistema sia sano. Il KPI caselle offline rappresenta fallimenti consecutivi della connessione IMAP principale, non lo stato SMTP. Verifica i singoli test, non solo il contatore. Il collector storage host è opzionale: non montare Docker socket o filesystem host completo per ottenere metriche. Configura soltanto il collector e il file snapshot documentati per la versione.

Da host Docker Standalone (sostituisci il progetto):

```bash
docker ps -a --filter label=com.docker.compose.project=xtrapec-new
docker stats --no-stream
free -h
df -h
```

Controlla in particolare worker, memoria disponibile e swap, volume EML, DB/WAL, backup, età ultima sync e coda. Avvia diagnosi prima di modificare risorse. Se lo spazio è quasi esaurito, sospendi nuove attività con procedura controllata, aumenta capacità o applica retention approvata; mai `docker system prune` come rimedio generico. Per errori ripetuti consulta [troubleshooting](troubleshooting.md).

## Monitoraggio e integrità
Il pannello resta visibile in Amministrazione, carica all'ingresso e si aggiorna ogni 30 secondi quando la scheda è visibile. Il refresh manuale legge subito gli snapshot del backend, senza avviare connessioni PEC o invii. L'ultimo aggiornamento del pannello e l'ultimo controllo IMAP effettivo per casella sono distinti. Verde = accesso riuscito recente; rosso = almeno tre errori di accesso consecutivi; avviso = errore parziale o verifica non recente; grigio = mai verificata o sospesa. Non si presume online una casella priva di evidenza. Stato e data del worker, code, database e audit sono separati. L'audit mostra automaticamente un campione dei 100 eventi più recenti; la scansione manuale è a lotti di massimo 500 eventi. Un campione positivo non dimostra integrità dell'intero storico.

## Riferimenti operativi

[Registro log, retention e syslog](logging-settings.md) · [Messa in produzione e controlli](production-checklist.md)

## Interpretare snapshot e heartbeat

| Indicatore | Interpretazione | Intervento iniziale |
|---|---|---|
| Online | Ultimo controllo recente riuscito | Verificare trend; non prova ogni futura connessione |
| Unknown | Nessun controllo verificabile | Controllare worker e configurazione, attendere primo ciclo autorizzato |
| Degraded | Fallimenti o ciclo in corso/non completato | Controllare durata, errori e provider |
| Offline | Almeno tre fallimenti consecutivi del controllo primario | Verificare rete, TLS e credenziali senza retry aggressivo |
| Stale | Snapshot vecchio rispetto alla frequenza | Controllare worker, carico e ultima conclusione |
| Paused | Casella non attiva secondo stato | Confermare che sospensione sia intenzionale |

Apri monitoraggio admin, confronta orario ultimo snapshot, worker start/finish, durata ed errori con l'intervallo atteso. Le statistiche di coda sono aggregate: una riga unknown non significa necessariamente job attivo. Per quote IMAP richiedi controllo autorizzato e leggi stato supportato/non supportato/errore, non stimare quota provider da spazio disco host. Per storage host confronta filesystem e snapshot collector; se non disponibile non interpretare come zero. Per audit integrità campionato, valid/mismatch/legacy_unsealed/unavailable hanno significati diversi: mismatch richiede incidente e preservazione evidenze, legacy non è un sigillo valido. Non riavviare automaticamente worker al primo snapshot stale: verificare prima invii/backup in-flight e memoria.
