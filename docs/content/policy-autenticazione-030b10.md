> **Aggiornamento beta.11:** per gli amministratori il requisito di almeno un fattore forte è sempre imposto dal server ed è mostrato come readonly, non come opzione da disabilitare. Le policy di altri utenti e gruppi restano configurabili.

# Policy MFA e passkey — beta.10

**Funzionalità sviluppata nei sorgenti; non collaudata in browser HTTPS su account LDAP reali.** L'amministratore apre **Policy autenticazione forte** dalla sezione identità/utenti.

## Modalità

- **Facoltativa** (`optional`): per i non amministratori non impone fattori aggiuntivi; per gli amministratori resta comunque obbligatorio almeno un fattore forte.
- **TOTP oppure passkey** (`any`): è sufficiente uno dei fattori registrati.
- **TOTP obbligatorio** (`totp`): impone il secondo passo OTP.
- **Passkey obbligatoria** (`passkey`): impone la verifica WebAuthn con origine HTTPS corretta.
- **TOTP e passkey** (`both`): richiede **entrambi i fattori** nello stesso accesso; non basta averli soltanto registrati.

Le regole **globali**, **per utente** e **per gruppo** si combinano senza consentire a una regola più permissiva di indebolire una più restrittiva. Gruppi LDAP e locali attivi vengono considerati tramite le rispettive appartenenze. Le autorizzazioni sono verificate anche nel backend a ogni richiesta: non basta nascondere i controlli nella UI.

## Iscrizione ai fattori e prevenzione del blocco

Un account che non possiede il fattore richiesto entra nel percorso di **configurazione limitata**: non può aprire le PEC finché non completa la registrazione. Se la policy richiede due fattori, il login include due sfide indipendenti; i codici TOTP rispettano la protezione anti-replay esistente. Per registrare TOTP è richiesta la password corrente; per gli utenti LDAP il server verifica la password tramite bind LDAP anziché confrontarla con un hash locale.

L'API rifiuta modifiche restrittive che lascerebbero **tutti** gli amministratori senza i fattori necessari. Prima di applicare una policy obbligatoria ai gruppi, verificare almeno un amministratore con fattori registrati e testare la ri-autenticazione da una seconda sessione. Le modifiche ai requisiti possono imporre il nuovo login agli utenti già connessi.

## Sicurezza e API

Le passkey richiedono un RP ID e una origine HTTPS coerenti; non disabilitare WebAuthn su HTTP pubblico. La rimozione dell'ultimo fattore richiesto viene bloccata. Le modifiche delle policy generano eventi audit.

API amministrative: `GET/PUT /api/v1/auth/policies`; `PUT /api/v1/auth/policies/users/{id}`; `PUT /api/v1/auth/policies/groups/{id}`. Payload: `{"policy":"optional|any|totp|passkey|both"}` (scegliere **un** valore, non una stringa composta). Cookie di sessione, CSRF e ruolo Admin obbligatori per le modifiche. **Non sono state verificate** sessioni reali e autenticazione LDAP/WebAuthn end-to-end nella beta.10.
