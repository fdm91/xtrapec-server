> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

## Beta.27 — Leggibilità dei backup

Il nome del piano e il conteggio categorie sono separati; espandere Contenuto del backup per la lista completa. Destinazione/profilo e ora/fuso su righe distinte. Archivio operazioni: nome/data, operazione, stato e dimensione distinti. Dettaglio usa label/valori, lista categorie, hash ed errore a capo, durata e dimensione non disponibili mostrate con trattino. Nessun cambio a job, schema o retention.

---

## Beta.25 — Registro log e syslog

Sezione espandibile Amministrazione > Registro log e syslog: 0 o 184–36500 giorni, default 0; conferma esplicita, retention del solo audit. Configura host, porta, trasporto TLS o TCP, esegui test prima di salvare. In Monitoraggio e integrità vedi stato, data ultimo controllo/invio, arretrato e ultima scadenza; nessun tile DB. Donazioni esclusivamente footer statico del progetto, nessun campo admin. I nuovi inserimenti amministratori in gruppi/permessi/assegnazioni vengono bloccati con avviso informativo. Caselle disabilitate arancio. Consulta sicurezza e roadmap per vincoli e backup.

> **0.3.0-beta.24 — Development preview.** Caselle: pulsante rosso Disabilita accanto a Test connessioni con modal; Abilita primario, modifica immediata separata dal form. Utenti, Gruppi, Ruoli PEC in ordine; tabella membri compatta. Donate me separato e statico dell’autore FDM91, nessun campo di configurazione. Reputazione: verifica indirizzo con le liste in bozza senza salvarle. Exchange OAuth2 richiede token Bearer e TLS.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: casella PEC Disabilita solo admin, stop nuovi sync e nascondi workspace. Elenco gruppi con Modifica locale, Utenti assegnati e Permessi separati; LDAP directory-managed; ruoli Utente/Admin per nuovi valori, legacy conversione esplicita. Indirizzo IP client: peer o XFF con proxy attendibili effettivi (NPM e web), test prima del salvataggio; non fidarsi di reti client. X-Real-IP solo se il proxy sovrascrive il vero IP. Reputazione mittenti e donazioni: allow/block esatte, no cancellazione; link HTTPS opzionale. Exchange Online (OAuth2 SMTP), configurare Tenant/Client/secret, SMTP.SendAsApp, service principal e mittente autorizzati.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

In Amministrazione > Impostazioni sessioni impostare 1–43200 minuti di durata assoluta ordinaria; si applica ai nuovi accessi. Mostra Ricordami e Preseleziona Ricordami sono separati e off di default. Il Ricordami, se consentito e scelto, dura 30 giorni anche quando la durata ordinaria è inferiore. Disabilitarlo revoca le sessioni persistenti. Usare con cautela su PC condivisi; non elimina MFA. L’email di accesso usa la coda del servizio email di sistema abilitato, non SMTP PEC.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Utenti e gruppi: modelli di ruolo per casella, matrice a sei diritti, anagrafica LDAP/locale e revoca cache. Gestire da Ruoli PEC e Permessi. [Guida completa](identita-ruoli-030b16.md).

### Novità beta.13 — caselle e archivio IMAP

## Beta.14 — Mappatura cartelle e riconciliazione etichette

Cartelle IMAP e archivio esterno ora usano card condivise con padding. Per etichette auto-generate dalla beta.13 a nome completo, il manager può ricollegare fino a 500 messaggi indicizzati per operazione, senza alterare gli UID o gli EML. Le etichette colorate sono modificabili da Etichette e regole; vedi [Etichette e filtri](etichette-filtri-030b14.md).

Le cartelle del server principale si rilevano con `LIST` e si mappano su INBOX, Sent o posta ricevuta con etichetta; l'archivio PEC a pagamento è una connessione IMAP separata (massimo una per PEC). Vedasi [la guida cartelle](cartelle-imap-archivio-030b13.md).

### Beta.12: utenti, quote e preferenze (24/11/2026)

