# Policy password

Percorso: Amministrazione → Policy password. Solo admin. Vale per creazione, cambio e reset di account locali, non per password LDAP né per password già registrate. I limiti minimi dello schema non sono raccomandazioni di sicurezza.

1. Verifica accesso owner e fattori prima di modificare. Imposta lunghezza minima e numero minimo di maiuscole, minuscole, cifre e caratteri speciali. Esempio prudenziale: 16,1,1,1,1; scegliere password casuali uniche e password manager. Il massimo totale è 200 caratteri; somma requisiti non può superarlo.
2. Salva. Crea un utente di prova con password temporanea valida; invia il valore solo attraverso canale sicuro, non email in chiaro. Verifica rifiuto di una password non conforme e richiesta cambio dopo login/MFA prima delle PEC.
3. Reset password: admin completa verifica forte immediatamente prima del modulo; prova monouso scade in 90 s. Nuova password temporanea revoca sessioni e richiede cambio. Non ripristinare hash via SQL. LDAP: modifica in directory secondo policy del dominio.
4. Se salvataggio fallisce, correggi vincoli impossibili; se account non accede, usa recupero autorizzato. Non ridurre la policy per evitare un errore senza analisi. Controlla audit di modifica e prova utente.

## Parametri — Policy

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `min_length` | `int` | `10` | `ge=10, le=200, strict=True` | Lunghezza minima nuove password locali; non modifica password esistenti o LDAP. |
| `uppercase` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo lettere maiuscole nelle nuove password. |
| `lowercase` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo lettere minuscole nelle nuove password. |
| `digits` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo cifre nelle nuove password. |
| `special` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo caratteri speciali stampabili non spazi nelle nuove password. |

## Test della policy prima dell'applicazione generale

Con un account locale sintetico verifica creazione, reset e cambio. Prova un valore sotto il minimo e uno che manca una classe richiesta; devono essere rifiutati secondo policy. Poi usa un valore conforme e verifica cambio obbligatorio della password temporanea, rifiuto del riuso e accesso PEC solo dopo completamento. Non registrare le password di prova nei log. Verifica che gli account LDAP continuino a dipendere dalla directory. Una password più lunga non sostituisce MFA; non ridurre il requisito per aggirare un problema di bootstrap. Mantieni accesso owner, registra valore precedente e modifica minima; se la policy non funziona correggila mediante GUI autorizzata e ritesta, senza modificare hash DB.
