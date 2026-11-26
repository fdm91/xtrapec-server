# Utenti, gruppi e permessi

## Creazione e concessione accessi

In Utenti e gruppi crea un account locale con anagrafica e password temporanea oppure sincronizza l'identità LDAP. L'utente locale deve impostare una password propria al primo accesso, dopo MFA se richiesto. Non creare amministratori per concedere accesso a una singola PEC: i ruoli PEC sono distinti dall'amministrazione globale. Crea un gruppo per un reparto, aggiungi membri, apri Permessi e seleziona la casella e i diritti effettivi (lettura, scrittura, invio, download, workflow, campagne secondo matrice). Usa modelli di ruolo riutilizzabili e verifica la visibilità lato operatore.

## Esempio di organizzazione

Contabilità: gruppo con accesso controllato alla PEC fatture, diritto lettura/download/workflow secondo necessità. Un PEC Manager autorizzato gestisce lo smistamento. L'utente non vede messaggi non assegnati alla propria identità/gruppo. Per un ufficio condiviso in accesso totale, i grant consentono l'intero insieme visibile della casella. Verifica direttamente un account che non appartiene al gruppo: non deve accedere anche con URL o ID conosciuti.

Per ritirare un'identità, verifica assegnazioni, bozze, regole, token e sessioni. Usa le operazioni amministrative protette e riassegna quanto necessario. Non modificare manualmente ACL o password in SQL.


## Utenti e gruppi (aziendale)
Creare un account locale con nome, cognome, username, email valida; compilare opzionalmente telefono, cellulare, CF, data di nascita, indirizzo e campi custom. Impostare password temporanea; al login l'utente completa MFA se richiesta e deve scegliere una password propria, prima di accedere alle PEC. I reset amministrativi hanno lo stesso vincolo. Default minimi configurabili, non riutilizzare password temporanee. Gruppi e appartenenze permettono concessioni riutilizzabili. I ruoli predefiniti e personalizzati devono essere associati a caselle; controllare i permessi effettivi (lettura, scrittura, gestione, invio o sola risposta, download, claim). Un ruolo non deve implicitamente ampliare altre caselle.

## LDAP/LDAPS
In Amministrazione > Configurazione LDAP, configurare server primario e opzionale secondario, TLS verificato, bind di servizio a privilegi minimi, BaseDN, filtri utenti/gruppi e mappature (`sAMAccountName`, `cn`, `mail` e attributi effettivi). La cache credenziali è opzionale e protetta; configurare scadenza e revoca. Eseguire prima sync controllata su una OU di test, verificare duplicati, utenti disattivati, gruppi e ACL, quindi schedulare. Un bind riuscito non dimostra correttezza dei filtri o accesso dell'utente. Non abbassare TLS o concedere privilegi directory eccessivi.

## MFA, passkey e recupero
In Sicurezza personale registrare TOTP e/o passkey; l'amministratore richiede almeno un fattore forte, policy globale/gruppo/utente per altri account. Precedenza utente > gruppi > globale, gruppi concorrenti combinano requisiti, senza indebolire obblighi admin. Il codice email per utenti ordinari eleggibili non sostituisce un fattore forte obbligatorio. Configurare email di sistema prima del recupero; non condividere OTP/codici. LDAP usa la policy della directory per le password.

## Azioni sensibili
Impersonifica (sola consultazione), reset password/MFA, disattiva ed elimina chiedono immediatamente TOTP o passkey all'admin; solo dopo si apre il form. Prova monouso legata a sessione/attore/azione/target, max 90 s. Se scade riaprire l'azione. Owner e self protetti; ritiro admin riservato all'owner. Ritiro conserva UUID, audit e storico, revoca sessioni/token e rimuove legami operativi; nuova identità non eredita lo storico. In privato il binding non viene liberato. Verificare riassegnazioni e non confondere ritiro con cancellazione PEC.

