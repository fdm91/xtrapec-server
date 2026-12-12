# Importazione archivi PST

Questa funzione è **CLI opzionale**, non un wizard web. Converti PST offline in EML e importa su casella di prova PostgreSQL. Il mount di importazione è sul servizio API, non sul worker. Tieni il worker fermo e la recovery isolata; non connettere provider reali.

## Importazione PST (CLI opzionale)
`PST_IMPORT_ROOT` indica la directory privata sull'host. L'overlay `compose.pst.yaml` monta la directory in sola lettura su `/imports/pst` per API; non abilita alcun import automatico. Non applicare overlay alla produzione con questi sorgenti di sviluppo. La conversione usa `readpst` di una distribuzione supportata su una macchina isolata offline senza segreti applicativi, con spazio/quota limitati. Depositare il PST, preservarlo e farne una copia di sicurezza. `python3 scripts/stage_pst_040.py --root /percorso/privato --pst archivio.pst` genera `pst-<sha256>/eml` e manifest, elenca cartelle. Non sostituire manifest o modificare file durante la procedura. Definire una mappa JSON completa, ad es. `{"Inbox":"inbound","Sent Items":"outbound","Deleted Items":"skip"}` (nomi reali ricavati dal convertitore). La mappa va conservata; un archivio già registrato non accetta una mappa o casella differente.

Su futura istanza di prova migrata, con mount in sola lettura e file JSON nel mount, eseguire prima dry-run: `python -m app.cli.import_pst --sha256 HASH --mailbox-id UUID --mapping /imports/pst/map.json`. Solo dopo validazione, `--apply` con PostgreSQL, sincronizzazione della casella sospesa o lock acquisibile, backup DB+EML coerente e spazio sufficiente. Non eseguire su SQLite in esercizio. Il ledger per archivio e voce è persistente, incluso nei backup dati: lo stesso PST rinominato o ripetuto non viene reinserito, e le voci byte-identiche già presenti per casella/direzione non vengono duplicate. Ripresa per voce dopo commit; se un messaggio viene eliminato, il ledger ne impedisce la reimportazione involontaria. Non garantisce equivalenza semantica tra PST riscritti o EML convertite diversamente, né deduplicazione retroattiva rispetto a futuri UID IMAP. Lo storico importato è gestito, senza regole, notifiche o invii, con origine PST. Le ricevute ricostruite restano osservazioni non collegate automaticamente e non costituiscono prova di integrità originale. Conservare il PST originale. Nessun collaudo di `readpst` su archivio reale ancora effettuato; fixture di staging sintetiche soltanto.


## Overlay e avvio CLI

Il sorgente include questo overlay opzionale. Usarlo solo dopo aver verificato che il Compose base sia quello del clone e che l'ambiente Docker supporti bind read-only. Non applicarlo al live. In Portainer aggiungere l'equivalente mount e variabile al solo servizio API del clone, dopo aver verificato il diff.

```yaml
# Optional development overlay; no parser and no automatic import.
services:
  api:
    environment:
      PST_IMPORT_ROOT: /imports/pst
    volumes:
      - type: bind
        source: ${PST_IMPORT_ROOT:?Set private host directory}
        target: /imports/pst
        read_only: true
        bind:
          create_host_path: false
```

## Preparare un'importazione senza alterare la posta attiva

Inventaria PST, dimensioni, origine, autorizzazione e hash; lavora su copia protetta. Predisponi root import montata read-only o secondo contratto del servizio, file leggibili dal container previsto, spazio sufficiente per output temporaneo e EML/DB. In lab verifica prima un PST piccolo e sintetico, scegli casella di destinazione e controlla direzione/cartelle, date, allegati e ricevute. L'importazione non è sincronizzazione IMAP e non conferisce validità giuridica ai dati storici. Non ripetere un job fallito senza verificare cosa è già stato importato, non eliminare originali. Controlla i limiti e dipendenze del pacchetto, gli errori e i conteggi effettivi. Prima di usare PST reale serve collaudo di integrità e duplicati della versione, autorizzazione e backup; non attestare supporto per ogni formato Outlook o archivio corrotto.
