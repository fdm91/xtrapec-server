# Configurare una casella PEC

## Configurare e verificare una PEC

Da Caselle PEC, seleziona Aggiungi casella. Prepara indirizzo PEC, nome visualizzato, host, porte e credenziali forniti dal gestore. Non dedurre host o modalità TLS dal dominio; usa la documentazione del provider. Le porte tipiche sono IMAPS 993, SMTPS 465 oppure submission STARTTLS 587, solo se supportate. L'archivio remoto può avere credenziali distinte.

| Parametro | Indicazione |
|---|---|
| IMAP host/porta/TLS | Connessione al provider in sola lettura; certificato verificato |
| SMTP host/porta/TLS | Invio autenticato, distinta configurazione |
| Username/password | Identità provider, segreto conservato cifrato |
| Accesso | Totale o controllato in modalità aziendale |
| Prima sincronizzazione | Tutte gestite, fino a data, nessuna gestita |

Testa entrambe le connessioni prima di salvare. Un test IMAP positivo non prova l'invio SMTP; un test SMTP positivo non prova consegna PEC. Configura cartelle/archivio solo dopo aver identificato le cartelle effettive. Verifica la casella e i grant prima di attivare il worker. Monitora snapshot, contatori, errori e spazio; non resettare UID o cancellare volumi per risolvere un errore.

## Sospensione e riattivazione

Disabilita da amministratore quando devi sospendere nuove sincronizzazioni e accessi senza perdere lo storico. Conferma l'azione, controlla le code e le attività in corso; conserva configurazione e dati. Riattiva dopo aver verificato credenziali e connettività. La disabilitazione non è eliminazione del contenuto sul provider. Non eseguire cancellazioni definitive basandoti sulla richiesta originale di progetto: usa solo operazioni supportate dalla versione, con backup e verifica del loro effetto.

Vedi [cartelle IMAP](imap.md), [permessi](identity.md) e [diagnostica](troubleshooting.md).


## Campi del modulo (validazione backend)

| Campo | Default / limite |
|---|---|
| Nome | 1–120 caratteri |
| Descrizione | opzionale, max 2000 |
| Indirizzo | email valida, PEC effettiva da verificare |
| Modalità | `shared` / `controlled`, default shared |
| Host IMAP/SMTP | 3–253 caratteri, hostname provider |
| Porte | 1–65535, default 993 e 465 |
| Sicurezza | `ssl` / `starttls`, default ssl per entrambi |
| Cartella IMAP primaria | `INBOX` |
| Credenziali SMTP uguali | `smtp_same_credentials`; altrimenti username/password SMTP obbligatori |
| Intervallo polling | 120 s, 60–86400 s |
| Attiva | true; sospendere finché non pronta |
| Prima sincronizzazione | `all`, `until_date`, `none` obbligatorio; data solo per until_date |
| Cartelle aggiuntive | massimo 200, non duplicare primaria |

La data di prima sync usa IMAP INTERNALDATE nel fuso Europe/Rome. Le opzioni vengono fissate quando si crea la casella. Evita di impostare intervalli molto bassi per decine di caselle: osserva latenza worker e limiti del gestore.

## Parametri — MailboxIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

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

## Parametri — MailboxUpdate

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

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

## Collaudo di una nuova casella con provider reale

Predisponi una casella di prova autorizzata. Registra indirizzo, hostname IMAP/SMTP, porte e modalità TLS specifiche del provider; verifica credenziali applicative se richieste. Non riutilizzare password account XtraPEC. Nel form crea casella e lascia il worker fermo finché non hai scelto modalità, grant e import storico. Il test connessione può richiedere i parametri salvati o quelli del form secondo la funzione: rileggi i valori effettivi e l'esito separatamente. Non dedurre che un bind IMAP riuscito provi anche SMTP. Individua cartella primaria e Sent dal provider, verifica eventuali cartelle aggiuntive, poi avvia sync. Controlla prima acquisizione, assenza duplicati al secondo ciclo, contatori e una PEC test autorizzata; invia solo una risposta/PEC controllata dopo aver verificato i permessi. Verifica ricezione originale e ricevute, non il solo stato SMTP.

## Ciclo di vita: scelta della modifica

Rinominare conserva ID e storico. Sospendere sincronizzazione evita nuove acquisizioni ma non è cancellazione e non sostituisce una revoca di accessi. Nascondere da Panoramica è una preferenza personale amministrativa. Disattivare la casella interrompe l'uso e mantiene dati secondo il flusso previsto. Eliminare definitivamente richiede valutazione di obblighi, relazione con backup, campagne, assegnazioni e originali; prima identificare l'esatta casella e una copia recuperabile. Non eseguire cancellazione in caso di quota piena, credenziali scadute o cartella errata: correggi la causa. Verifica dopo riattivazione che la sync prosegua dal proprio stato senza duplicare la storia.

## Retention IMAP e ripristino (candidata privata 0.8.3)

Solo admin: Conservazione PEC sul provider nelle impostazioni della casella e nel dettaglio della singola PEC. La casella deve aver completato la sincronizzazione; la policy è off per default. Configura giorni, esamina l'anteprima e conferma con TOTP/passkey; 0 comprende tutte le PEC già sincronizzate. Il journal mostra stato e ripristino con quota verificata. Non attivare senza i prerequisiti descritti in [Retention IMAP](imap.md); disabilitare non ripristina le PEC già cancellate.