**0.8.0:** dopo aver salvato la configurazione LDAP usare Test connessione LDAP; verifica TLS e bind salvato, senza sincronizzare o esporre segreti. Non valida BaseDN, filtri o mapping.


## Ruoli e permessi
In **Utenti e gruppi → Ruoli PEC** sono presenti tre modelli immutabili:

| Modello | Lettura | Invio | Download | Stati ed etichette | Gestione | Invii massivi |
|---|---|---|---|---|---|---|
| Read Only | Sì | No | Sì | No | No | No |
| Read/Write | Sì | Sì | Sì | Sì | No | No |
| PEC Manager | Sì | Sì | Sì | Sì | Sì | No |

Admin è un ruolo globale separato, con MFA obbligatoria, non assegnabile come ruolo PEC personalizzato. Invii massivi sono un diritto esplicito, mai implicito. Gestione include assegnazioni e amministrazione regole/etichette e implica lettura/invio; Download e modifica stati/etichette restano configurabili. La lettura in modalità controllata non scavalca lo smistamento, salvo il diritto Gestione. Il ruolo globale Sola lettura mantiene il divieto di scrittura; Manager globale legacy non eleva privilegi. Creare, modificare e assegnare i ruoli dalla matrice condivisa dei permessi di utenti/gruppi, oppure scegliere Permessi manuali. Una modifica del modello si propaga a tutte le assegnazioni collegate nella stessa transazione; non è eliminabile se assegnato. I grant preesistenti mantengono i bit storici (Download/Stati NULL = eredità). Le autorizzazioni di gruppo attivo e dirette si sommano; non ci sono deny espliciti che prevalgono su altri grant.

## Anagrafica, LDAP e protezione account
I campi obbligatori restano nome, cognome, username ed email. Anagrafica aggiuntiva: telefono, cellulare, codice fiscale, nascita, indirizzo e fino a 20 campi personalizzati. I dati sono restituiti solo all'interessato o agli amministratori, non ai selettori assegnatari. LDAP configura BaseDN, filtri, ambito base/livello/sottoalbero per utenti e gruppi, mapping standard e mapping opzionale (inclusi custom.*). Data di nascita ISO YYYY-MM-DD; un formato non riconosciuto resta vuoto. Le anagrafiche LDAP si modificano nella directory. Non mappare attributi segreti; il backend rifiuta nomi tipicamente sensibili, ma l'amministratore è responsabile della scelta dei dati importati. Un account disattivato manualmente non viene riattivato dalla sync: usare Riattiva esplicitamente. Sessioni e token vengono revocati alla disattivazione/cambio ruolo. Le soglie di sincronizzazione restano attive e gli errori non espongono credenziali.

**Cache LDAP**: off di default, 0–24 ore. Solo utenti attivi non amministratori con almeno un fattore registrato, password valida verificata online (12–200 caratteri), Argon2id non reversibile; nessuna password LDAP recuperabile nel DB. Fallback solo quando il controllo TCP iniziale indica indisponibilità del server, non dopo un bind rifiutato o errore TLS. TOTP/passkey restano obbligatori nel flusso cached. Scadenza assoluta del verificatore (non rinnovata da accessi offline), mentre le sessioni seguono le policy ordinarie. La revoca remota di una password durante una vera interruzione non può essere rilevata in tempo reale: durata breve, controllo locale, azione Revoca cache LDAP che invalida anche sessioni/challenge. Modifiche configurazione LDAP e rimozione fattori invalidano la cache. Conservare cache disabilitata finché non si accetta questo rischio e si collauda la directory reale.

## Parametri — IdentityProfile

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `phone` | `str` | `''` | `max_length=64` | Numero telefonico facoltativo; minimizzare i dati. |
| `mobile` | `str` | `''` | `max_length=64` | Numero cellulare facoltativo. |
| `fiscal_code` | `str` | `''` | `max_length=64` | Codice fiscale facoltativo, non un validatore fiscale. |
| `birth_date` | `date \| None` | `None` | — | Data nascita ISO YYYY-MM-DD se disponibile. |
| `address` | `str` | `''` | `max_length=500` | Indirizzo anagrafico facoltativo. |
| `custom` | `dict[str, str]` | `factory: dict` | `max_length=20` | Dizionario attributi personalizzati, non includere segreti; nomi e valori limitati dal validatore. |

