# Accesso e sicurezza personale

Destinatari: tutti gli utenti. Prerequisiti: URL HTTPS comunicato dall'amministratore, account attivo, secondo fattore se richiesto e dispositivo fidato. Non è necessario conoscere la password della casella PEC.

## Primo accesso

1. Apri il dominio dell'installazione dal browser. Controlla nome host e certificato; non procedere attraverso un avviso di certificato non valido.
2. Inserisci username e password del tuo account, non quelli del provider PEC. Per LDAP usa l'identificatore configurato dall'organizzazione. Le password LDAP appartengono alla directory e non si cambiano dall'account locale.
3. Se viene richiesto un secondo fattore, completa la verifica con il tuo codice TOTP corrente o passkey. Se occorre registrare un fattore, segui la schermata di configurazione. Non inviare QR, segreto, screenshot o codice a chi chiede assistenza.
4. Se l'amministratore ha impostato una password temporanea, dopo il controllo MFA la schermata di cambio è obbligatoria. Scegli una password diversa da quella temporanea e conforme ai requisiti mostrati. Finché non completi il cambio non puoi usare il workspace né le API delle PEC. Se non riesci a rispettare la policy, contatta l'amministratore senza comunicargli la password scelta.
5. In Preferenze scegli lingua e tema; apri Panoramica. Se non trovi una casella, chiedi la verifica dei grant, non provare con un altro account.

## Protezione dell'account

In **Sicurezza** consulta le sezioni Protezione account, autenticazione a più fattori e sessioni attive. Per una password locale, usa il cambio password se disponibile e inserisci il valore corrente richiesto. Con un gestore di password puoi generare un valore unico che soddisfi la policy. Se la policy richiede un fattore specifico, non rimuovere l'ultimo fattore necessario; la decisione finale è server-side. Il proprietario/amministratore deve sempre usare almeno un fattore forte; le altre identità possono avere policy globali, individuali e di gruppo.

### Registrare TOTP

Apri la sezione dei fattori, avvia la registrazione e acquisisci il QR con l'app autenticatore del tuo dispositivo. Inserisci un codice generato dall'app per completare la registrazione. Un QR acquisito senza conferma non equivale a un fattore attivo. Verifica l'orario del dispositivo se i codici non vengono accettati; non tentare molti codici consecutivi. Conserva eventuali elementi di recupero soltanto in un archivio personale sicuro, se previsti dal flusso effettivo.

### Registrare e usare una passkey

Usa il vero URL HTTPS sul quale è configurato WebAuthn. Avvia la creazione dalla sezione di sicurezza e segui il dialog del browser/OS per il dispositivo o la chiave di sicurezza. L'identificazione locale (PIN o biometria, se prevista dal dispositivo) è gestita dal browser, non dal campo password XtraPEC. Dopo la conferma verifica che il fattore sia registrato. Non confondere una passkey del sito demo simulata con una credenziale WebAuthn reale. Se cambi dominio o dispositivo potresti dover usare un altro fattore autorizzato; non ignorare i controlli del browser.

## Sessioni e dispositivi

In Sicurezza > Sessioni attive identifica browser dichiarato, indirizzo IP osservato, accesso, scadenza e sessione corrente. L'IP può rappresentare il proxy: un IP identico non dimostra da solo che si tratti dello stesso dispositivo. Termina una sessione non riconosciuta o tutte le altre, se l'azione è disponibile; il server revoca l'accesso alla richiesta successiva. Avvisa l'amministratore se sospetti compromissione e cambia la password locale secondo procedura. Non attivare Ricordami su PC pubblici: estende la sessione secondo la policy, non memorizza la password e non elimina MFA. Al termine usa Esci, non soltanto chiudere la scheda.

## Problemi di accesso

| Sintomo | Verifica operativa |
|---|---|
| Credenziali rifiutate | Nome account, dominio, tastiera, stato dell'identità; per LDAP rivolgersi al gestore della directory. |
| Codice TOTP errato | Ora automatica del dispositivo, account corretto, codice non scaduto; interrompere tentativi ripetuti. |
| Passkey non disponibile | Origin HTTPS originale, browser e dispositivo supportati, altro fattore consentito. |
| Cambio password richiesto | Completare la procedura prima di aprire le PEC; la password temporanea non è riutilizzabile come nuova. |
| Recupero password | Usare solo il flusso ufficiale se configurato, oppure contattare l'amministratore; la risposta generica non prova che l'email di recupero sia arrivata. |
| Sessione scaduta durante un lavoro | Autenticarsi nuovamente; verificare la bozza e l'esito in Inviate prima di ripetere azioni. |

Per vincoli amministrativi vedi [MFA e recupero](auth.md), [policy password](password-policy.md) e [sessioni](session-policy.md).
