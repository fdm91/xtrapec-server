# Registro log, retention e syslog

Percorso: Amministrazione → Registro log e syslog. Solo admin. Il registro audit applicativo e i log Nginx/Docker/OS sono distinti; la retention GUI non configura logrotate o il collector remoto.

## Retention

`0` = nessuna scadenza automatica. Se abiliti una durata, minimo 184 giorni, massimo 36500. Prima verifica obblighi aziendali, legali e protezione audit. Registra approvazione e backup; scadenza è eliminazione, non semplice filtro. Controlla integrità e checkpoint, eventuali errori sospendono la retention. Non alterare direttamente tabelle audit. Per politiche più articolate usare processo amministrativo approvato.

## Syslog

1. Predisponi collector su rete di gestione, listener TLS (esempio 6514), CA attendibile e regole firewall. Monta CA `SYSLOG_CA_FILE` nel container API/worker, read-only e leggibile runtime. Verifica hostname. TCP plaintext esiste ma non va esposto; adottarlo soltanto dopo analisi rete e riservatezza.
2. Inserisci host senza schema, porta e trasporto, abilita inoltro, salva. Usa azione test/monitoraggio disponibile; genera evento sintetico innocuo (es. modifica preferenza di test) e verifica collector, timestamp, identificatore e backlog. Non inviare contenuti reali al collector non autorizzato.
3. Controlla in Monitoraggio l'ultimo invio, errori e coda. Se TLS fallisce verifica CA/nome/clock prima di modificare trasporto. Non disabilitare verifica certificati. Mantieni retention e ACL collector separatamente.

Checkpoint HMAC: mount protetto dedicato e intervallo in ore; copia checkpoint su destinazione indipendente e verifica. Il sigillo singolo rileva alterazioni del record, non ogni cancellazione; legacy_unsealed e unavailable sono distinti da mismatch. Nessuna attestazione di immutabilità legale.

## Parametri — Settings

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `retention_days` | `int` | `0` | `ge=0, le=36500` | 0 = conservazione senza scadenza automatica; altrimenti 184–36500 giorni. Verificare obblighi e integrità prima di abilitare. |
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `host` | `str` | `''` | `max_length=253` | Hostname del servizio remoto, verificare DNS, percorso rete e certificato. |
| `port` | `int` | `6514` | `ge=1, le=65535` | Porta TCP servizio; adattare al trasporto e configurazione reale. |
| `transport` | `Literal['tls', 'tcp']` | `'tls'` | — | tls raccomandato con CA; tcp in chiaro solo su rete di gestione protetta, previa valutazione. |

## Retention e collector: verifica controllata

Definisci prima la durata approvata, eventuale necessità di conservazione esterna e chi può leggere i log; 0 disattiva la scadenza automatica e non equivale a una policy legale. Non abbassare retention su un archivio reale senza valutare l'eliminazione dei record. Per syslog prepara hostname, porta TLS e CA, collector limitato alla rete di gestione. Salva e genera un evento sintetico autorizzato, verifica ricezione, timestamp, tipo, assenza di segreti e coerenza ID. Simula indisponibilità collector solo in lab e controlla code/stato, recupero e limiti. Non disabilitare audit o inviare payload completi per diagnosticare. I checkpoint esterni devono essere custoditi separatamente e verificabili; un file sullo stesso host non protegge da compromissione completa. Registra policy effettiva e prova di lettura dal collector.
