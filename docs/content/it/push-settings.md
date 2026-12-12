# Notifiche Web Push e permessi browser

Percorso: Amministrazione → Notifiche Web Push. Prerequisiti: HTTPS stabile, browser compatibile con Service Worker/Push API, egress autorizzato dal worker, consenso utente e ACL. Contatto VAPID = email operativa, non indirizzo destinatario PEC.

1. Imposta contatto valido e abilita. Il server genera chiavi VAPID quando mancanti. Non esportare chiave privata o subscription. Salva; la configurazione server non concede automaticamente il permesso browser.
2. Da account di prova apri Preferenze → Notifiche, abilita eventi/canali consentiti, poi consenti notifiche nel browser. Se permission negata, l'utente deve correggere il permesso sito nelle impostazioni browser; non forzarlo.
3. Sincronizza una PEC sintetica e verifica notifica soltanto ad account autorizzato. Revoca permesso o sottoscrizione e verifica assenza push. Disabilitare globalmente rimuove le sottoscrizioni server: gli utenti dovranno registrarle di nuovo se riabilitato. Non confondere con email o stato lettura.

Le notifiche dipendono da worker, browser, servizio push e OS; non sono un canale garantito di consegna PEC. Controlla code e log di sistema senza esportare endpoint/token. In caso di HTTPS/origin diverso, verificare registrazione e permessi della nuova origine. Vedi [preferenze](preferences-reference.md).

## Parametri — SettingsIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `contact` | `EmailStr` | `Obbligatorio` | — | Email contatto VAPID per Web Push; non è destinazione PEC. |

## Test del ciclo sottoscrizione e revoca

Con origin HTTPS definitivo e configurazione Web Push salvata, usa un browser di prova autorizzato. Abilita preferenze portale, categoria e casella, concedi permesso del sito e verifica la sottoscrizione. Genera una sola nuova PEC/assegnazione sintetica già autorizzata, controlla notifica in-app e push. Revoca il consenso dal browser e verifica che non arrivi push sul dispositivo, senza perdere accesso alla PEC; rivedi eventuale sottoscrizione residua tramite funzioni previste. Un avviso assente per casella non autorizzata è risultato corretto. Non inviare payload PEC completi su push e non condividere chiavi VAPID private. In caso di errore verifica origin/HTTPS, permesso OS, chiave effettiva e code worker. Il test del browser non prova SMTP di sistema.
