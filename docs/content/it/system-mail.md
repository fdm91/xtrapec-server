# SMTP, Exchange e Microsoft Graph

Percorso: Amministrazione → SMTP e notifiche. Solo admin. Questo canale invia email di sistema (notifiche, recupero), non la PEC delle caselle. Non riutilizzare mittenti o password PEC se non esplicitamente autorizzati.

## Scegli il trasporto

| Provider | Campi necessari | Verifica prima di salvare |
|---|---|---|
| SMTP | host, porta, sicurezza, username/password se autenticato, from | TLS valido, mittente autorizzato |
| Exchange | host, porta, sicurezza, credenziali secondo relay | Relay non aperto, ACL e mittente |
| Graph | tenant ID, client ID, client secret, from | App Entra con permesso applicativo Mail.Send, consenso admin e restrizione mailbox lato tenant |
| EXO OAuth | tenant ID, client ID, client secret, from; parametri SMTP secondo implementazione | Verificare accesso SMTP OAuth applicativo e mailbox autorizzata |

I requisiti Microsoft dipendono dalla configurazione tenant; consultare [Graph sendMail](https://learn.microsoft.com/graph/api/user-sendmail) e [OAuth SMTP](https://learn.microsoft.com/exchange/client-developer/legacy-protocols/how-to-authenticate-an-imap-pop-smtp-application-by-using-oauth). Non concedere accesso a tutte le mailbox senza valutazione. Non presentare credenziali app come password utente. Il backend distingue provider `smtp`, `exchange`, `graph`, `exo_oauth`. La disponibilità nel tenant non è garantita dalla presenza del selettore.

## Esempio SMTP autorizzato

- Host `smtp.example.invalid`, porta `587`, sicurezza STARTTLS; usare host/porta reali dal provider.
- Username `notifications@example.invalid`, password generata dal servizio (non qui); mittente `notifications@example.invalid`.
- Attiva servizio, abilita solo eventi necessari (nuova PEC, errori sync, quote). Soglia quota es. 90%. Salva, poi usa Test email su indirizzo amministrativo controllato. Non ripetere test in caso di esito incerto; controlla provider, coda e audit.

## Esempio Microsoft 365

1. In Entra registrare applicazione dedicata; registrare tenant/client UUID, definire credenziale e scadenza, concedere solo permesso strettamente necessario e limitare accesso alla mailbox di sistema con controllo appropriato del tenant. Verificare che il mittente esista e sia utilizzabile. Non esporre secret o token.
2. Scegli Graph se il tenant autorizza Graph sendMail; per SMTP OAuth scegliere il provider specifico solo dopo aver verificato autorizzazione, service principal e mailbox. Inserire tenant/client/secret e mittente. Non aggiungere username/password arbitrari al flusso Graph.
3. Salva e Test email una volta; verifica evento nel provider e messaggio ricevuto. Se 401/403, verificare tenant, scadenza/permessi/consenso e restrizione; non allargare permessi alla cieca. HTTP 202 di Graph non garantisce recapito.

## Preferenze, errori e rotazione

Toggle globali abilitano classi di eventi, preferenze per utente/casella e ACL restringono destinatari. Errori quota e sync non devono essere notificati a estranei. Il worker processa la coda, non il browser. Stato unknown = esito incerto: non rimettere pending, riconcilia col provider. Per ruotare secret prepara nuova credenziale, salva e verifica singolo test, poi revoca vecchia quando sicuro. Password/secret omessi su update conservano i precedenti secondo API; stringa vuota non è un reset. Email di sistema non prova invio PEC e non sostituisce MFA obbligatoria.

## Parametri — MailSettingsIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `provider` | `Literal['smtp', 'exchange', 'graph', 'exo_oauth']` | `'smtp'` | — | Tipo provider email di sistema: smtp/exchange/graph/exo_oauth. |
| `graph_tenant` | `str` | `''` | `max_length=36` | UUID tenant Entra autorizzato per Graph/EXO OAuth. |
| `graph_client` | `str` | `''` | `max_length=36` | UUID applicazione registrata nel tenant. |
| `graph_secret` | `str \| None` | `None` | `max_length=500` | Client secret applicazione; conservare e ruotare protetto; non restituire. |
| `host` | `str` | `''` | `max_length=253` | Hostname del servizio remoto, verificare DNS, percorso rete e certificato. |
| `port` | `int` | `465` | `ge=1, le=65535` | Porta TCP servizio; adattare al trasporto e configurazione reale. |
| `security` | `str` | `'ssl'` | `pattern='^(ssl\|starttls)$'` | TLS implicito ssl o STARTTLS; configurare porta reale. |
| `username` | `str` | `''` | `max_length=254` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `password` | `str \| None` | `None` | `max_length=500` | Credenziale segreta; nuova configurazione richiede un valore valido. Non registrarla o esportarla. |
| `from_address` | `str` | `''` | `max_length=254` | Mittente di sistema autorizzato dal provider; non indirizzo PEC mittente di un operatore. |
| `send_new_mail` | `bool` | `False` | — | Attiva invio email per evento nuova PEC, subordinato alle preferenze/ACL. |
| `send_sync_errors` | `bool` | `False` | — | Attiva email errori sync per destinatari autorizzati. |
| `send_quota_alerts` | `bool` | `False` | — | Attiva email quota a soglia configurata per utenti autorizzati. |
| `quota_threshold_percent` | `int` | `90` | `ge=50, le=99` | Percentuale soglia quota da 50 a 99; non indica spazio host. |

## Scegliere e verificare il trasporto di sistema

La posta di sistema serve notifiche, recupero e avvisi: non è la trasmissione certificata della singola casella. Per SMTP usa account dedicato, hostname/porta del servizio, modalità TLS corretta, username/password o credenziale prevista; per Exchange/Graph usa la configurazione di autenticazione della variante effettivamente disponibile. In Graph prepara tenant, applicazione e permessi di invio limitati al mittente autorizzato, verifica il consenso e il percorso token; non assegnare accesso globale non necessario. Conserva credenziali e segreti solo nel sistema protetto. Configura From coerente con autorizzazioni provider, indirizzo di prova sotto controllo e categorie notifica inizialmente limitate. Salva e invia una singola email di test; controlla recapito effettivo e log sanitizzato. Una risposta positiva del test non prova che recupero password, policy di notifica e ACL funzionino: esegui scenari distinti su utenti sintetici. Se outbox system-mail contiene unknown, non riclassificare come delivered e non reimmettere pending; indaga classe errore e provider. Il cambio provider può richiedere verifica delle code già preparate e dei permessi del mittente.
