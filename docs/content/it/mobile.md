# Mobile, PWA e preferenze

**XtraPEC 1.0.0:** le notifiche push native Android sono indisponibili. Non installare né configurare un gateway; non viene effettuata alcuna richiesta al relay centrale. La configurazione opzionale self-hosted è pianificata per la 1.1.0. Web Push del browser, notifiche interne, email e passkey non dipendono da questo canale. I riferimenti al contract 2 e alle candidate 0.8.3 qui sotto sono storici, non istruzioni di attivazione per la 1.0.0.

## Usare da smartphone e tablet

Apri l'origin HTTPS nel browser e accedi normalmente. Se il browser consente l'installazione PWA, usa la funzione installa/aggiungi alla Home; non scaricare APK di terze parti. PWA non significa che l'intero archivio PEC è disponibile offline. Dopo aggiornamenti, riapri l'app se il frontend risulta obsoleto; non cancellare dati locali prima di assicurarti di non perdere bozze. In Preferenze scegli lingua, tema, notifiche e le impostazioni personali consentite. Consenti push solo su un dispositivo fidato, verifica notifiche disabilitate o revocate e blocca lo schermo. Su dispositivi condivisi non usare Ricordami e termina la sessione.

## Approfondimento


Le liste diventano schede a larghezza schermo fino a 768 CSS px: mittente, oggetto, stato, data, etichette e azioni rimangono nello stesso record. Le tabelle amministrative, audit, rubrica, bozze e campagne seguono la stessa struttura. Nessuna variazione di permessi o dati. Su desktop restano tabelle. In Arrivo e Inviate ricerca, aggiornamento e Nuova PEC restano visibili; aprire **Filtri** per casella, stato, data, etichette, ricevute e **Filtri avanzati**. I filtri mantengono i propri valori e la paginazione continua sul server. Il pannello avanzato ha un distacco di 16 px dai filtri standard. Altri moduli adottano la stessa disclosure. I form lunghi di creazione sono richiudibili.

## Installazione come app

Usare il sito HTTPS in un browser compatibile. Android: aprire il menu di Chrome, selezionare Installa app o Aggiungi alla schermata Home; iOS: Safari, Condividi, Aggiungi alla schermata Home. I nomi delle voci dipendono dal browser. Logo ufficiale XtraPEC; il logo sidebar personalizzato non cambia l'icona installata. Non si tratta di un archivio offline: il service worker gestisce solo navigazioni `/`, sempre dalla rete, e mostra una pagina offline senza dati personali. API, allegati e operazioni SMTP non sono memorizzati o accodati.

Il viewport touch richiede scala fissa senza opzione zoom applicativa; browser/OS possono ignorare il vincolo. Zoom desktop disponibile.


## Uso in mobilità: verifica pratica

1. Accedi dall'URL HTTPS ufficiale con il tuo account. Apri il menu e raggiungi In arrivo. Scegli una casella e un filtro breve; apri la PEC dalla scheda, non dalla checkbox. La tabella adattata conserva le informazioni del record e il menu Azioni.
2. In una lista lunga usa Filtri e paginazione, non fare scroll aspettandoti che tutte le pagine siano già scaricate. Prima di applicare azioni massive ricontrolla il numero selezionato e la pagina. Le azioni di risposta, invio e download rispettano gli stessi diritti del desktop.
3. Per scrivere un messaggio con allegati, controlla che i file scelti dal gestore del dispositivo siano quelli corretti; se la rete è instabile salva bozza e controlla in Bozze che il file risulti incluso. Non lasciare il composer aperto per ore se un collega deve rispondere: il browser mobile può sospendere i timer di rinnovo lease.
4. Per usare PWA, installa solo dall'origin ufficiale e usa il collegamento creato dal browser/OS. Quando la rete è assente, il service worker non mette PEC o invii in coda offline. Non ripetere un invio dopo ripristino rete prima di verificare Inviate.
5. Su telefono aziendale blocca lo schermo, usa il fattore autorizzato e scegli la visibilità delle notifiche in base alla riservatezza. Su telefono condiviso termina la sessione, non abilitare Ricordami e verifica i download residui secondo policy. Revoca il dispositivo perso da un altro accesso autorizzato o tramite amministratore.

## Distinguere problemi browser, rete e applicazione

Se una pagina sembra obsoleta dopo un aggiornamento, verifica versione e riapri il portale dopo aver salvato le bozze. Un service worker non costituisce un archivio locale: non cercare di recuperare PEC dal suo cache. Se mancano opzioni di installazione, può dipendere dal supporto browser/OS; puoi continuare dal normale browser. Se mancano push, controlla l'autorizzazione sito e [notifiche](operator-notifications.md). Se un download non arriva, controlla il gestore download e i limiti; non disabilitare le protezioni del browser. In caso di timeout invio vale la stessa procedura di [riconciliazione](receipts.md) del desktop.

## Riservatezza delle notifiche push

La notifica di sistema mostra solo XtraPEC e un avviso generico, in italiano o inglese. Non contiene mittente, oggetto, casella o identificatore del messaggio; un payload assente o non valido usa il testo italiano. Apri XtraPEC e accedi per consultare i dettagli secondo i tuoi permessi.


## Android 0.8.3

Il backend 0.8.3 prepara contract 2: nuovo APK con associazione al gateway ufficiale mediante App Check e prova possesso del token, consenso esplicito, grant opaco e binding. La 0.9.1 contract 1 non è compatibile. Nessuna configurazione Firebase per chi installa; la chiave privata resta al manutentore. Il servizio non è ancora operativo. Vedi [note 0.8.3](release-notes.md).


