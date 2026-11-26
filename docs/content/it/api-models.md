# Modelli delle richieste API

Inventario statico dei campi Pydantic dichiarati nella versione. Non è una specifica OpenAPI completa: validatori incrociati, dipendenze, body non modellati, query/path e ACL devono essere consultati nel contratto effettivo. Non tutti i modelli sono endpoint di integrazione pubblica, né campi esposti nella UI. Non inviare richieste interne con token esterno salvo supporto esplicito.

## schemas.LoginIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `username` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `password` | `str` | `Obbligatorio` | `min_length=1` | Credenziale segreta; nuova configurazione richiede un valore valido. Non registrarla o esportarla. |
| `remember_me` | `bool` | `False` | — | Richiede sessione ricordata se consentita dalla policy. |

## schemas.IdentityProfile

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `phone` | `str` | `''` | `max_length=64` | Numero telefonico facoltativo; minimizzare i dati. |
| `mobile` | `str` | `''` | `max_length=64` | Numero cellulare facoltativo. |
| `fiscal_code` | `str` | `''` | `max_length=64` | Codice fiscale facoltativo, non un validatore fiscale. |
| `birth_date` | `date \| None` | `None` | — | Data nascita ISO YYYY-MM-DD se disponibile. |
| `address` | `str` | `''` | `max_length=500` | Indirizzo anagrafico facoltativo. |
| `custom` | `dict[str, str]` | `factory: dict` | `max_length=20` | Dizionario attributi personalizzati, non includere segreti; nomi e valori limitati dal validatore. |

## schemas.UserIn

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `private_mailbox_id` | `str \| None` | `None` | `max_length=36` | Casella libera per binding utente in modalità privata; non condividere binding. |
| `username` | `str` | `Obbligatorio` | `min_length=2, max_length=120` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `email` | `EmailStr` | `Obbligatorio` | — | Indirizzo email valido dell'identità/contatto. |
| `first_name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome anagrafico. |
| `last_name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Cognome anagrafico. |
| `password` | `str` | `Obbligatorio` | `min_length=10, max_length=200` | Credenziale segreta; nuova configurazione richiede un valore valido. Non registrarla o esportarla. |
| `profile` | `IdentityProfile` | `factory: IdentityProfile` | — | Dati anagrafici opzionali, vedi IdentityProfile. |

## schemas.UserUpdate

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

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

## schemas.PreferencesIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `locale` | `Literal['it', 'en']` | `Obbligatorio` | — | Lingua personale IT/EN. |
| `theme` | `Literal['system', 'light', 'dark']` | `Obbligatorio` | — | Tema personale sistema/chiaro/scuro salvo imposizione admin. |

## schemas.PasswordIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `current_password` | `str` | `Obbligatorio` | — | Password corrente per conferma sensibile; mai memorizzarla in script. |
| `new_password` | `str` | `Obbligatorio` | `min_length=10, max_length=200` | Nuova password conforme policy, non riutilizzare temporanea. |

## schemas.MailboxIn

