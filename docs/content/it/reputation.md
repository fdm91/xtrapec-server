# Reputazione mittenti

Percorso: Amministrazione → Reputazione mittenti. Solo admin. Classificatore locale, non DNSBL, SPF/DKIM o verifica giuridica del mittente PEC. Indirizzi e domini normalizzati senza distinzione maiuscole, massimo 500 voci per lista; niente wildcard o pattern arbitrari. L'allow prevale sul block anche se l'allow è il dominio e block è indirizzo.

1. Lascia disabilitato inizialmente. Inserisci esempi sintetici: allow `ufficio@example.invalid`, block `other.example.invalid`. Evita domini interi se includono mittenti legittimi.
2. Usa Test mittente con valori non salvati; verifica decisione allow/block/neutral/invalid. Il test non modifica messaggi e non contatta provider. Salva solo dopo revisione.
3. Abilita e testa una nuova PEC sintetica non gestita. Il classificatore può marcarla spam al momento ingest se block; non rimuove EML dal provider né riclassifica automaticamente tutto lo storico. Verifica audit e coda spam. Disattiva se falsi positivi, esamina e correggi stati già committati in modo autorizzato; non cancellare messaggi.

## Parametri — Settings

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `reputation_enabled` | `bool` | `False` | — | Abilita classificatore locale mittenti; non è DNSBL o autenticazione PEC. |
| `reputation_allow` | `list[str]` | `factory: list` | `max_length=500` | Indirizzi/domìni consentiti; precedenza allow sopra block. |
| `reputation_block` | `list[str]` | `factory: list` | `max_length=500` | Indirizzi/domìni bloccati; può classificare nuovi messaggi non gestiti come spam. |

## Testare precedenze e falsi positivi

In ambiente di prova prepara allow `ufficio@example.invalid` e block `example.invalid`. Il mittente specifico consentito deve risultare allow, un altro indirizzo del dominio block; un dominio non presente neutral. Usa il test con configurazione form e verifica il comportamento prima di salvare. Dopo attivazione importa una PEC sintetica idonea e controlla classificazione, audit e visibilità in Spam. Se la lista blocca un mittente legittimo, correggi la lista e rivedi manualmente gli stati già modificati: disabilitare il classificatore non annulla automaticamente modifiche committate. Non usare reputazione come verifica firma o decisione legale di autenticità, né cancellare PEC perché marcate spam.