- In **Utenti e gruppi > Elenco utenti**, aprire **Azioni** su una riga per **Modifica**, **Permessi**, **Disattiva** o **Riattiva**. **Permessi** apre un modal con le autorizzazioni per singola casella. Le identità LDAP rimangono amministrate dalla directory. L'owner non si può disattivare.
- L'autenticazione forte mostrata nel modal è quella **effettiva**: l'utente normale è facoltativo senza policy, l'amministratore ha sempre un fattore forte e le policy possono imporre TOTP, passkey o entrambi a utenti/gruppi.
- In **Amministrazione > Quote e spazio caselle PEC**, **Verifica quote IMAP** richiede al worker l'aggiornamento del provider (stati in attesa/verifica/supportato/non supportato/errore). Le card casella mostrano l'ultimo snapshot, non una quota stimata. Il pulsante non opera se il worker non viene eseguito.
- La configurazione **SMTP e notifiche** contiene solo impostazioni operative essenziali. Ogni utente decide in **Preferenze** quali email ricevere (nuove PEC, assegnazioni, errori, soglie quota), poi abilita/disabilita email nuove PEC e assegnazioni per ciascuna PEC autorizzata; le impostazioni globali di invio del sistema prevalgono.
- Quando una PEC è ad accesso controllato, le email dei messaggi arrivano solo ai veri assegnatari con accesso. **Segna tutte come lette** in Notifiche modifica solo quelle visibili e autorizzate. Gli originali EML non cambiano.
- **Stato:** beta.12 preparata e verificata localmente su SQLite, non testata su provider/VM PostgreSQL o nel browser; non deployata automaticamente.


---

> **Beta.11 (nuova organizzazione):** SMTP e notifiche, policy di autenticazione e attivazione campagne sono in Amministrazione, non in Caselle PEC. Gli utenti locali si modificano e disattivano tramite Azioni. La nuova autorizzazione **Invii massivi** va concessa separatamente per utente o gruppo e casella. [Guida completa](interfaccia-audit-030b11.md).

## Beta.10 — Campagne e policy di accesso

Nella nuova sezione [Invii massivi](invii-massivi-030b10.md) l'amministratore abilita esplicitamente il modulo e regola il ritmo degli invii. Le [policy MFA e passkey](policy-autenticazione-030b10.md) si applicano globalmente, per utente e per gruppo. Implementate nei sorgenti, non ancora collaudate in produzione.

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Guida amministrativa

**0.3.0-beta.3:** amministratori possono cambiare descrizione e parametri della casella preservando credenziali non modificate; identità IMAP non modificabile dopo l'acquisizione dei cursori storici. Disponibili regole AND/OR/NOT e MFA TOTP per admin; passkey configurabili solo con RP ID e origine HTTPS è ancora da verificare sul browser. [Guida](nuove-funzioni-030b2.md).


**Amministrazione 0.3.0-beta.1:** i filtri e il rilevamento busta PEC sono disponibili senza nuove tabelle; il worker rimane singolo e la policy iniziale UID non cambia. L’eventuale reindicizzazione storica è esplicitamente opzionale e richiede backup e worker spento. Per ogni feature sono **obbligatori IT+EN e documentazione**. [Guida](pec-originale-localizzazione-030.md).


## Bootstrap e utenti

L'amministratore iniziale viene creato al primo avvio attraverso `BOOTSTRAP_ADMIN_EMAIL` e `BOOTSTRAP_ADMIN_PASSWORD`; dopo il primo accesso e la verifica dell'account, rimuovere questi valori dall'ambiente. Il sistema supporta per ora **utenti locali** e quattro ruoli di base: admin, manager, operator e readonly. LDAP, gruppi e permessi custom sono in roadmap.

La scheda `Utenti e ruoli` consente la creazione di account con password iniziale di almeno 12 caratteri e l'attivazione/disattivazione. Evitare account condivisi.

## Caselle PEC

Dalla voce `Caselle PEC`, aggiungere nome, indirizzo PEC, hostname/porta e autenticazione IMAP/SMTP. Solo SSL/TLS e STARTTLS sono ammessi. Le password vengono cifrate nel database con Fernet; il possesso del dump DB senza la chiave non è sufficiente per decifrarle. Limitare l'accesso al contenitore e alla chiave.

Selezionare la modalità:

- **Accesso totale (`shared`)**: tutti gli utenti espressamente autorizzati alla casella possono leggere tutti i suoi messaggi.
- **Accesso controllato (`controlled`)**: l'amministratore o l'utente con permesso di gestione visualizza la coda e assegna a un operatore; quest'ultimo vede solo le PEC assegnate e le proprie PEC inviate.

I permessi `lettura`, `invio` e `gestione` si configurano per ciascun utente e ciascuna casella. Gli utenti senza concessione esplicita non ricevono accesso. Le operazioni sono verificate dalle API.

## Prima importazione

