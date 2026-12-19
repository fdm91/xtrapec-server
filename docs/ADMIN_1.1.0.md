# xtraPEC Server 1.1.0

## Italiano

### Antispam

Abilita Antispam in Amministrazione. Le liste locali accettano indirizzi o domini esatti. Il consenso prevale sul blocco. Abilita anche il punteggio per analizzare la nuova posta ordinaria non gestita dopo le regole esplicite. Sono esclusi PEC, ricevute, messaggi ambigui e importazioni storiche. La classificazione sposta in Spam senza cancellare.

I pesi iniziali sono 2 per almeno quattro link o un link con IP, 2 per formule di urgenza o premio, 2 per dominio Reply-To diverso, 5 per allegati eseguibili o con macro e 4 per una corrispondenza DNSBL. Ogni segnale si conta una volta. Si può azzerare un peso. La soglia è inclusiva. Prova con oggetto “Urgente”, quattro link e un Reply-To su un altro dominio per ottenere 6. La simulazione non contatta servizi. L'audit registra punteggio, soglia, segnali e servizi indisponibili senza il corpo.

Lascia vuote le zone per escludere DNSBL. Sono ammessi fino a tre domini senza URL. Verifica condizioni di licenza, compatibilità del resolver e affidabilità della prima intestazione Received del tuo gestore. La query trasmette solo l'IPv4 pubblico rilevato al primo salto, in ordine inverso. Sono considerate positive solo risposte da 127.0.0.2 a 127.0.0.11. Le risposte di errore non aggiungono punti. Per esempio [Spamhaus ZEN](https://check.spamhaus.org/faqs/dnsbl-usage/) prevede limitazioni per uso commerciale e resolver pubblici.

Rspamd è facoltativo. Prima di abilitare la somma del punteggio, predisponi un servizio privato sulla rete isolata del worker. L'overlay di sviluppo `compose.rspamd.yaml` richiede `RSPAMD_IMAGE` con digest verificato e qualificato. Il worker invia l'EML ordinario completo fino a 10 MiB a `http://rspamd:11333/checkv2`. Non esporre questa porta. Il punteggio può anche essere negativo. Se il servizio non risponde continuano i controlli locali.

### Sicurezza della retention

Usa il monitor host in API e worker con lo stesso snapshot. La cancellazione manuale e automatica si sospende se la misura manca, è invalida, supera 180 secondi o un disco monitorato per host, Docker, posta o PostgreSQL supera il 95% effettivo. Il 95% esatto non supera la soglia. Restano necessari i controlli sul backup e sulla copia indipendente. I ripristini restano separati.

Con retention attiva su almeno una casella, ogni amministratore attivo riceve una notifica e una mail per ingresso nella condizione, indipendentemente dalle preferenze. La mail resta in coda finché SMTP è disattivato. Per la consegna servono SMTP e il worker di coordinamento. Il controllo si riattiva al rientro e un nuovo incidente genera un nuovo avviso.

### Regole e Android

Lo scudo verde identifica una busta PEC riconosciuta, quello rosso la posta ordinaria. Il colore indica il tipo di messaggio e non attesta la validità della firma. I trasporti anomali e i dati insufficienti mantengono un avviso testuale.

“Mittente (campo completo)” confronta l'intera intestazione From della busta. “Indirizzo del mittente” estrae l'indirizzo del messaggio originale per la PEC riconosciuta. Con “È uguale a” inserisci solo la mail. Verifica in anteprima prima di applicare regole allo storico.

In Gateway push Android inserisci l'origine HTTPS senza percorso, ID progetto, ID app e chiave pubblica Firebase limitata al client. Non inserire chiavi di servizio. Salva e verifica il gateway. Il salvataggio prevale sulle variabili di ambiente anche se disattivato. Il client compatibile ottiene i dati solo dopo l'autenticazione e la verifica dell'identità del gateway. Il cambio di configurazione richiede la registrazione dei dispositivi. Per la consegna servono un gateway separato, l'app firmata compatibile e il worker di coordinamento.

## English

### Spam filtering

Enable filtering in Administration. Exact address and domain allow entries override blocks. Enable scoring for new unmanaged ordinary mail after explicit rules. PEC, receipts, ambiguous envelopes and historical imports are excluded. Spam remains available.

Default weights are 2 for four or more links or an IP link, 2 for urgency or prize wording, 2 for a different Reply-To domain, 5 for risky attachments and 4 for a DNSBL match. Each signal counts once. Zero disables a weight. The threshold is inclusive. Simulate “Urgent” with four links and a Reply-To at another domain to score 6. Simulation uses no network services. The audit records scores, thresholds, signals and service failures without the body.

Leave zones empty to disable DNSBL. Add up to three domains without URLs. Check licensing, resolver requirements and whether your provider adds a trustworthy first Received header. Only the reversed public IPv4 of the first hop is queried. Only answers from 127.0.0.2 to 127.0.0.11 count. Errors add no points. [Spamhaus ZEN](https://check.spamhaus.org/faqs/dnsbl-usage/) restricts commercial use and public resolvers.

Optional Rspamd integration adds its signed score. Provision a private service on the worker's isolated network before enabling it. The development overlay `compose.rspamd.yaml` requires a qualified, digest-pinned `RSPAMD_IMAGE`. The worker posts the complete ordinary EML up to 10 MiB to `http://rspamd:11333/checkv2`. Keep the port private. Local checks continue if the service fails.

### Retention safety

Use the same host snapshot in API and worker. Manual and automatic deletions pause for absent, invalid or stale measurements (over 180 seconds), or usage strictly above 95% on monitored host, Docker, mail or PostgreSQL storage. Exactly 95% does not exceed the limit. Backup and independent recovery checks still apply. Restores are separate.

With retention active for at least one mailbox, each active administrator receives one mandatory notification and one email per incident transition. Email waits in the queue while SMTP is disabled. Delivery requires SMTP and the coordinator. Recovery rearms the alert.

### Rules and Android

The green shield identifies a recognized PEC envelope and the red shield indicates ordinary email. The colour describes the message type and does not attest signature validity. Anomalous or insufficient evidence retains a text label.

“Sender (full field)” compares the full envelope From header. “Sender email address” extracts the original address for recognized PEC. Enter only the email address with “Equals”. Preview before applying to historical mail.

In Android push gateway enter the HTTPS origin without a path, Firebase project ID, app ID and restricted public client API key. Never enter service credentials. Save and check readiness. Saved settings override environment defaults even when disabled. Compatible apps discover settings after authentication and gateway identity checks. Changes require device registration again. Delivery needs a separate gateway, a compatible signed app and the coordinator.