## Parametri — UserIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `private_mailbox_id` | `str \| None` | `None` | `max_length=36` | Casella libera per binding utente in modalità privata; non condividere binding. |
| `username` | `str` | `Obbligatorio` | `min_length=2, max_length=120` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `email` | `EmailStr` | `Obbligatorio` | — | Indirizzo email valido dell'identità/contatto. |
| `first_name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome anagrafico. |
| `last_name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Cognome anagrafico. |
| `password` | `str` | `Obbligatorio` | `min_length=10, max_length=200` | Credenziale segreta; nuova configurazione richiede un valore valido. Non registrarla o esportarla. |
| `profile` | `IdentityProfile` | `factory: IdentityProfile` | — | Dati anagrafici opzionali, vedi IdentityProfile. |

## Parametri — UserUpdate

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `first_name` | `str \| None` | `None` | `max_length=120` | Nome anagrafico. |
| `last_name` | `str \| None` | `None` | `max_length=120` | Cognome anagrafico. |
| `username` | `str \| None` | `None` | `min_length=2, max_length=120` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `email` | `EmailStr \| None` | `None` | — | Indirizzo email valido dell'identità/contatto. |
| `role` | `Literal['admin', 'manager', 'operator', 'readonly'] \| None` | `None` | — | Ruolo globale, non ruolo PEC per casella. Admin implica fattore forte. |
| `active` | `bool \| None` | `None` | — | Stato attivo del record; disattivazione non equivale a cancellazione. |
| `mfa_required` | `bool \| None` | `None` | — | Requisito MFA individuale legacy; rispettare policy forte effettiva. |
| `profile` | `IdentityProfile \| None` | `None` | — | Dati anagrafici opzionali, vedi IdentityProfile. |

## Parametri — GrantIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `user_id` | `str` | `Obbligatorio` | — | ID stabile dell'utente interessato, non username. |
| `can_read` | `bool` | `True` | — | Lettura casella nei limiti dello smistamento e del ruolo globale. |
| `can_send` | `bool` | `False` | — | Invio completo dalla casella; distinto dalla sola risposta. |
| `can_manage` | `bool` | `False` | — | Gestione casella/smistamento; implica lettura e invio nei ruoli PEC. |
| `can_bulk_send` | `bool \| None` | `None` | — | Diritto esplicito invii massivi; richiede invio, non implicito nei preset. |
| `role_id` | `str \| None` | `None` | — | ID modello ruolo PEC; modifiche al modello propagano grant collegati. |
| `can_download` | `bool \| None` | `None` | — | Download EML/allegati nei limiti ACL, richiede lettura. |
| `can_workflow` | `bool \| None` | `None` | — | Cambio stato/etichette secondo ACL, richiede lettura. |
| `can_reply_only` | `bool` | `False` | — | Solo risposta; richiede lettura, incompatibile con send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Presa in carico non assegnate secondo ACL; richiede lettura. |

## Parametri — GroupCreate

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |

## Parametri — GroupUpdate

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |

## Parametri — MemberChange

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `user_id` | `str` | `Obbligatorio` | — | ID stabile dell'utente interessato, non username. |

