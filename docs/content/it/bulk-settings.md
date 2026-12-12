# Configurazione invii massivi

Percorso: Amministrazione → Invii massivi. Solo aziendale, admin. L'abilitazione globale non concede permessi: ogni utente deve avere can_send e can_bulk_send sulla casella. Nessuno dei tre preset abilita bulk di default. Impostazione intervallo minimo 10–3600 secondi, default 30.

1. Prima verifica limiti orari/giornalieri, quote e policy del provider PEC; imposta intervallo conservativo (es. 60 s) se compatibile. Non usare campagne per saturare provider. Una PEC distinta per destinatario; l'operatore controlla anteprima, errori e numero destinatari.
2. Abilita, salva, assegna diritto esplicito solo a account test; apri campagne con CSV sintetico di due righe e nessun dato reale. Verifica anteprima e creazione bozza, poi invio controllato soltanto se autorizzato. Controlla inviate, ricevute e report. Non confondere creazione con invio effettivo.
3. Se stato sending/unknown, non cancellare o ricreare la campagna per ritentare. Ferma nuovi avvii, verifica ricevute/provider e riconcilia destinatario per destinatario. Disabilitare future campagne non annulla PEC già inviate. Vedi [manuale campagne](campaigns.md).

## Parametri — BulkConfigIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `min_interval_seconds` | `int` | `30` | `ge=10, le=3600` | Intervallo minimo invii in secondi; adeguare ai limiti provider. |

## Calcolare un profilo di invio e verificare la coda

L'intervallo è un minimo tra PEC, non una garanzia di throughput. Con 60 s e 100 destinatari la sola distanza fra primo e ultimo tentativo è almeno 99 minuti se l'elaborazione è sequenziale e il throttle applicabile; SMTP, ritardi worker, sospensione e limiti provider possono aumentarla. Non usare questa stima per promettere una consegna entro una scadenza. Concorda volume, fascia oraria, quote e politiche provider; lascia disabilitato fino a test. Imposta 60 s come esempio da adattare, salva e verifica con due righe autorizzate. Prova che un utente con invio ma senza diritto bulk non possa avviare e che revoca blocchi nuovi tentativi. Per emergenza sospendi o disabilita nuove elaborazioni attraverso flussi supportati e riconcilia gli in-flight; non cancellare code o modificare stato DB. Vedi [tutorial campagna](campaigns.md).