Scegliere **tutti**, **solo fino a una data inclusa** o **nessuno** come gestiti prima del salvataggio. La classificazione è storica e si applica soltanto agli UID presenti al momento della prima selezione IMAP. [Dettagli](prima-sincronizzazione.md).

## Operatività e manutenzione

La periodicità di polling è impostata per casella (`poll_seconds`, minimo 60). Il worker è volutamente **single-instance** nella 0.2.0: non scalarlo in repliche parallele. Controllare errori di sincronizzazione e log, usare test di connessione IMAP/SMTP, monitorare i volumi per non esaurire lo storage EML.


## Regole ed etichette 0.2.0

Manager e amministratori autorizzati alla casella possono definire etichette e pattern di smistamento automatico. Il matching usa sottostringhe, senza esecuzione di regex non controllate. Le regole si applicano solo ai nuovi messaggi.

## Token API

Solo gli amministratori possono generare e revocare token: assegnare la casella e il privilegio minimo necessario (`read`, `download`, `send`). I segreti sono mostrati una sola volta, non vengono salvati in chiaro.


## Beta 0.3.0-beta.4: utenti e gruppi LDAP

Consultare [Utenti, gruppi, LDAP e passkey](identita-gruppi-ldap-030b4.md). Permessi per utente o gruppo e casella; LDAP con TLS verificato, sync manuale e owner non declassabile.

## Beta.5 — etichette e permessi

Consultare [Operazioni PEC](operazioni-pec-030b5.md). Cambi stato ed etichette richiedono permessi per singola casella.

## Beta.6 - permessi ricercabili e audit

Vedere [Interfaccia e azioni](interfaccia-azioni-030b6.md). Il pannello casella mostra i grant utenti/gruppi correnti e ricerca lato server; export audit filtrato per utente e caselle autorizzate. Seguire sempre il contratto CSS interno.

## Beta.7 — menu contestuali e audit download EML

Le operazioni singole/massive utilizzano lo stesso endpoint `/api/v1/messages/batch/actions`, senza bypass dei permessi. La nuova esportazione originale ZIP è limitata a 50 EML/100 MiB, verifica ACL preventiva e registra audit per EML più evento aggregato. [Guida](azioni-massive-030b7.md).


## Beta.15 — Personalizzazione e Design Policy

In Amministrazione > Personalizzazione, subito sopra Preferenze, l'admin può caricare/ripristinare un logo sidebar (PNG/JPEG/WebP, 1 MiB, 1600×600, statico). Il footer resta XtraPEC con versione e Developed by FDM91.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.


- [Tema globale, login e LDAP in Amministrazione](pec-avanzata-030b18.md)

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

Per verificare le ACL di un operatore, usare [Impersona utente](impersonificazione-040rc3.md), con nuova conferma TOTP/passkey e modalità di sola consultazione.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

Firme della casella: admin o manager della specifica casella possono creare, distribuire a tutti o a utenti/gruppi selezionati e imporre le firme. Le cinque azioni sensibili richiedono nuova verifica forte; nessuna policy MFA individuale per admin. Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: azioni amministrative

Verificare TOTP o passkey immediatamente dopo avere scelto Impersona, Reset password, Reset MFA, Disattiva o Elimina. I dati richiesti appaiono solo dopo MFA; prova monouso max 90 secondi. Comunicare password temporanee tramite canale sicuro; l’utente dovrà cambiarle al prossimo accesso.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1

### Creazione e modifica
In Regole, selezionare la casella controllata gestita dall'operatore. Azioni → Modifica compila la stessa card di creazione, intitolata Modifica regola, e porta il focus alla sezione. Aggiungi condizione AND/OR, negazione, gruppi, priorità e azioni sono disponibili anche in modifica. Salva modifiche conserva l'identità della regola; Annulla esce dalla modifica. I campi obbligatori e la validazione server rimangono invariati. La descrizione testuale in anteprima e nella lista usa gli articoli e gli operatori localizzati, con parentesi solo per rendere evidente la logica. Una regola con NOT(AND) significa che non tutte le condizioni devono essere vere, non che tutte devono essere false.

La condizione Dimensione messaggio accetta valore e unità B, KB, MB o GB. Il valore viene convertito in un numero intero di byte; 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Gli operatori sono uguale (`equals`), maggiore (`gt`), inferiore (`lt`), maggiore o uguale (`gte`) e inferiore o uguale (`lte`). Le soglie e gli operatori già salvati non cambiano significato; i dati API restano byte, senza unità UI. L'Admin attivo e autorizzato è un destinatario valido delle regole storiche; la policy delle assegnazioni manuali non cambia.