Capitolo: [mailboxes](mailboxes.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `description` | `str` | `''` | `max_length=2000` | Descrizione della casella, non credenziali. |
| `email_address` | `EmailStr` | `Obbligatorio` | — | Indirizzo PEC della casella, non username di un operatore. |
| `mode` | `Literal['shared', 'controlled']` | `'shared'` | — | shared = accesso totale per autorizzati; controlled = smistamento soggetto ACL. |
| `imap_host` | `str` | `Obbligatorio` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_password` | `str` | `Obbligatorio` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |
| `imap_folder` | `str` | `'INBOX'` | `min_length=1, max_length=250` | Nome esatto cartella primaria, normalmente INBOX; non duplicare mapping. |
| `smtp_host` | `str` | `Obbligatorio` | `min_length=3, max_length=253` | Hostname SMTP provider PEC; distinto da SMTP notifiche. |
| `smtp_port` | `int` | `465` | `ge=1, le=65535` | Porta SMTP del provider, 465/587 tipiche secondo TLS. |
| `smtp_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | TLS implicito ssl o STARTTLS verificato. |
| `smtp_username` | `str` | `''` | `max_length=254` | Identità SMTP provider, richiesta con credenziali separate. |
| `smtp_password` | `str` | `''` | `max_length=500` | Segreto SMTP provider, richiesto con credenziali separate. |
| `smtp_same_credentials` | `bool` | `False` | — | Riutilizza username/password IMAP per SMTP solo se il provider lo prevede. |
| `poll_seconds` | `int` | `120` | `ge=60, le=86400` | Intervallo di sincronizzazione casella in secondi; più breve aumenta carico. |
| `active` | `bool` | `True` | — | Stato attivo del record; disattivazione non equivale a cancellazione. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `Obbligatorio` | — | Stato iniziale storico: all = gestita, until_date = gestita fino a data, none = non pre-marcata. Non elimina mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Data inclusiva richiesta solo per until_date, confrontata con INTERNALDATE. |
| `folder_mappings` | `list['FolderMappingIn']` | `factory: list` | `max_length=200` | Cartelle aggiuntive non duplicate con tipo e mapping. |

## schemas.MailboxUpdate

Capitolo: [mailboxes](mailboxes.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `smtp_same_credentials` | `bool \| None` | `None` | — | Riutilizza username/password IMAP per SMTP solo se il provider lo prevede. |
| `name` | `str \| None` | `None` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `description` | `str \| None` | `None` | `max_length=2000` | Descrizione della casella, non credenziali. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_folder` | `str \| None` | `None` | `min_length=1, max_length=250` | Nome esatto cartella primaria, normalmente INBOX; non duplicare mapping. |
| `smtp_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Hostname SMTP provider PEC; distinto da SMTP notifiche. |
| `smtp_port` | `int \| None` | `None` | `ge=1, le=65535` | Porta SMTP del provider, 465/587 tipiche secondo TLS. |
| `smtp_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | TLS implicito ssl o STARTTLS verificato. |
| `smtp_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Identità SMTP provider, richiesta con credenziali separate. |
| `mode` | `Literal['shared', 'controlled'] \| None` | `None` | — | shared = accesso totale per autorizzati; controlled = smistamento soggetto ACL. |
| `active` | `bool \| None` | `None` | — | Stato attivo del record; disattivazione non equivale a cancellazione. |
| `poll_seconds` | `int \| None` | `None` | `ge=60, le=86400` | Intervallo di sincronizzazione casella in secondi; più breve aumenta carico. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |
| `smtp_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Segreto SMTP provider, richiesto con credenziali separate. |

## schemas.FolderMappingIn

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `remote_name` | `str` | `Obbligatorio` | `min_length=1, max_length=250` | Nome cartella IMAP esatto, non aggiungere spazi o newline. |
| `kind` | `Literal['sent', 'inbound']` | `Obbligatorio` | — | Tipo di cartella/risorsa ammesso dal modello; scegliere in base al contesto. |
| `create_label` | `bool` | `True` | — | Crea etichetta associata al mapping. |

## schemas.FolderIn

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `kind` | `Literal['sent', 'inbound', 'archive']` | `Obbligatorio` | — | Tipo di cartella/risorsa ammesso dal modello; scegliere in base al contesto. |
| `enabled` | `bool` | `True` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `initial_sync_policy` | `Literal['all', 'until_date', 'none']` | `'none'` | — | Stato iniziale storico: all = gestita, until_date = gestita fino a data, none = non pre-marcata. Non elimina mail. |
| `initial_sync_cutoff_date` | `date \| None` | `None` | — | Data inclusiva richiesta solo per until_date, confrontata con INTERNALDATE. |

## schemas.FolderToggle

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |

## schemas.AssignmentsIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `user_ids` | `list[str]` | `factory: list` | `max_length=100` | ID utenti autorizzati da assegnare; niente duplicati. |
| `group_ids` | `list[str]` | `factory: list` | `max_length=100` | ID gruppi autorizzati da assegnare; niente duplicati. |

## schemas.GrantIn

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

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

## schemas.AssignIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `user_id` | `str \| None` | `Obbligatorio` | — | ID stabile dell'utente interessato, non username. |

## schemas.StateIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `state` | `Literal['unmanaged', 'managed', 'spam']` | `Obbligatorio` | — | Stato operativo unmanaged/managed/spam o azione definita dal modello; non equivale a consegna PEC. |
| `note` | `str \| None` | `None` | `max_length=2000` | Nota operatore; non includere dati superflui. Per marcatura gestita verificare conferma e nota. |
| `confirmed` | `bool` | `False` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |

## schemas.BatchActionIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `message_ids` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=250` | ID messaggi autorizzati per operazione multipla; nessun duplicato. |
| `action` | `Literal['managed', 'unmanaged', 'spam', 'add_label', 'remove_label']` | `Obbligatorio` | — | Azione richiesta, enum/validatore e autorizzazioni vincolanti. |
| `note` | `str \| None` | `None` | `max_length=2000` | Nota operatore; non includere dati superflui. Per marcatura gestita verificare conferma e nota. |
| `confirmed` | `bool` | `False` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |
| `label_id` | `str \| None` | `None` | — | ID etichetta autorizzata nella casella. |

## schemas.BulkDownloadIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `message_ids` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=50` | ID messaggi autorizzati per operazione multipla; nessun duplicato. |

## schemas.SendIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `to` | `list[EmailStr]` | `Obbligatorio` | `min_length=1, max_length=20` | Destinatari principali, verificare indirizzi PEC prima di confermare. |
| `cc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Destinatari in copia visibile. |
| `bcc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Destinatari in copia nascosta se policy consente; mai aggirare policy. |
| `subject` | `str` | `Obbligatorio` | `min_length=1, max_length=998` | Oggetto effettivo, non alterare correlazioni ricevute. |
| `body` | `str` | `''` | `max_length=200000` | Corpo testo o sorgente del messaggio/firma, secondo formato. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | Corpo HTML, sottoposto a sanitizzazione; non includere script. |
| `forward_message_id` | `str \| None` | `None` | `max_length=36` | ID originale per inoltro; verifica lettura e accesso EML. |
| `in_reply_to` | `str \| None` | `None` | `max_length=998` | Riferimento tecnico risposta; usare valore originale, non inventarlo. |
| `reply_message_id` | `str \| None` | `None` | `max_length=36` | ID PEC alla quale si risponde; autorizzazione controllata. |
| `reply_token` | `str \| None` | `None` | `max_length=128` | Token temporaneo di collaborazione/lease; non riusare fuori operazione. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | ID firma disponibile/imposta; rispettare precedence e ACL. |
| `attachments` | `list['AttachmentIn']` | `factory: list` | `max_length=5` | Allegati; controllare dimensione, MIME, autorizzazione e destinatari. |

## schemas.AttachmentIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `client_digest` | `str \| None` | `None` | `pattern='^[a-f0-9]{64}$'` | Hash client per verifica allegato, non prova legale. |
| `filename` | `str` | `Obbligatorio` | `min_length=1, max_length=255` | Nome file allegato, verificare estensione e contenuto. |
| `content_type` | `str` | `'application/octet-stream'` | `max_length=150` | Tipo MIME dichiarato; non attesta sicurezza del contenuto. |
| `content_base64` | `str` | `Obbligatorio` | `min_length=1, max_length=26666668` | Contenuto binario in Base64; aumenta payload HTTP, mai loggare. |

## schemas.ContactIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `email` | `EmailStr` | `Obbligatorio` | — | Indirizzo email valido dell'identità/contatto. |
| `company` | `str` | `''` | `max_length=160` | Organizzazione del contatto, opzionale. |
| `phone` | `str` | `''` | `max_length=60` | Numero telefonico facoltativo; minimizzare i dati. |
| `notes` | `str` | `''` | `max_length=1000` | Note rubrica; non conservare informazioni sensibili non necessarie. |

## schemas.ContactUpdate

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str \| None` | `None` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `email` | `EmailStr \| None` | `None` | — | Indirizzo email valido dell'identità/contatto. |
| `company` | `str \| None` | `None` | `max_length=160` | Organizzazione del contatto, opzionale. |
| `phone` | `str \| None` | `None` | `max_length=60` | Numero telefonico facoltativo; minimizzare i dati. |
| `notes` | `str \| None` | `None` | `max_length=1000` | Note rubrica; non conservare informazioni sensibili non necessarie. |

## schemas.DraftIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `client_draft_id` | `UUID \| None` | `None` | — | Identificatore client bozza per continuità salvataggio. |
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `to` | `list[EmailStr]` | `factory: list` | `max_length=20` | Destinatari principali, verificare indirizzi PEC prima di confermare. |
| `cc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Destinatari in copia visibile. |
| `bcc` | `list[EmailStr]` | `factory: list` | `max_length=20` | Destinatari in copia nascosta se policy consente; mai aggirare policy. |
| `subject` | `str` | `''` | `max_length=998` | Oggetto effettivo, non alterare correlazioni ricevute. |
| `body` | `str` | `''` | `max_length=200000` | Corpo testo o sorgente del messaggio/firma, secondo formato. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | Corpo HTML, sottoposto a sanitizzazione; non includere script. |
| `forward_message_id` | `str \| None` | `None` | `max_length=36` | ID originale per inoltro; verifica lettura e accesso EML. |
| `in_reply_to` | `str \| None` | `None` | `max_length=998` | Riferimento tecnico risposta; usare valore originale, non inventarlo. |
| `reply_message_id` | `str \| None` | `None` | `max_length=36` | ID PEC alla quale si risponde; autorizzazione controllata. |
| `reply_token` | `str \| None` | `None` | `max_length=128` | Token temporaneo di collaborazione/lease; non riusare fuori operazione. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | ID firma disponibile/imposta; rispettare precedence e ACL. |
| `shared_group_id` | `str \| None` | `None` | `max_length=36` | ID gruppo per bozza condivisa autorizzata. |

## schemas.LabelIn

Capitolo: [labels](labels.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_ids` | `list[str]` | `factory: list` | `max_length=25` | Elenco caselle autorizzate/associabili, verificare perimetro. |
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=80` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `color` | `str \| None` | `None` | `pattern='^#[0-9A-Fa-f]{6}$'` | Colore etichetta nel formato validato; non è un permesso. |

## schemas.LabelColorIn

Capitolo: [labels](labels.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `color` | `str` | `Obbligatorio` | `pattern='^#[0-9A-Fa-f]{6}$'` | Colore etichetta nel formato validato; non è un permesso. |

## schemas.RuleIn

Capitolo: [workflow](workflow.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `active` | `bool` | `True` | — | Stato attivo del record; disattivazione non equivale a cancellazione. |
| `priority` | `int` | `100` | `ge=0, le=10000` | Ordine di valutazione regola, numero più basso prima; pari valore ordinato per ID. |
| `stop_processing` | `bool` | `False` | — | Interrompe valutazione dopo regola corrispondente quando true; non interrompe il worker. |
| `match_field` | `Literal['subject', 'sender', 'body', 'all']` | `'subject'` | — | Campo legacy confrontato; preferire builder se serve espressione composta. |
| `match_text` | `str` | `''` | `max_length=250` | Testo condizione legacy, verificare corrispondenze. |
| `expression` | `dict \| None` | `None` | — | Albero espressione regola; preservare raggruppamenti e operatori. |
| `assign_user_id` | `str \| None` | `None` | — | Destinatario individuale di assegnazione automatica autorizzato. |
| `assign_group_id` | `str \| None` | `None` | — | Gruppo destinatario di assegnazione automatica autorizzato. |
| `state` | `Literal['managed', 'unmanaged', 'spam'] \| None` | `None` | — | Stato operativo unmanaged/managed/spam o azione definita dal modello; non equivale a consegna PEC. |
| `label_id` | `str \| None` | `None` | — | ID etichetta autorizzata nella casella. |

## schemas.TokenIn

Capitolo: [api](api.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `label` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome riconoscibile del token/fattore, non il valore segreto. |
| `mailbox_ids` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=100` | Elenco caselle autorizzate/associabili, verificare perimetro. |
| `scopes` | `list[Literal['read', 'download', 'send', 'manage']]` | `Obbligatorio` | `min_length=1, max_length=4` | Scope token richiesti; controllare limiti endpoint effettivamente supportati. |
| `expires_in_days` | `int` | `90` | `ge=1, le=365` | Validità token in giorni; preferire durata minima e revocare quando non serve. |

## schemas.NotificationPrefsIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `notify_new_mail` | `bool` | `Obbligatorio` | — | Preferenza notifiche nuove PEC; soggetta a policy e ACL. |
| `notify_errors` | `bool` | `Obbligatorio` | — | Preferenza notifiche errori; soggetta a visibilità casella. |

## schemas.EmailPrefsIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `new_mail` | `bool` | `Obbligatorio` | — | Notifica evento nuova PEC sul canale previsto. |
| `assigned` | `bool` | `Obbligatorio` | — | Notifica evento assegnazione sul canale previsto. |
| `sync_errors` | `bool` | `Obbligatorio` | — | Notifica errori sincronizzazione sul canale previsto. |
| `quota_alerts` | `bool` | `Obbligatorio` | — | Notifica soglia quota sul canale previsto. |

## schemas.MailboxEmailPrefsIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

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

## schemas.ImapDiscoveryIn

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `imap_host` | `str` | `Obbligatorio` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int` | `993` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls']` | `'ssl'` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_password` | `str` | `Obbligatorio` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |

## schemas.MailboxArchiveIn

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `folder_mappings` | `list[FolderMappingIn]` | `factory: list` | `max_length=200` | Cartelle aggiuntive non duplicate con tipo e mapping. |

## schemas.MailboxArchiveUpdate

Capitolo: [imap](imap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool \| None` | `None` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `imap_host` | `str \| None` | `None` | `min_length=3, max_length=253` | Hostname IMAP del provider, non URL; verificare certificato. |
| `imap_port` | `int \| None` | `None` | `ge=1, le=65535` | Porta IMAP; 993 tipica TLS implicito, 143 tipica STARTTLS. Verificare provider. |
| `imap_security` | `Literal['ssl', 'starttls'] \| None` | `None` | — | ssl = TLS implicito; starttls = upgrade TLS obbligatorio. Mai plaintext. |
| `imap_username` | `str \| None` | `None` | `min_length=1, max_length=254` | Identità IMAP del provider, spesso indirizzo PEC completo. |
| `imap_password` | `str \| None` | `None` | `min_length=1, max_length=500` | Password/app password IMAP; gestire rotazione con test. |

## access_groups.GroupCreate

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |

## access_groups.GroupUpdate

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=160` | Nome visualizzato e riconoscibile nel relativo elenco. |

## access_groups.MemberChange

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `user_id` | `str` | `Obbligatorio` | — | ID stabile dell'utente interessato, non username. |

## access_groups.GroupGrant

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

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

## admin_actions.BeginAction

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `target_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID risorsa/utente bersaglio; verificare identità prima di azione sensibile. |
| `action` | `Action` | `Obbligatorio` | — | Azione richiesta, enum/validatore e autorizzazioni vincolanti. |

## auth.SessionPolicyIn

Capitolo: [session-policy](session-policy.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `duration_minutes` | `int` | `Obbligatorio` | `ge=1, le=MAX_MINUTES, strict=True` | Scadenza assoluta sessioni ordinarie in minuti (1–43200); default da SESSION_HOURS prima di salvataggio. |
| `remember_enabled` | `bool` | `False` | — | Consente sessione ricordata fino a 30 giorni; disabilitando revoca quelle esistenti. |
| `remember_default` | `bool` | `False` | — | Preseleziona Ricordami solo se abilitato; valutare postazioni condivise. |

## backups.RestoreIn

Capitolo: [recovery](recovery.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `groups` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=len(GROUPS)` | Categorie backup ammesse da contratto; selezionare dipendenze coerenti. |
| `confirmation` | `str` | `Obbligatorio` | — | Testo conferma richiesto dal flusso di ripristino, non automatizzare alla cieca. |

## branding.LogoIn

Capitolo: [branding](branding.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `image_base64` | `str` | `Obbligatorio` | `min_length=4, max_length=MAX_ENCODED` | Logo raster codificato; limiti immagine e ricodifica server; non SVG. |

## branding.ThemeIn

Capitolo: [branding](branding.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `preset` | `Literal['xtrapec', 'ocean', 'forest', 'plum', 'slate', 'custom']` | `'xtrapec'` | — | Preset tema piattaforma, xtrapec è predefinito. |
| `login_theme` | `Literal['system', 'light', 'dark']` | `'system'` | — | Tema login sistema/chiaro/scuro. |
| `primary` | `str` | `'#286acc'` | `pattern='^#[0-9a-fA-F]{6}$'` | Colore primario HEX custom con contrasto validato. |
| `accent` | `str` | `'#087e78'` | `pattern='^#[0-9a-fA-F]{6}$'` | Colore accento HEX custom con contrasto validato. |
| `force_theme` | `bool` | `False` | — | Impone il tema agli utenti se true. |

## browser_push.SettingsIn

Capitolo: [push-settings](push-settings.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `contact` | `EmailStr` | `Obbligatorio` | — | Email contatto VAPID per Web Push; non è destinazione PEC. |

## browser_push.KeysIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `p256dh` | `str` | `Obbligatorio` | `max_length=120` | Chiave pubblica sottoscrizione browser generata dal client. |
| `auth` | `str` | `Obbligatorio` | `max_length=50` | Segreto sottoscrizione push generato dal browser, non loggare. |

## browser_push.SubscriptionIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `endpoint` | `str` | `Obbligatorio` | `max_length=4096` | URL sottoscrizione push creato dal browser; non impostare arbitrariamente. |
| `keys` | `KeysIn` | `Obbligatorio` | — | Chiavi sottoscrizione Web Push generate dal client. |

## browser_push.EndpointIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `endpoint` | `str` | `Obbligatorio` | `max_length=4096` | URL sottoscrizione push creato dal browser; non impostare arbitrariamente. |

## bulk_campaigns.CampaignAttachmentIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `recipient_email` | `str \| None` | `None` | `max_length=254` | Destinatario allegato specifico in campagna, se previsto; verificare associazione. |

## bulk_campaigns.PrepareIn

Capitolo: [campaigns](campaigns.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `name` | `str` | `'Campagna PEC'` | `min_length=1, max_length=140` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `source_format` | `Literal['csv', 'xlsx', 'text']` | `Obbligatorio` | — | Formato campagna csv/xlsx/text, usa parser e anteprima. |
| `content` | `str` | `''` | `max_length=2500000` | Testo destinatari/csv; non caricare elenchi reali in ambienti demo. |
| `source_base64` | `str` | `''` | `max_length=3000000` | File sorgente codificato, dimensione limitata; validare righe. |
| `subject_template` | `str` | `Obbligatorio` | `min_length=1, max_length=998` | Oggetto campagna con placeholder definiti dalle colonne. |
| `body_template` | `str` | `Obbligatorio` | `min_length=1, max_length=200000` | Corpo campagna con placeholder; verificare ogni valore richiesto. |
| `attachments` | `list[CampaignAttachmentIn]` | `factory: list` | `max_length=100` | Allegati; controllare dimensione, MIME, autorizzazione e destinatari. |

## bulk_campaigns.BulkConfigIn

Capitolo: [bulk-settings](bulk-settings.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `min_interval_seconds` | `int` | `30` | `ge=10, le=3600` | Intervallo minimo invii in secondi; adeguare ai limiti provider. |

## bulk_campaigns.ConfirmIn

Capitolo: [campaigns](campaigns.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `confirmed` | `bool` | `Obbligatorio` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |
| `scheduled_at` | `datetime \| None` | `None` | — | Data/ora pianificazione se supportata dal flusso, verifica timezone; non prova invio. |

## client_ip.Settings

Capitolo: [proxy-trust](proxy-trust.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `source` | `Literal['peer', 'xff', 'x-real-ip']` | `'peer'` | — | Sorgente IP client: peer, xff o x-real-ip; impostare trust proxy prima. |
| `trusted_proxies` | `list[str]` | `factory: list` | `max_length=32` | CIDR/IP dei soli proxy realmente fidati; non usare rete Internet o client. |

## composition.BccPolicy

Capitolo: [composition](composition.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `allow_bcc` | `bool` | `Obbligatorio` | — | Consenso CCN al target; verificare tutte le policy applicabili. |

## composition.AudienceIn

Capitolo: [composition](composition.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `scope` | `Literal['user', 'group']` | `Obbligatorio` | — | Tipo principal user/group per distribuzione firma. |
| `principal_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID principal destinatario della firma; non username. |

## composition.SignatureIn

Capitolo: [composition](composition.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `format` | `Literal['text', 'html']` | `'text'` | — | Formato firma text/html; HTML sanificato. |
| `body` | `str` | `Obbligatorio` | `min_length=1, max_length=16000` | Corpo testo o sorgente del messaggio/firma, secondo formato. |
| `restricted` | `bool \| None` | `None` | — | Limita disponibilità firma al pubblico assegnato. |
| `audiences` | `list[AudienceIn] \| None` | `None` | `max_length=100` | Lista di utenti/gruppi destinatari, non concede lettura PEC. |

## composition.SignaturePolicy

Capitolo: [composition](composition.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `allow_personal_signatures` | `bool` | `Obbligatorio` | — | Consente firme personali nei limiti delle policy imposte. |

## composition.BodyPreviewIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `body` | `str` | `''` | `max_length=200000` | Corpo testo o sorgente del messaggio/firma, secondo formato. |
| `body_html` | `str \| None` | `None` | `max_length=200000` | Corpo HTML, sottoposto a sanitizzazione; non includere script. |
| `signature_id` | `str \| None` | `None` | `max_length=36` | ID firma disponibile/imposta; rispettare precedence e ACL. |

## composition.BindingIn

Capitolo: [composition](composition.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `signature_id` | `str \| None` | `None` | `max_length=36` | ID firma disponibile/imposta; rispettare precedence e ACL. |

## contacts.SharedSettingsIn

Capitolo: [contacts](contacts.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `Obbligatorio` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |

## contacts.ContactResolveIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `emails` | `list[str]` | `Obbligatorio` | `max_length=250` | Elenco indirizzi da risolvere, non elenco account da concedere. |

## drafts.DraftSendIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `reply_token` | `str \| None` | `None` | `max_length=128` | Token temporaneo di collaborazione/lease; non riusare fuori operazione. |

## impersonation.Begin

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `target_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID risorsa/utente bersaglio; verificare identità prima di azione sensibile. |

## impersonation.Verify

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | `min_length=32, max_length=128` | Challenge temporaneo legato all'operazione; non pubblicarlo. |
| `method` | `str` | `Obbligatorio` | `pattern='^(totp\|passkey)$'` | Metodo di verifica forte selezionato e realmente registrato. |
| `code` | `str \| None` | `None` | `pattern='^[0-9]{6}$'` | Codice monouso di verifica/recupero, non registrarlo. |
| `credential` | `dict \| None` | `None` | — | Risposta WebAuthn del dispositivo; usare client, mai inventare payload. |

## installation.ModeIn

Capitolo: [first-access](first-access.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mode` | `Literal['enterprise', 'private']` | `Obbligatorio` | — | enterprise o private: scelta iniziale permanente, owner con MFA e conferma. |
| `confirmed` | `bool` | `Obbligatorio` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |

## installation.BindIn

Capitolo: [first-access](first-access.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | `min_length=1, max_length=36` | ID casella autorizzata; usare quello restituito dalla GUI/API. |

## installation.PrefIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `push_enabled` | `bool` | `Obbligatorio` | — | Preferenza Web Push, richiede consenso browser e policy. |

## installation.BoxPrefIn

Capitolo: [preferences-reference](preferences-reference.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `dashboard_visible` | `bool \| None` | `None` | — | Mostra casella nella panoramica personale; non modifica ACL/sync. |
| `push_enabled` | `bool \| None` | `None` | — | Preferenza Web Push, richiede consenso browser e policy. |

## ldap_directory.DirectorySettings

Capitolo: [ldap](ldap.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `host` | `str` | `Obbligatorio` | `min_length=1, max_length=253` | Hostname del servizio remoto, verificare DNS, percorso rete e certificato. |
| `secondary_host` | `str \| None` | `None` | `max_length=253` | Host LDAP alternativo della stessa directory; failover solo su indisponibilità TCP iniziale. |
| `port` | `int` | `636` | `ge=1, le=65535` | Porta TCP servizio; adattare al trasporto e configurazione reale. |
| `transport` | `str` | `'ldaps'` | `pattern='^(ldaps\|starttls)$'` | ldaps TLS implicito oppure starttls; nessun LDAP in chiaro. |
| `bind_dn` | `str` | `Obbligatorio` | `min_length=1, max_length=1000` | DN account servizio LDAP read-only; no privilegi amministrativi. |
| `bind_password` | `str \| None` | `None` | `max_length=1000` | Segreto bind; omissione su update conserva quello salvato, non inserire stringa vuota. |
| `users_base_dn` | `str` | `Obbligatorio` | `min_length=1, max_length=1000` | DN radice ricerca utenti, limitare alla OU autorizzata. |
| `groups_base_dn` | `str` | `Obbligatorio` | `min_length=1, max_length=1000` | DN radice ricerca gruppi, distinto dal perimetro utenti. |
| `users_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | base=solo oggetto, level=figli diretti, subtree=intero sottoalbero utenti. |
| `groups_scope` | `str` | `'subtree'` | `pattern='^(base\|level\|subtree)$'` | Ambito ricerca gruppi base/level/subtree, non estendere senza verifica. |
| `user_filter` | `str` | `'(objectClass=user)'` | `max_length=1500` | Filtro LDAP RFC4515 degli utenti, restringere a persone autorizzate. |
| `group_filter` | `str` | `'(objectClass=group)'` | `max_length=1500` | Filtro LDAP gruppi, limitare gruppi di interesse. |
| `username_attribute` | `str` | `'sAMAccountName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo login univoco, default sAMAccountName; non cambiarlo dopo import senza piano. |
| `first_name_attribute` | `str` | `'givenName'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo LDAP nome, default givenName. |
| `last_name_attribute` | `str` | `'sn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo LDAP cognome, default sn. |
| `email_attribute` | `str` | `'mail'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo email, default mail; assicurare valore valido e univoco. |
| `group_name_attribute` | `str` | `'cn'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo nome gruppo, default cn. |
| `group_member_attribute` | `str` | `'member'` | `pattern='^[A-Za-z][A-Za-z0-9-]{0,63}$'` | Attributo membri, default member; verificare DN e struttura. |
| `sync_interval_minutes` | `int` | `0` | `ge=0, le=10080` | Minuti fra sincronizzazioni, 0 manuale; attivare dopo prova su scope limitato. |
| `nested_groups_enabled` | `bool` | `False` | — | Espande appartenenze annidate, verificare cicli e perimetro effettivo. |
| `disable_missing_users` | `bool` | `False` | — | Disabilita utenti mancanti se protezioni lo consentono; mantenere false al primo collaudo. |
| `min_sync_users` | `int` | `1` | `ge=1, le=20000` | Numero minimo utenti accettabile prima delle protezioni sync; calibrare sul perimetro. |
| `max_deletion_percent` | `int` | `20` | `ge=0, le=100` | Soglia percentuale di utenti mancanti prima del blocco, non cancellazione diretta. |
| `cache_hours` | `int` | `0` | `ge=0, le=24` | Durata cache LDAP offline 0–24 ore; 0 off, solo utenti idonei con forte auth. |
| `profile_attribute_mapping` | `dict[str, str]` | `factory: dict` | `max_length=25` | Mapping campi profilo/custom verso attributi LDAP non sensibili, max 25. |

## log_policy.Settings

Capitolo: [logging-settings](logging-settings.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `retention_days` | `int` | `0` | `ge=0, le=36500` | 0 = conservazione senza scadenza automatica; altrimenti 184–36500 giorni. Verificare obblighi e integrità prima di abilitare. |
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `host` | `str` | `''` | `max_length=253` | Hostname del servizio remoto, verificare DNS, percorso rete e certificato. |
| `port` | `int` | `6514` | `ge=1, le=65535` | Porta TCP servizio; adattare al trasporto e configurazione reale. |
| `transport` | `Literal['tls', 'tcp']` | `'tls'` | — | tls raccomandato con CA; tcp in chiaro solo su rete di gestione protetta, previa valutazione. |

## mailbox_roles.RoleIn

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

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

## messages.AssignmentRejectionIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `reason` | `str` | `Obbligatorio` | `min_length=1, max_length=1000` | Motivo rifiuto assegnazione obbligatorio, visibile a manager autorizzati. |

## messages.ReplyTokenIn

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `token` | `str` | `Obbligatorio` | `min_length=20, max_length=128` | Token tecnico temporaneo; utilizzare solo nel flusso previsto. |

## platform_extras.Settings

Capitolo: [reputation](reputation.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `reputation_enabled` | `bool` | `False` | — | Abilita classificatore locale mittenti; non è DNSBL o autenticazione PEC. |
| `reputation_allow` | `list[str]` | `factory: list` | `max_length=500` | Indirizzi/domìni consentiti; precedenza allow sopra block. |
| `reputation_block` | `list[str]` | `factory: list` | `max_length=500` | Indirizzi/domìni bloccati; può classificare nuovi messaggi non gestiti come spam. |

## platform_extras.ReputationTest

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `sender` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Mittente da classificare in dry run reputazione; nessun invio. |

## recovery.PasswordRequest

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `username` | `str` | `Obbligatorio` | `min_length=1, max_length=254` | Identificatore di autenticazione/account; non è necessariamente l'email. |

## recovery.PasswordFinish

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `code` | `str` | `Obbligatorio` | `min_length=43, max_length=43` | Codice monouso di verifica/recupero, non registrarlo. |
| `new_password` | `str` | `Obbligatorio` | `min_length=10, max_length=200` | Nuova password conforme policy, non riutilizzare temporanea. |

## recovery.MFARequest

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | `min_length=43, max_length=43` | Challenge temporaneo legato all'operazione; non pubblicarlo. |

## recovery.MFAFinish

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `code` | `str` | `Obbligatorio` | `min_length=43, max_length=43` | Codice monouso di verifica/recupero, non registrarlo. |
| `current_password` | `str` | `Obbligatorio` | `min_length=1, max_length=1024` | Password corrente per conferma sensibile; mai memorizzarla in script. |

## recovery.AdminPassword

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `new_password` | `str` | `Obbligatorio` | `min_length=10, max_length=200` | Nuova password conforme policy, non riutilizzare temporanea. |

## recovery.EmailLoginFinish

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `code` | `str` | `Obbligatorio` | `min_length=43, max_length=43` | Codice monouso di verifica/recupero, non registrarlo. |

## retirement.Choice

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `mailbox_id` | `str` | `Obbligatorio` | — | ID casella autorizzata; usare quello restituito dalla GUI/API. |
| `kind` | `Literal['ignore', 'user', 'group']` | `Obbligatorio` | — | Tipo riassegnazione proposto dal piano di ritiro; usare valori del dialog. |
| `target_id` | `str \| None` | `None` | — | ID risorsa/utente bersaglio; verificare identità prima di azione sensibile. |

## retirement.RetireIn

Capitolo: [identity](identity.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `fingerprint` | `str` | `Obbligatorio` | `min_length=64, max_length=64` | Impronta piano ritiro, protegge da cambi concorrenti; usare anteprima corrente. |
| `choices` | `list[Choice]` | `Obbligatorio` | `max_length=1000` | Scelte riassegnazione per ogni casella coinvolta; rivedere conseguenze. |
| `confirmed` | `bool` | `False` | — | Conferma esplicita dell'azione dopo verifica impatto; non bypassare. |

## security_factors.BeginTotp

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `current_password` | `str` | `Obbligatorio` | `min_length=1` | Password corrente per conferma sensibile; mai memorizzarla in script. |

## security_factors.VerifyTotp

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | `min_length=32` | Challenge temporaneo legato all'operazione; non pubblicarlo. |
| `code` | `str` | `Obbligatorio` | `min_length=6, max_length=6` | Codice monouso di verifica/recupero, non registrarlo. |

## security_factors.RemoveTotp

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `current_password` | `str` | `Obbligatorio` | — | Password corrente per conferma sensibile; mai memorizzarla in script. |
| `code` | `str` | `Obbligatorio` | — | Codice monouso di verifica/recupero, non registrarlo. |

## security_factors.ChallengeToken

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | — | Challenge temporaneo legato all'operazione; non pubblicarlo. |

## security_factors.RegistrationBegin

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `label` | `str` | `'Passkey'` | `min_length=1, max_length=100` | Nome riconoscibile del token/fattore, non il valore segreto. |

## security_factors.RegistrationFinish

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | — | Challenge temporaneo legato all'operazione; non pubblicarlo. |
| `credential` | `dict` | `Obbligatorio` | — | Risposta WebAuthn del dispositivo; usare client, mai inventare payload. |
| `label` | `str` | `'Passkey'` | `min_length=1, max_length=100` | Nome riconoscibile del token/fattore, non il valore segreto. |

## security_factors.AuthenticationFinish

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `challenge_token` | `str` | `Obbligatorio` | — | Challenge temporaneo legato all'operazione; non pubblicarlo. |
| `credential` | `dict` | `Obbligatorio` | — | Risposta WebAuthn del dispositivo; usare client, mai inventare payload. |

## security_factors.RemovePasskey

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `current_password` | `str` | `Obbligatorio` | — | Password corrente per conferma sensibile; mai memorizzarla in script. |

## strong_auth_policies.PolicyIn

Capitolo: [auth](auth.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `policy` | `PolicyName \| None` | `Obbligatorio` | — | Requisito strong auth optional/any/totp/passkey/both o eredita se ammesso; rispettare floor admin. |

## system_mail.MailSettingsIn

Capitolo: [system-mail](system-mail.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `enabled` | `bool` | `False` | — | Attiva la funzione specifica; prerequisiti descritti nel capitolo. Disabilitare non implica cancellazione dei dati. |
| `provider` | `Literal['smtp', 'exchange', 'graph', 'exo_oauth']` | `'smtp'` | — | Tipo provider email di sistema: smtp/exchange/graph/exo_oauth. |
| `graph_tenant` | `str` | `''` | `max_length=36` | UUID tenant Entra autorizzato per Graph/EXO OAuth. |
| `graph_client` | `str` | `''` | `max_length=36` | UUID applicazione registrata nel tenant. |
| `graph_secret` | `str \| None` | `None` | `max_length=500` | Client secret applicazione; conservare e ruotare protetto; non restituire. |
| `host` | `str` | `''` | `max_length=253` | Hostname del servizio remoto, verificare DNS, percorso rete e certificato. |
| `port` | `int` | `465` | `ge=1, le=65535` | Porta TCP servizio; adattare al trasporto e configurazione reale. |
| `security` | `str` | `'ssl'` | `pattern='^(ssl\|starttls)$'` | TLS implicito ssl o STARTTLS; configurare porta reale. |
| `username` | `str` | `''` | `max_length=254` | Identificatore di autenticazione/account; non è necessariamente l'email. |
| `password` | `str \| None` | `None` | `max_length=500` | Credenziale segreta; nuova configurazione richiede un valore valido. Non registrarla o esportarla. |
| `from_address` | `str` | `''` | `max_length=254` | Mittente di sistema autorizzato dal provider; non indirizzo PEC mittente di un operatore. |
| `send_new_mail` | `bool` | `False` | — | Attiva invio email per evento nuova PEC, subordinato alle preferenze/ACL. |
| `send_sync_errors` | `bool` | `False` | — | Attiva email errori sync per destinatari autorizzati. |
| `send_quota_alerts` | `bool` | `False` | — | Attiva email quota a soglia configurata per utenti autorizzati. |
| `quota_threshold_percent` | `int` | `90` | `ge=50, le=99` | Percentuale soglia quota da 50 a 99; non indica spazio host. |

## workflow.RulePreviewIn

Capitolo: [workflow](workflow.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `include_processed` | `bool` | `False` | — | Opt-in storico per includere elementi già lavorati secondo guard; default conservativo. |

## workflow.RuleConfirmIn

Capitolo: [workflow](workflow.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `expected_count` | `int` | `Obbligatorio` | `ge=1` | Numero effetti previsto dall'anteprima server; conferma esatta, non stima locale. |

## backup_jobs.PlanIn

Capitolo: [backup](backup.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `name` | `str` | `Obbligatorio` | `min_length=1, max_length=120` | Nome visualizzato e riconoscibile nel relativo elenco. |
| `groups` | `list[str]` | `Obbligatorio` | `min_length=1, max_length=len(GROUPS)` | Categorie backup ammesse da contratto; selezionare dipendenze coerenti. |
| `destination` | `Literal['local', 'download', 'mount', 's3', 'sftp', 'sharepoint', 'gdrive']` | `'local'` | — | Destinazione backup; local/download/mount/s3/sftp/sharepoint/gdrive con vincoli diversi. |
| `remote` | `str` | `''` | `max_length=64` | Alias o identificativo target remoto configurato, richiesto per destinazioni remote. |
| `path` | `str` | `''` | `max_length=1024` | Percorso relativo sicuro sul target, non assoluto o traversal. |
| `retention_days` | `int \| None` | `7` | `ge=1` | Locale 1–7 giorni e solo config; remoto giorni >=1 o null senza scadenza; download null. |
| `scheduled` | `bool` | `False` | — | Attiva pianificazione giornaliera backup; download solo manuale. |
| `hour` | `str` | `'03:00'` | `pattern='^(?:[01][0-9]\|2[0-3]):[0-5][0-9]$'` | Orario locale HH:MM backup. |
| `timezone` | `str` | `'Europe/Rome'` | `max_length=100` | Timezone IANA, esempio Europe/Rome; verificare DST. |

## password_policy.Policy

Capitolo: [password-policy](password-policy.md).

Campi dichiarati in questa classe; eventuali campi ereditati sono descritti nel modello base. Le validazioni applicative e le ACL prevalgono.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `min_length` | `int` | `10` | `ge=10, le=200, strict=True` | Lunghezza minima nuove password locali; non modifica password esistenti o LDAP. |
| `uppercase` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo lettere maiuscole nelle nuove password. |
| `lowercase` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo lettere minuscole nelle nuove password. |
| `digits` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo cifre nelle nuove password. |
| `special` | `int` | `1` | `ge=1, le=50, strict=True` | Numero minimo caratteri speciali stampabili non spazi nelle nuove password. |

## Leggere i modelli in relazione al servizio

I modelli riportano tipo, default dello schema e vincoli dichiarati; un valore opzionale può diventare obbligatorio per una determinata modalità/azione. Un modello non sostituisce i validatori incrociati e l'ACL. Esempi: `AssignmentsIn` trasmette l'insieme finale di utenti/gruppi e il servizio rivalida la lettura; `StateIn` per managed richiede conferma e nota non vuota; `PrepareIn` per campagne richiede placeholder valorizzati e limiti aggregati; `DirectorySettings` controlla host distinti, attributi e segreti; `SendIn` richiede autorizzazione, firma e allegati validi. Leggere la guida funzionale prima di usare il contratto. Non pubblicare esempi contenenti token, password o dati PEC e non usare modelli interni per simulare conferme UI. L'inventario non prova l'effettiva copertura di ogni controllo GUI; la verifica contro la versione reale resta parte del gate.

## Riferimento ai campi di risposta non modellati

Le richieste Pydantic non sono cambiate rispetto alla 0.8.0. Per i nuovi campi JSON di lista/dettaglio, stato di esecuzione e query `lang` del report vedere [API e integrazioni](api.md). Il nuovo report è una risposta binaria XLSX, non un modello JSON.
