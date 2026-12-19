# Notifiche, SMTP e Graph

**XtraPEC 1.0.0:** le notifiche push native Android sono indisponibili. Non installare né configurare un gateway; non viene effettuata alcuna richiesta al relay centrale. La configurazione opzionale self-hosted è pianificata per la 1.1.0. Web Push del browser, notifiche interne, email e passkey non dipendono da questo canale. I riferimenti al contract 2 e alle candidate 0.8.3 qui sotto sono storici, non istruzioni di attivazione per la 1.0.0.

## Configurare le notifiche di sistema

In Amministrazione abilita il canale desiderato, non confonderlo con SMTP della casella PEC. Configura mittente autorizzato, provider, TLS, server/porta e credenziali o tenant/client/secret secondo l'integrazione effettivamente disponibile. Con Microsoft 365 usa un'app dedicata, permessi minimi e autorizzazione al mittente; non assegnare permessi globali senza limitare le mailbox accessibili. Verifica scadenza secret/certificato e ruota con procedura approvata. Esegui un invio di test a un destinatario controllato, controllando coda, log e consegna. Salva soltanto dopo verifica. Non usare account SMTP PEC per avvisi generici.

## Preferenze e push

L'utente abilita/disabilita le categorie consentite e le notifiche per casella. Le impostazioni globali prevalgono. Per Web Push occorrono HTTPS, supporto browser e consenso del dispositivo; abilita nel profilo e prova la notifica a browser aperto/chiuso secondo piattaforma. I messaggi controllati generano avvisi soltanto per assegnatari autorizzati; gli errori casella devono restare limitati ai soggetti autorizzati. Rimuovere una notifica non elimina PEC, audit o lavoro accodato. Per problemi, controlla preferenze, worker, canale, autorizzazioni, browser e coda prima di reinviare.


## Email di sistema
In Amministrazione configurare provider email: SMTP con TLS/STARTTLS, Exchange relay autorizzato o Microsoft Graph con tenant/client ID, secret e casella mittente. Graph usa client credentials e invio applicativo: limitare la app alla sola casella con Exchange Application RBAC, verificare assenza di grants tenant-wide. HTTP 202 non prova recapito. Testare verso indirizzo di prova. Non confondere email di sistema con SMTP PEC. Il recupero account usa canale sicurezza indipendente.

## Push e in-app
Abilitare Web Push con contatto amministrativo; chiave VAPID protetta. Su browser HTTPS consentire notifiche e registrare dispositivo in Preferenze. Supporto dipende da browser/OS; sessioni e revoche possono richiedere nuova registrazione. Matrice per casella: Email e Notifiche per nuove PEC, assegnazioni, errori sync, quota. Notifiche unisce in-app/push con consenso browser separato. Disabilitazione globale può azzerare le preferenze figlie. Errori/quota email solo admin/manager autorizzati. Avvisi tecnici generici, non esporre oggetto o mittente su lock screen. Monitorare coda e provider, non promettere delivery.

## Logging esterno e aggiornamenti
Syslog opzionale con trasporto TLS e CA read-only quando previsto. Limitare accesso ai log e configurare retention esplicita; i log esterni non sono backup dell'archivio PEC. Host storage collector opzionale con snapshot limitato, senza montare Docker socket nell'app; verificare permessi. Il controllo aggiornamenti non equivale a installazione: seguire [upgrade](upgrade.md).


## Notifiche email: SMTP, Exchange e Microsoft Graph
In Amministrazione aprire la configurazione delle email di sistema. La scelta SMTP conserva il comportamento precedente; Exchange usa relay SMTP TLS/STARTTLS autorizzato sul server Exchange (non EWS e non autenticazione Basic di Exchange Online). Per Microsoft 365 scegliere Graph: tenant ID e client ID Entra, client secret e casella mittente. Configurare un'applicazione dedicata con permesso di invio applicativo strettamente limitato alla sola casella mittente, verificare con l'amministratore Microsoft 365 il modello di autorizzazione Exchange Application RBAC e l'assenza di concessioni tenant-wide non necessarie. Il secret è cifrato, mai restituito. Il servizio usa client credentials HTTPS e `POST /v1.0/users/{sender}/sendMail`; HTTP 202 indica accettazione della richiesta, non consegna. Eseguire Test invio a un indirizzo di prova. Non cambia SMTP delle caselle PEC, non abilita invii PEC tramite Graph. Riferimenti Microsoft: https://learn.microsoft.com/graph/api/user-sendmail e https://learn.microsoft.com/exchange/permissions-exo/application-rbac. Tenant/provider reali non ancora collaudati.

## Web Push
L'admin abilita Web Push con un contatto email; viene generata e cifrata la chiave privata VAPID. L'operatore deve dare consenso dal browser in Preferenze > Notifiche e registrare il dispositivo. Servono HTTPS, service worker attivo e browser/OS compatibili. Le iscrizioni sono legate alla sessione; dopo scadenza/logout può essere necessario riattivare. Massimo cinque dispositivi per utente, disattivazione centrale revoca le iscrizioni. Endpoint HTTPS esattamente FCM, Mozilla e Apple; redirect vietati. Payload push generico con sola lingua: nessun mittente, oggetto, casella o ID. Categorie abilitate: nuove PEC, assegnazioni, errori di sincronizzazione e quota; gli amministratori autorizzati possono ricevere anche avvisi di piattaforma. La coda separata ricontrolla sessione, policy MFA, ACL e assegnazione prima di inviare; scadenza job 5 minuti e TTL provider 60 s, esito incerto senza retry. Il service worker non memorizza messaggi o invii offline. Notifiche reali Chrome/Firefox/Safari e iOS/Android da verificare.