## Esegui ora
1. In Azioni della regola selezionare Esegui ora. Per impostazione predefinita le PEC già assegnate, gestite, spam o risposte sono protette; l'opzione di inclusione è esplicita. Ricevute tecniche e risposta in corso restano escluse. Il worker combinato deve essere attivo.
2. Calcola anteprima esamina solo l'archivio inbound della casella selezionata. La progress bar indica esaminate/totale iniziale; il numero interessate cresce durante la scansione. Il totale è una fotografia iniziale: eliminazioni concorrenti possono ridurre le PEC esaminate. Non vengono modificate PEC, assegnazioni o stati durante l'anteprima. Nessun impatto: completamento automatico, avviso e nessuna conferma. Un'anteprima con risultati è in attesa di conferma, con scadenza di 30 minuti.
3. Conferma applicazione richiede il conteggio esatto e mantiene i controlli ACL, regola e stato di ciascuna PEC. L'esecuzione mostra modificate, saltate, fallite, avanzamento sul totale interessato. Le modifiche già confermate restano valide se si annulla l'esecuzione. Gli errori attesi su una PEC sono isolati mediante savepoint; gli errori globali interrompono il job. Le PEC cambiate o mancanti vengono saltate. Non si inviano PEC o notifiche massive.
4. Stato in fondo a destra: in corso (blu), completata (verde), con avvisi/errori (ambra), fallita (rosso), in attesa, in coda, annullata o scaduta. Il badge contiene sempre testo. L'annullamento dell'anteprima non modifica le PEC. Il worker ripara anche le anteprime 035 rimaste pronte a zero risultati; un job già confermato legacy non riceve un report ricostruito.
5. Scarica report Excel compare per le nuove esecuzioni confermate e terminate. File XLSX nativo con Riepilogo ed Esiti, ID esecuzione/regola/casella, contatori, orari UTC, ID PEC, esito, motivazione e codice. Comprende le PEC non elaborate dopo annullamento/arresto. Nessun corpo, allegato, oggetto o indirizzo mittente/destinatario. Le stringhe sono celle di testo, non formule. I report sono generati su richiesta, non condivisi tramite URL pubblico, accessibili solo all'autore del job con i permessi correnti richiesti sulla casella. Download registrato in audit. Scadenza dei job terminali dopo sette giorni; nessun nuovo archivio permanente dei report. Scaricare prima della scadenza e trattare il file come dato riservato.

## Rifiuta assegnazione
In In arrivo → Azioni della singola PEC (oppure nel lettore), l'assegnatario diretto unico, o un membro dell'unico gruppo assegnato, può scegliere Rifiuta assegnazione. Casella controllata, diritto effettivo di lettura, account attivo non Read Only, PEC non gestita e senza lease attivo (dalla 0.8.2 anche con risposta già registrata). Non è più necessario il permesso generale di modifica del workflow; non si concedono altri diritti. Motivazione obbligatoria (max 1000 caratteri); la PEC torna da assegnare. Il motivo è cifrato in audit e consultabile dai manager autorizzati. Se più principal indipendenti sono assegnati, il ritiro resta del manager. L'impersonificazione in sola lettura non autorizza scritture.




## Aggiornamento 0.8.2

In modalità aziendale, dopo il rifiuto di un'assegnazione, la PEC rimane non gestita e da assegnare. Nella lista In arrivo (anche Da assegnare) e nel dettaglio Admin e utenti con permesso effettivo di gestione della casella controllata vedono il badge rosso **Rifiutata** al posto di Non assegnata. Passare il mouse, usare Tab o toccare il badge per leggere il nome dell'operatore (nome visualizzato attuale, altrimenti username storico) e il motivo. Lo storico azioni resta disponibile anche per motivazioni lunghe. Il nome e la motivazione sono testo, non HTML. Gli operatori ordinari non ricevono il campo, neppure via API; valgono i permessi effettivi dell'identità impersonata in consultazione. Caselle condivise, modalità privata, ricevute tecniche, inviate, PEC già gestite/spam e assegnazioni presenti non mostrano il badge. Una nuova assegnazione, presa in carico o modifica esplicita degli assegnatari lo rimuove; regole di sola etichetta/stato non invalidano il rifiuto. Un nuovo rifiuto visualizza il motivo più recente. Se si torna allo stato non gestita senza riassegnazione, può ricomparire. Non è uno stato workflow aggiuntivo; i filtri e i contatori Da assegnare non cambiano. Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.