## Parametri — GroupGrant

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `can_read` | `bool` | `False` | — | Lettura casella nei limiti dello smistamento e del ruolo globale. |
| `can_send` | `bool` | `False` | — | Invio completo dalla casella; distinto dalla sola risposta. |
| `can_manage` | `bool` | `False` | — | Gestione casella/smistamento; implica lettura e invio nei ruoli PEC. |
| `can_bulk_send` | `bool \| None` | `None` | — | Diritto esplicito invii massivi; richiede invio, non implicito nei preset. |
| `role_id` | `str \| None` | `None` | — | ID modello ruolo PEC; modifiche al modello propagano grant collegati. |
| `can_download` | `bool \| None` | `None` | — | Download EML/allegati nei limiti ACL, richiede lettura. |
| `can_workflow` | `bool \| None` | `None` | — | Cambio stato/etichette secondo ACL, richiede lettura. |
| `can_reply_only` | `bool` | `False` | — | Solo risposta; richiede lettura, incompatibile con send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Presa in carico non assegnate secondo ACL; richiede lettura. |

## Parametri — RoleIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `can_read` | `bool` | `False` | — | Lettura casella nei limiti dello smistamento e del ruolo globale. |
| `can_send` | `bool` | `False` | — | Invio completo dalla casella; distinto dalla sola risposta. |
| `can_manage` | `bool` | `False` | — | Gestione casella/smistamento; implica lettura e invio nei ruoli PEC. |
| `can_bulk_send` | `bool` | `False` | — | Diritto esplicito invii massivi; richiede invio, non implicito nei preset. |
| `can_download` | `bool` | `False` | — | Download EML/allegati nei limiti ACL, richiede lettura. |
| `can_workflow` | `bool` | `False` | — | Cambio stato/etichette secondo ACL, richiede lettura. |
| `can_reply_only` | `bool` | `False` | — | Solo risposta; richiede lettura, incompatibile con send/manage/bulk. |
| `can_claim_unassigned` | `bool` | `False` | — | Presa in carico non assegnate secondo ACL; richiede lettura. |

## Parametri — Choice

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `kind` | `Literal['ignore', 'user', 'group']` | `Obbligatorio` | — | Tipo riassegnazione proposto dal piano di ritiro; usare valori del dialog. |
| `target_id` | `str \| None` | `None` | — | ID risorsa/utente bersaglio; verificare identità prima di azione sensibile. |

## Parametri — RetireIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `fingerprint` | `str` | `Obbligatorio` | `min_length=64, max_length=64` | Impronta piano ritiro, protegge da cambi concorrenti; usare anteprima corrente. |
| `choices` | `list[Choice]` | `Obbligatorio` | `max_length=1000` | Scelte riassegnazione per ogni casella coinvolta; rivedere conseguenze. |
| `confirmed` | `bool` | `False` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |

## Esempio di progettazione dei grant

Casella `pratiche@example.invalid`, modalità controllata; gruppo Istruttoria con lettura, download solo se necessario, risposta e workflow; gruppo Manager con gestione e i diritti operativi necessari; revisore in sola lettura senza download; utente estraneo senza grant. Crea i ruoli a privilegi minimi e assegna a gruppi quando possibile, grant individuali solo per eccezioni motivate. In Utenti e gruppi controlla membership e fonte (locale/LDAP); un'identità LDAP non va duplicata localmente per aggirare il login. Crea un utente locale con password temporanea protetta, obbligo cambio dopo MFA. Accedi separatamente con i profili test e verifica: visibilità prima/dopo assegnazione, diniego su ID diretto, risposta a destinatario originale, impossibilità di inoltro per sola risposta, modifica stato solo con workflow e download separato. Verifica anche accesso alla posta inviata controllata, non solo arrivo.

Prima di rimuovere un grant o gruppo, inventaria le pratiche in carico, invii e bozze; comunica il cambio e verifica accessi residui. La rimozione di gruppo può togliere la visibilità, ma non riscrive l'audit storico. Il ritiro di un'identità è diverso dalla disattivazione temporanea: usa riepilogo e riassegnazione previsti, controlla conteggi e conferma, preserva i riferimenti storici. Le operazioni amministrative sensibili richiedono prova MFA prima del form; se scade, riapri il flusso. Non modificare direttamente tabelle utenti o grant.
