# Primo accesso e modalità

## Primo avvio sicuro

1. Apri il dominio HTTPS riservato. Accedi con l'email e la password bootstrap. Questi valori non sono un meccanismo di reset per un database già inizializzato.
2. Completa il fattore forte richiesto (TOTP o passkey). Conserva i meccanismi di recupero secondo la policy del titolare, senza screenshot o condivisione QR/segreti.
3. Scegli **Aziendale** o **Privato** nel wizard e conferma. La scelta è persistente, non un toggle. Non modificarla in SQL.
4. Imposta lingua e preferenze, verifica l'identità amministrativa e controlla HTTPS/sessioni prima di aggiungere PEC.
5. Configura una casella di test con worker fermo; configura i permessi e verifica con un account non admin in aziendale.
6. Avvia il worker solo dopo l'autorizzazione, osserva prima sincronizzazione e prova un invio controllato.

## Quale modalità usare

Privato è progettato per gestione personale; Aziendale abilita flussi multiutente, gruppi, permessi per casella e smistamento. La modalità privata è per una nuova installazione, non un metodo per convertire o semplificare il database aziendale. Usa stack, database, volumi e chiavi distinti quando mantieni entrambe le modalità. Vedi [utenti e ruoli](identity.md) e [collaudo](acceptance.md).

## Parametri — ModeIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mode` | `Literal['enterprise', 'private']` | `Obbligatorio` | — | enterprise o private: scelta iniziale permanente, owner con MFA e conferma. |
| `confirmed` | `bool` | `Obbligatorio` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |

## Parametri — BindIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID casella autorizzata; usare quello restituito dalla GUI/API. |

## Verifica dell'owner e della modalità

Prima di effettuare una scelta permanente, controlla che si tratti del database nuovo previsto e non di una copia di produzione. L'owner è globale anche in Personal: non usare questa modalità se l'organizzazione necessita LDAP, gruppi, gestione condivisa e separazione dei ruoli aziendali. Registra il fattore forte e verifica un accesso amministrativo indipendente in una seconda sessione fidata. Seleziona la modalità una sola volta; non azzerare il DB per correggere una scelta errata. Dopo il primo accesso verifica in Caselle PEC il perimetro previsto, poi configura un'unica casella di prova senza worker. Salva il Compose/env e la chiave in archivi protetti e rimuovi credenziali bootstrap dal futuro deployment quando l'owner è verificato. Rimuovere bootstrap non cambia la password effettiva già impostata. Vedi [sequenza amministrativa](admin-sequence.md) e [accesso operatore](operator-access.md).
