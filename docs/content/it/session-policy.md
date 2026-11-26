# Durata sessioni e Ricordami

Percorso: Amministrazione → Durata delle sessioni. Solo admin. Durata ordinaria assoluta, in minuti, non timeout di inattività. Default backend prima di policy 8 ore (480 minuti). Una sessione ricordata può durare 30 giorni: valutare rischio dispositivi condivisi.

1. Configura Durata sessione secondo policy (esempio 480). Disabilita Ricordami su postazioni condivise; se lo abiliti, non preselezionarlo automaticamente senza valutazione.
2. Salva. Il nuovo TTL ordinario è prospettico: non assume revoca immediata di tutte le sessioni già aperte. Disattivare Ricordami revoca sessioni ricordate esistenti. In Sicurezza → Sessioni attive l'utente verifica dispositivi e revoca sessioni non riconosciute.
3. Apri sessione nuova in profilo separato, verifica opzione Ricordami coerente, scadenza e revoca su account test. Non alterare timestamp DB. MFA resta richiesta secondo policy e le azioni admin sensibili richiedono prova fresca indipendentemente dal TTL.

## Parametri — SessionPolicyIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `duration_minutes` | `int` | `Obbligatorio` | `ge=1, le=MAX_MINUTES, strict=True` | Scadenza assoluta sessioni ordinarie in minuti (1–43200); default da SESSION_HOURS prima di salvataggio. |
| `remember_enabled` | `bool` | `False` | — | Consente sessione ricordata fino a 30 giorni; disabilitando revoca quelle esistenti. |
| `remember_default` | `bool` | `False` | — | Preseleziona Ricordami solo se abilitato; valutare postazioni condivise. |

## Verifica con due browser

Con un utente di prova apri due sessioni separate. Registra orari di creazione/scadenza mostrati in Sicurezza, abilita Ricordami solo se previsto e verifica la durata effettiva con nuovo login. Non dedurre che modificare la policy riscriva tutte le sessioni già esistenti: controlla le scadenze reali e usa revoca esplicita quando necessario. Termina l'altra sessione e verifica che una richiesta autenticata dal secondo browser venga rifiutata. Poi verifica che la sessione corrente resti utilizzabile. Non copiare cookie o token tra browser. Dopo reset password o ritiro account controlla revoca e nuovo flusso MFA. Per incidenti conserva soltanto ID, timestamp e IP autorizzato, non cookie.