## Gateway push 0.1.0

Servizio centrale candidato implementato nel repository server, separato dalle istanze. Contratto 2 con App Check monouso, challenge FCM, grant vincolato, rate limit e segreto solo al manutentore. Non ancora operativo; vedere [Gateway push](push-gateway.md) per configurazione, sicurezza e test.

## Passkey native Android (candidata 0.8.3)

Per l'amministratore dell'istanza: associazione facoltativa, disabilitata per default, senza nuovi permessi GUI. In un laboratorio isolato con HTTPS valido, impostare nell'ambiente Compose/Portainer:

```dotenv
COOKIE_SECURE=true
APP_WEBAUTHN_RP_ID=pec.example.invalid
APP_WEBAUTHN_ORIGIN=https://pec.example.invalid
APP_ANDROID_PASSKEY_PACKAGE=it.xtrapec.android.test
APP_ANDROID_PASSKEY_CERT_SHA256=
```

Sostituire il dominio di esempio con il proprio DNS e compilare l'ultima variabile con l'impronta SHA-256 pubblica del certificato che firma effettivamente l'APK (verificare con `apksigner verify --print-certs`). Per l'app ufficiale usare `it.xtrapec.android` e l'impronta della firma di distribuzione, inclusa Play App Signing se applicabile; non quella di upload o TLS. Una sola coppia package/certificato per istanza. Non condividere la chiave di firma con altri prodotti: l'origin Android WebAuthn identifica il certificato, non attesta separatamente il package. Non usare il package di test in produzione.

L'origin deve essere esattamente `https://<RP ID>`, porta standard 443 implicita, dominio DNS, senza path o sottodominio diverso. I valori vuoti o non validi, cookie non Secure o origin incompatibile disabilitano solo Android; la configurazione browser resta invariata. Dopo il normale preflight, backup e approvazione della release, ricreare l'API con le variabili aggiornate; non modificare l'RP ID delle passkey esistenti. Il proxy deve inoltrare `/.well-known/assetlinks.json` senza redirect, login o fallback HTML, con Host originale. Verificare HTTPS, risposta 200 JSON, `Cache-Control: no-store`, relazione `delegate_permission/common.get_login_creds`, package e fingerprint; `GET /api/v1/mobile/capabilities` deve riportare `passkey:true` e la stessa identità. Con associazione disabilitata DAL restituisce 404 e capability false. Nessuna chiamata a Firebase durante la discovery.

Registrare o usare una passkey nell'app compatibile; password, policy MFA, verifica utente, CSRF, challenge monouso e contatore restano obbligatori secondo la procedura esistente. Provare anche browser, certificato errato, revoca e policy entrambi i fattori. In caso di problemi verificare firma effettiva, DNS/TLS e percorso DAL; non disabilitare MFA o TLS. Per disabilitare Android svuotare entrambe le variabili e ricreare l'API con il normale preflight. Le credenziali non vengono cancellate; predisporre prima un fattore alternativo consentito o un browser compatibile. Le sessioni già emesse seguono la normale revoca. Non è un login senza password né uno sblocco biometrico locale. Il protocollo push 2 è separato: il vecchio client token-only rimane incompatibile e push=false in discovery. La candidata non è ancora approvata; servono test Android fisici, proxy HTTPS e review indipendente.


### Testo delle notifiche di nuova PEC

Le email di nuova PEC usano l'indirizzo del mittente e l'oggetto (preferendo gli header dell'originale PEC incorporato, se disponibile): **Xtrapec - Nuova PEC da mittente@pec.it** e **Ciao, hai ricevuto una nuova PEC da mittente@pec.it avente per oggetto "Oggetto PEC"**. La lingua segue la preferenza attuale del destinatario. Se l'originale non è leggibile si utilizzano gli header di trasporto già archiviati; mittente o oggetto assenti hanno un testo esplicito, i caratteri di controllo sono rimossi e le lunghezze limitate. Il testo viene composto al momento dell'invio, dopo la verifica di ACL, indirizzo e preferenze email; non include il corpo o allegati della PEC. Disabilitare le email di nuova PEC nelle preferenze per evitare la trasmissione di questi metadati. I messaggi già consegnati non sono richiamabili.

Il segnale Firebase contract 2 rimane generico. Il nuovo endpoint autenticato `GET /api/v1/mobile/notification-previews` restituisce `{"items":[{"id":"…","title":"…","body":"…"}]}` (massimo 10 eventi nuova PEC recenti, non letti, relativi esclusivamente al dispositivo della sessione corrente e ancora autorizzati; finestra di cinque minuti, job attempting/accepted). Risposta `Cache-Control: private, no-store`; nessuna chiamata al gateway, nessun invio o marcatura lettura. Una sessione/dispositivo non autorizzato non ottiene metadati; per un dispositivo assente/scaduto o nessun evento idoneo l'elenco è vuoto. Il client deve deduplicare per id, mantenere la visibilità segreta sul lock screen e usare il testo generico quando non può recuperare la preview in modo sicuro. La beta.12 non usa ancora il nuovo endpoint: allineamento e collaudo Android/FCM reali pendenti. Nessuna modifica al contratto del gateway, allo schema 037 o alle preferenze esistenti. Per tornare al testo email generico ripristinare il codice precedente secondo la procedura di rollback della candidata; nessuna migrazione dati richiesta.