## Riferimenti operativi

[SMTP, Exchange e Microsoft Graph](system-mail.md) · [Notifiche Web Push e permessi browser](push-settings.md) · [Preferenze utente e notifiche per casella](preferences-reference.md)

## Separare evento, autorizzazione e canale

Prima prova che l'evento sia generato per un destinatario autorizzato: per una PEC controllata verifica assegnazioni e grant, per errore sync/quota i diritti effettivi. Poi controlla configurazione globale del canale, preferenze utente, singola casella e consenso browser. Se l'avviso appare in-app ma non email, il problema è nel percorso email (provider, coda, impostazioni) e non necessariamente nella sync PEC; se manca push, verifica sottoscrizione e origin. Usa un account test e un solo evento per prova, non disattivare la sicurezza o inviare PEC ripetute. Documenta il risultato e le preferenze salvate. Il pannello operatore e la gestione dei dispositivi sono descritti nel [manuale notifiche](operator-notifications.md).


## Android 0.8.3

Il canale nativo 0.8.3 è separato da Web Push/VAPID, senza interruttore globale di istanza; rispetta preferenze utente, ACL e consenso Android. Nuove PEC, assegnazioni, errori sync e quote accodati in PG per dispositivo/sessione; recheck e TTL, nessun dato PEC al gateway. Recapito non operativo finché gateway e APK contract 2 non sono verificati. Vedi [note 0.8.3](release-notes.md).


## Review pre-stable: invio push

Hardening push pre-stable: Web Push e Android condividono la policy della sessione corrente (inclusi cambio password, policy Ricordami, impersonificazione e ritiro utente). Web Push acquisisce un job limitato alla volta con lock PostgreSQL e ricontrolla autorizzazioni, visibilità e scadenza dopo il commit del claim, rilasciando la transazione prima dell'invio. Un segnale generico già in volo non può essere richiamato. Risposte gateway malformate o interrotte sono trattate come non disponibili/incerte, senza retry. Restano necessari i test con provider reali.


## Review pre-stable concorrenza

Ulteriore review pre-stable della concorrenza: registrazioni Web Push serializzate rispetto alla configurazione centrale e alle altre registrazioni; la sostituzione del binding sessione/chiavi scarta i job pendenti/in tentativo precedenti. LDAP riconcilia soltanto uno snapshot di configurazione e sync ancora corrente sotto lock di riga; una sync più recente o modifica della configurazione invalida i risultati remoti obsoleti. Un errore SMTP o database dopo il commit del tentativo restituisce l'identificatore persistito e un esito incerto, senza reinvio automatico; le evidenze confermate sono conservate, lo stato viene persistito quando il database è disponibile.


### Testo delle notifiche di nuova PEC

Le email di nuova PEC usano l'indirizzo del mittente e l'oggetto (preferendo gli header dell'originale PEC incorporato, se disponibile): **Xtrapec - Nuova PEC da mittente@pec.it** e **Ciao, hai ricevuto una nuova PEC da mittente@pec.it avente per oggetto "Oggetto PEC"**. La lingua segue la preferenza attuale del destinatario. Se l'originale non è leggibile si utilizzano gli header di trasporto già archiviati; mittente o oggetto assenti hanno un testo esplicito, i caratteri di controllo sono rimossi e le lunghezze limitate. Il testo viene composto al momento dell'invio, dopo la verifica di ACL, indirizzo e preferenze email; non include il corpo o allegati della PEC. Disabilitare le email di nuova PEC nelle preferenze per evitare la trasmissione di questi metadati. I messaggi già consegnati non sono richiamabili.

Il segnale Firebase contract 2 rimane generico. Il nuovo endpoint autenticato `GET /api/v1/mobile/notification-previews` restituisce `{"items":[{"id":"…","title":"…","body":"…"}]}` (massimo 10 eventi nuova PEC recenti, non letti, relativi esclusivamente al dispositivo della sessione corrente e ancora autorizzati; finestra di cinque minuti, job attempting/accepted). Risposta `Cache-Control: private, no-store`; nessuna chiamata al gateway, nessun invio o marcatura lettura. Una sessione/dispositivo non autorizzato non ottiene metadati; per un dispositivo assente/scaduto o nessun evento idoneo l'elenco è vuoto. Il client deve deduplicare per id, mantenere la visibilità segreta sul lock screen e usare il testo generico quando non può recuperare la preview in modo sicuro. La beta.12 non usa ancora il nuovo endpoint: allineamento e collaudo Android/FCM reali pendenti. Nessuna modifica al contratto del gateway, allo schema 037 o alle preferenze esistenti. Per tornare al testo email generico ripristinare il codice precedente secondo la procedura di rollback della candidata; nessuna migrazione dati richiesta.

Quando il servizio email di piattaforma è disabilitato, non vengono accodate nuove email. Alla disattivazione o riattivazione di un servizio disabilitato, le email pendenti obsolete vengono soppresse senza reinvio. Le notifiche in-app e push del browser rimangono indipendenti.
