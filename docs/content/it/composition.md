# Permessi di composizione e firme

## Controllare la composizione e le firme

Concedi invio e scrittura solo sulle caselle necessarie. Verifica separatamente nuova PEC, risposta, risposta a tutti e inoltro; i diritti di lettura non sono sufficienti per inviare. Configura le firme disponibili per casella e l'audience prevista (utenti, gruppi, casella). Una firma obbligatoria prevale sulla selezione personale: il controllo non è modificabile quando la policy è effettiva. Eventuali preferenze precedenti restano inattive finché la policy è revocata. Prova la composizione con un utente appartenente e uno estraneo al gruppo; controlla anteprima e messaggio finale. Le firme testuali non sono firme digitali qualificate. Evita informazioni personali inutili e verifica autorizzazione dei mittenti.


## Firme con dati dinamici

In Amministrazione → Permessi composizione → Firme assegnate/Firme obbligatorie (o Caselle PEC → Firme di casella per manager), crea la firma, scegli tutti oppure utenti/gruppi autorizzati e configura l'eventuale imposizione. Precedenza utente > gruppo > tutti; conflitti tra gruppi bloccano invio finché risolti. Esempio di testo:

```text
${first_name} ${last_name}
${email}
${phone}
${custom.reparto}
```

Sono supportati anche `${username}`, `${mobile}`, `${fiscal_code}`, `${birth_date}`, `${address}` e alias italiani. Dati mancanti vuoti, placeholder non riconosciuto rifiutato. Verifica che i dati siano appropriati per il destinatario. La firma imposta è rivalidata al send; non è rimovibile dal compositore. Per CCN il divieto applicabile prevale e l'autorizzazione sola risposta non consente inoltro o nuova PEC.

## Parametri — BccPolicy

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `allow_bcc` | `bool` | `Obbligatorio` | — | Consenso CCN al target; verificare tutte le policy applicabili. |

## Parametri — AudienceIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `scope` | `Literal['user', 'group']` | `Obbligatorio` | — | Tipo principal user/group per distribuzione firma. |
| `principal_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID principal destinatario della firma; non username. |

## Parametri — SignatureIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `format` | `Literal['text', 'html']` | `'text'` | — | Formato firma text/html; HTML sanificato. |
| `body` | `str` | `Obbligatorio` | `min_length=1, max_length=16000` | Corpo testo o sorgente del messaggio/firma, secondo formato. |
| `restricted` | `bool \| None` | `None` | — | Limita disponibilità firma al pubblico assegnato. |
| `audiences` | `list[AudienceIn] \| None` | `None` | `max_length=100` | Lista di utenti/gruppi destinatari, non concede lettura PEC. |

## Parametri — SignaturePolicy

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `allow_personal_signatures` | `bool` | `Obbligatorio` | — | Consente firme personali nei limiti delle policy imposte. |

## Parametri — BindingIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `signature_id` | `str \| None` | `None` | `max_length=36` | ID firma disponibile/imposta; rispettare precedence e ACL. |

## Caso pratico: firma di reparto e divieto CCN

Crea una firma di casella sintetica, ad esempio «${first_name} ${last_name} — Ufficio pratiche», controlla anagrafica e preview. Distribuiscila solo al gruppo autorizzato, verifica che un estraneo non la possa selezionare. Se devi imporla, configura la policy pertinente separatamente dalla disponibilità; controlla precedenza utente/gruppo/tutti e conflitti. Imposta CCN secondo regola aziendale: un divieto applicabile prevale, quindi il test deve includere anche utente con più gruppi. Apri composer con un operatore test, verifica firma forzata e assenza di possibilità di modifica default personale, destinatari CCN non ammessi e risposta a una PEC. Salva bozza, modifica la policy in ambiente isolato, riapri e controlla che l'invio rivalidi la firma corrente; non assumere una firma congelata nella bozza. Non inserire segreti in attributi personalizzati. Usa solo destinatari PEC di prova autorizzati se devi verificare MIME e firma ricevuta.
