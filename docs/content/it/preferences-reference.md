# Preferenze utente e notifiche per casella

Percorso: Preferenze → Il tuo profilo / Notifiche / Email. Le preferenze cambiano l'esperienza personale, non concedono permessi. In modalità privata la sezione Caselle PEC → Preferenze personali della casella è disponibile secondo ruolo; nascondere dalla panoramica non ferma IMAP.

1. Imposta lingua e tema (sistema/chiaro/scuro); se tema imposto dall'amministratore, rispettare impostazione effettiva. Salva e riapri la pagina.
2. Per ogni evento (nuova PEC, assegnazione, errore sync, quota) seleziona canale consentito: in-app/Web Push, email secondo configurazione globale. Le impostazioni per casella si applicano al contesto selezionato; valore non impostato eredita la preferenza applicabile. Non tutti i campi API sono controlli GUI separati.
3. Verifica un evento sintetico in casella autorizzata e in una non autorizzata. Non concedere grant solo per ricevere notifica. Consenso browser separato; push e in-app hanno vincoli condivisi nella versione corrente. Per errori verifica prima toggle globali, accesso casella, worker, provider e permesso sito. Non ripetere invii incerti.

## Parametri — PreferencesIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `locale` | `Literal['it', 'en']` | `Obbligatorio` | — | Lingua personale IT/EN. |
| `theme` | `Literal['system', 'light', 'dark']` | `Obbligatorio` | — | Tema personale sistema/chiaro/scuro salvo imposizione admin. |

## Parametri — NotificationPrefsIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `notify_new_mail` | `bool` | `Obbligatorio` | — | Preferenza notifiche nuove PEC; soggetta a policy e ACL. |
| `notify_errors` | `bool` | `Obbligatorio` | — | Preferenza notifiche errori; soggetta a visibilità casella. |

## Parametri — EmailPrefsIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `new_mail` | `bool` | `Obbligatorio` | — | Notifica evento nuova PEC sul canale previsto. |
| `assigned` | `bool` | `Obbligatorio` | — | Notifica evento assegnazione sul canale previsto. |
| `sync_errors` | `bool` | `Obbligatorio` | — | Notifica errori sincronizzazione sul canale previsto. |
| `quota_alerts` | `bool` | `Obbligatorio` | — | Notifica soglia quota sul canale previsto. |

## Parametri — MailboxEmailPrefsIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `new_mail` | `bool \| None` | `None` | — | Notifica evento nuova PEC sul canale previsto. |
| `assigned` | `bool \| None` | `None` | — | Notifica evento assegnazione sul canale previsto. |
| `push_enabled` | `bool \| None` | `None` | — | Preferenza Web Push, richiede consenso browser e policy. |
| `in_app_enabled` | `bool \| None` | `None` | — | Preferenza in-app della casella; verificare vincoli di sincronizzazione con push. |
| `sync_errors` | `bool \| None` | `None` | — | Notifica errori sincronizzazione sul canale previsto. |
| `quota_alerts` | `bool \| None` | `None` | — | Notifica soglia quota sul canale previsto. |
| `notify_new_mail` | `bool \| None` | `None` | — | Preferenza notifiche nuove PEC; soggetta a policy e ACL. |
| `notify_assigned` | `bool \| None` | `None` | — | Preferenza evento assegnazione in-app/push per casella. |
| `notify_sync_errors` | `bool \| None` | `None` | — | Preferenza errori sync in-app/push per casella. |
| `notify_quota_alerts` | `bool \| None` | `None` | — | Preferenza quota in-app/push per casella. |

## Parametri — PrefIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `push_enabled` | `bool` | `Obbligatorio` | — | Preferenza Web Push, richiede consenso browser e policy. |

## Parametri — BoxPrefIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `dashboard_visible` | `bool \| None` | `None` | — | Mostra casella nella panoramica personale; non modifica ACL/sync. |
| `push_enabled` | `bool \| None` | `None` | — | Preferenza Web Push, richiede consenso browser e policy. |

## Esempio di configurazione personale

Obiettivo: ricevere un avviso nel portale per tutte le PEC assegnate, email solo sulla casella Ufficio e nessun push sul PC condiviso. Apri Preferenze, salva lingua e tema (rispetta eventuale tema imposto). Nella sezione Notifiche mantieni attivo il canale comune portale/Web Push e Nuove PEC/assegnazioni. Non concedere il consenso browser sul PC condiviso. Nella sezione Email abilita la categoria assegnazioni se disponibile e salva; nelle preferenze per casella abilitala per Ufficio e disabilitala sulle altre. Salva ogni card. Verifica una vera assegnazione di test autorizzata. Se cambi l'impostazione globale e la riabiliti successivamente, controlla le preferenze per casella: il valore precedente potrebbe non essere mantenuto. In Personal il flusso non comprende assegnazioni. Le preferenze non modificano il ruolo, non alterano la cifratura e non sospendono la sincronizzazione.

Per le operazioni giornaliere e la gestione del pannello vedi [centro notifiche](operator-notifications.md). Per recupero account e dispositivi vedi [accesso](operator-access.md).
