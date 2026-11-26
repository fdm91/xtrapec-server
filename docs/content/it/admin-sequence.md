# Configurazione iniziale amministratore

## Prima sessione

Apri HTTPS privato, usa bootstrap solo su database nuovo, registra TOTP o passkey. Verifica un secondo fattore o percorso di recupero autorizzato e una sessione separata prima di chiudere la prima. Seleziona Privato/Aziendale (permanente). Non abilitare LDAP prima di avere owner locale funzionante. Rimuovi bootstrap env dopo verifica senza cambiare chiave/DB; ricreazione programmata solo dopo aver salvato YAML e verificato account.

## Sequenza di configurazione (Amministrazione)

| Ordine | Sezione | Valore iniziale raccomandato | Verifica |
|---|---|---|---|
| 1 | [Policy password](password-policy.md) | Minimo adeguato (es. 16 caratteri), complessità compatibile | Crea/reset account test e cambio obbligatorio |
| 2 | [Durata sessioni](session-policy.md) | 480 min o policy organizzativa, Ricordami off | Login e revoca sessione |
| 3 | [Policy autenticazione forte](auth.md) | Registrare fattori prima di imporli | Owner/operatore in sessioni separate |
| 4 | [Indirizzo IP client](proxy-trust.md) | peer finché catena proxy verificata | Test IP reale e spoofing |
| 5 | [Registro log e syslog](logging-settings.md) | retention 0 fino ad approvazione, TLS | Evento sintetico nel collector |
| 6 | [SMTP e notifiche](system-mail.md) | Disabilitato finché provider testato | Email sistema singola |
| 7 | [Configurazione LDAP](ldap.md) | Solo aziendale, scope test, cache e disable missing off | Sync manuale e login |
| 8 | [Utenti e gruppi](identity.md) | Account non-admin, ruoli per casella | Test allow/deny |
| 9 | [Caselle PEC](mailboxes.md) | Una casella test, worker off | IMAP/SMTP TLS e storico |
| 10 | [Permessi composizione](composition.md) | CCN secondo policy, firme solo se necessarie | Anteprima e invio di prova |
| 11 | [Regole, etichette](workflow.md) | Regola disattivata/ambito test prima di applicare | Esiti e audit |
| 12 | [Invii massivi](bulk-settings.md) | Disabilitato inizialmente | Campagna sintetica e quota |
| 13 | [Notifiche Web Push](push-settings.md) | Off finché policy e HTTPS approvati | Consenso e revoca browser |
| 14 | [Reputazione mittenti](reputation.md) | Disabilitato fino a liste validate | Dry run allow/block |
| 15 | [Backup](backup.md) | Chiave separata, remoto verificato, restore off | Ripristino clone |
| 16 | [Tema/logo](branding.md) | Preset xtrapec, tema system | Contrasto e sessione separata |
| 17 | [Monitoraggio e quote](monitoring.md) | Worker avviato solo dopo smoke | Heartbeat, code e spazio |

Le sezioni disponibili dipendono da modalità, ruolo e feature. I toggle funzionali non sostituiscono i prerequisiti infrastrutturali. Salva in fondo a ciascuna sezione e rileggi il valore effettivo; un test non salva e un salvataggio non certifica un provider. Se una policy blocca l'owner, non disabilitare MFA in SQL: usa recupero approvato e verifica audit.

## Accettazione con profili separati

Crea identità sintetiche Admin, Manager, Operatore e lettore; assegna gruppo e casella controllata, un messaggio non assegnato e uno assegnato. Verifica che il lettore senza grant non legga né scarichi nemmeno conoscendo l'ID. Verifica invio, sola risposta, claim e gestione secondo matrice. Controlla revoca sessione e diritto dopo modifica gruppo. In privato, verifica un utente per casella e owner globale. Conserva risultati senza credenziali o PEC reali. Passa poi al [collaudo produzione](production-checklist.md).

## Scheda di configurazione da compilare localmente

Per ciascuna sezione annota responsabile, valore attuale (solo non segreti), motivo, modifica proposta, verifica e criterio di ritorno. Esempio: directory LDAP limitata a OU di collaudo, sincronizzazione manuale, cache 0 e disabilitazione mancanti off; test bind, import di due identità, membership, login e accesso a una sola casella, poi pianificazione. Se l'import non restituisce la popolazione attesa, fermati e correggi il filtro invece di abilitare disabilitazione automatica. Per policy MFA conserva almeno una sessione owner e un fattore funzionante. Per provider di posta sistema e PEC usa account distinti e test singoli; non abilitare campagne per provare SMTP. In caso di errore ripristina la singola impostazione verificata e registra l'esito: le azioni già committate, come invii o cambi di assegnazione, non vengono annullate da un toggle.

## Collaudo ruoli minimi

Definisci un admin di test, manager, operatore invio, operatore sola risposta, lettore senza download e utente estraneo. Usa due caselle e due gruppi, uno accesso totale e uno controllato. Verifica prima accesso previsto, poi diniego su ID, export e mutazioni, quindi revoca gruppo/sessione e ripeti. In Personal usa owner e gli account associati secondo limiti della modalità; non tentare di riprodurre gruppi aziendali. Controlla che le preferenze di notifica non superino ACL e che le nuove firme obbligatorie non siano aggirabili dal default personale.
