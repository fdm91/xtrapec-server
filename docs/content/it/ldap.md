# Directory LDAP e LDAPS

## Configura la directory

In Amministrazione → Configurazione LDAP prepara host e porta, TLS/LDAPS con CA attendibile, bind account a privilegi minimi, BaseDN utenti e gruppi, filtri, mappature attributi e pianificazione. Verifica l'unicità del login e della mail. In Active Directory usa normalmente `sAMAccountName` per username, `givenName` e `sn` per nome/cognome, `mail` per email, se realmente popolati. Esempio BaseDN `OU=People,DC=example,DC=invalid`; esempio filtro utenti `(&(objectCategory=person)(objectClass=user))`, da adattare e restringere. Non copiare i DN nel filtro senza escaping.

Non usare un account Domain Admin. Testa raggiungibilità e certificato, salva le impostazioni, avvia una sync manuale su un ambito di prova e confronta utenti, gruppi e appartenenze. Verifica login, identità disabilitata, gruppi annidati e rimozione membership nel proprio ambiente. Il bind non prova l'intero mapping. Configura failover solo con server equivalenti e certificati verificati. La cache credenziali è opzionale, non sostituisce il fattore forte e non deve mascherare un rifiuto esplicito. Non abilitare TLS non verificato.

## Novità di 0.8.0: test LDAP

Salva prima la configurazione. Testa connessione LDAP esegue il bind sui parametri salvati, senza sincronizzare. L'esito è generico e auditato; per verificare BaseDN, filtri, attributi e membership serve una sincronizzazione di prova e un login effettivo.

## LDAP primario e secondario
In Amministrazione → Configurazione LDAP impostare il nome DNS o IP del primario, per esempio `dc01.example.org`, e facoltativamente `dc02.example.org` come secondario. Non includere `ldap://`, `ldaps://`, porta o percorso nel campo host: trasporto e porta sono campi separati (LDAPS 636 oppure StartTLS 389). Entrambi gli endpoint devono appartenere alla stessa directory, condividere scope, credenziali e configurazione TLS, e avere certificati validi per i rispettivi nomi. Conservare i nomi DNS quando necessario alla validazione TLS. Il secondario viene scelto soltanto quando la connessione TCP iniziale al primario non riesce; un bind negato o un errore TLS non autorizza un nuovo tentativo sul secondario. Login e sincronizzazione utilizzano lo stesso selettore. La cache offline, se già abilitata e consentita, si considera solo se tutti gli endpoint configurati sono irraggiungibili. Nessuna abilitazione automatica della cache. Verificare autenticazione, sync, certificati e failover su directory di test.


## Riferimento parametri

| Campo | Valore predefinito / significato |
|---|---|
| Host / host secondario | hostname senza schema o porta, distinti |
| Trasporto / porta | LDAPS / 636; STARTTLS se configurato |
| Bind DN | account servizio limitato alla ricerca |
| Users BaseDN / Groups BaseDN | perimetri distinti, obbligatori |
| Scope utenti / gruppi | `base`, `level`, `subtree` (default subtree) |
| User filter | `(objectClass=user)`; restringere secondo directory |
| Group filter | `(objectClass=group)` |
| Username / nome / cognome / email | `sAMAccountName`, `givenName`, `sn`, `mail` |
| Nome gruppo / membri | `cn`, `member` |
| Intervallo sync | 0 manuale; fino a 10080 minuti |
| Nested groups | false; verificare espansione su ambiente reale |
| Disabilita utenti mancanti | false; attivare solo dopo simulazione e conteggi |
| Minimo utenti sync | 1, fino a 20000 |
| Massimo cancellazioni | 20% di default, 0–100; protezione da scope errato |
| Cache ore | 0, massimo 24, soggetta ai vincoli di sicurezza |
| Mapping profilo | max 25 voci, campi custom e profilo; attributi sensibili rifiutati |

Non modificare contemporaneamente BaseDN, filtri e disabilitazione utenti: confronta prima conteggi con la directory. Imposta soglie ragionevoli e salva le evidenze di test. Password del bind non restituita dalle API.

## Parametri — DirectorySettings

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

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

## Esempio Active Directory circoscritto

Valori sintetici da sostituire con quelli approvati dal gestore directory: host `dc1.example.invalid`, secondario `dc2.example.invalid` facoltativo, LDAPS 636, Bind DN `CN=svc-xtrapec,OU=Service Accounts,DC=example,DC=invalid`, BaseDN utenti `OU=PEC-Test,DC=example,DC=invalid`, BaseDN gruppi `OU=PEC-Groups,DC=example,DC=invalid`, scope subtree. Il bind account necessita lettura limitata, non Domain Admin. Filtro utente di esempio `(&(objectClass=user)(objectCategory=person))`, gruppo `(objectClass=group)`. Valida i filtri sulla directory con strumenti autorizzati prima dell'import e limita le OU; non importare account servizio o amministratori indiscriminatamente.

Mappa `sAMAccountName`, `givenName`, `sn`, `mail`, gruppi `cn` e membership `member`; scegli altri attributi solo se presenti e univoci. Profilo facoltativo: `telephoneNumber` per phone, `mobile` per mobile, indirizzo se utile; non mappare password, chiavi, attributi LAPS o segreti. Configura sync manuale (0), cache 0, nested groups disabilitati salvo necessità, disable missing false. Imposta min_sync_users e max_deletion_percent in base a popolazione reale: sono protezioni da import anomali, non una licenza per eliminazioni. Salva, verifica bind e sincronizzazione manuale; controlla elenco, gruppi, login, grant effettivi con due utenti. La sincronizzazione non concede automaticamente accesso PEC solo perché l'utente è importato. Dopo baseline stabile configura intervallo e, solo dopo verifica, eventuale disattivazione mancanti. Per failover testa perdita di raggiungibilità primaria in lab; non presumere che credenziali errate o errori applicativi causino failover. Un cambio configurazione può invalidare cache LDAP: conserva un owner locale funzionante.

## Testa connessione LDAP nella 0.8.0

Salva prima configurazione e credenziali. Il pulsante Testa connessione LDAP usa la configurazione salvata, effettua bind con TLS verificato e restituisce esito generico. Non sincronizza, non prova i BaseDN/filtri o le password degli utenti, non espone il segreto bind. Verifica poi separatamente sincronizzazione e login con identità di test. Se il test fallisce, non cambiare filtro alla cieca: prima controlla DNS, porta, TLS, CA e bind.


## Completezza della sincronizzazione

La sincronizzazione richiede una ricerca LDAP paginata completa, con esito positivo e controllo di paginazione su ogni pagina. Referral, risultati incompleti, DN duplicati e risposte senza controllo bloccano la riconciliazione senza applicare modifiche. I referral automatici sono disabilitati anche durante il bind: nessuna credenziale viene inoltrata a host non configurati. Se la directory restituisce riferimenti ad altri naming context, restringere BaseDN e filtri a un ambito servito dal primario/secondario. Verificare anche la paginazione dei gruppi numerosi su una directory di prova.


## Review pre-stable concorrenza

Ulteriore review pre-stable della concorrenza: registrazioni Web Push serializzate rispetto alla configurazione centrale e alle altre registrazioni; la sostituzione del binding sessione/chiavi scarta i job pendenti/in tentativo precedenti. LDAP riconcilia soltanto uno snapshot di configurazione e sync ancora corrente sotto lock di riga; una sync più recente o modifica della configurazione invalida i risultati remoti obsoleti. Un errore SMTP o database dopo il commit del tentativo restituisce l'identificatore persistito e un esito incerto, senza reinvio automatico; le evidenze confermate sono conservate, lo stato viene persistito quando il database è disponibile.
