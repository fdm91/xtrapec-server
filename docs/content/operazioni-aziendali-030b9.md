> **Aggiornamento beta.13:** la terminologia "Archivio" presente sotto descrive una vecchia sottocartella dello **stesso account IMAP**, non un archivio PEC esterno. Le nuove versioni distinguono sottocartelle inbound, Sent e [archivio IMAP con account separato](cartelle-imap-archivio-030b13.md). Conserviamo il dettaglio storico per la compatibilità delle migrazioni.

# Operazioni aziendali — XtraPEC 0.3.0-beta.9

> **Stato: beta di sviluppo non installata e non approvata per la produzione.** La compilazione completa React/TypeScript/Vite, il ripristino PostgreSQL+EML e l'integrazione con server PEC e Active Directory reali **non sono stati verificati**. Non abilitare questi moduli su caselle critiche prima delle prove previste nella guida upgrade.

## Cartelle IMAP Sent e archivi

In **Caselle PEC → Impostazioni → Cartelle IMAP aggiuntive** l'amministratore può aggiungere una cartella remota come `Sent` o `Archivio/2026`, scegliere `Posta inviata (provider)` o `Archivio`, una politica per gli storici (`all`, `until_date`, `none`) e attivare il polling. **Le cartelle aggiuntive sono disabilitate per default.** La stringa del nome cartella deve coincidere con quella del provider; discovery automatica e mapping speciale IMAP non sono presenti.

Ogni cartella mantiene `UIDVALIDITY`, `next_uid`, snapshot e data dell'ultima scansione **indipendenti**. La INBOX continua a usare il proprio cursore già esistente. Importazione read-only (`BODY.PEEK[]`), conservazione degli EML originali, link delle posizioni IMAP e deduplicazione per SHA-256 sull'identico contenuto MIME. Una PEC inserita in Sent viene visualizzata nella posta inviata come **«Importata da IMAP»**, non come confermata consegnata. Le ricevute PEC continuano a essere rilevate in ingresso, senza verifica crittografica. La deduplicazione storica rispetto a vecchi EML già presenti prima di questa versione non è garantita finché non hanno un hash registrato; nessuna reindicizzazione distruttiva è automatica.

In caso di errore o cambio `UIDVALIDITY`, la cartella conserva il cursore e riporta un errore: **non eliminare la cartella per risolverlo**. Disabilitarla, verificare lato provider e usare «Rivalida cartella in sola lettura». La rivalidazione toglie il blocco soltanto se la cartella esiste ed è nella medesima generazione UID. Con `UIDVALIDITY` diverso è necessario un piano di recupero con verifica manuale: nessun reset silenzioso.

## Assegnazioni multiutente e a gruppi

In una casella **Accesso controllato**, un manager può aprire una PEC in arrivo e scegliere più utenti e/o gruppi nella sezione **Assegnatari PEC**. Il selettore ricerca sul server i soli principal già autorizzati alla casella, senza scaricare l'intera directory. Il salvataggio sostituisce atomicamente l'elenco; un assegnatario non autorizzato causa rifiuto dell'intera operazione.

Le API ricalcolano i permessi in ogni accesso a elenchi, dettagli, EML, allegati e notifiche. Un gruppo disattivato oppure la cui autorizzazione alla casella è revocata non dovrebbe più concedere accesso tramite la normale ACL di casella. La vecchia assegnazione a un solo utente è compatibile; il nuovo modello ha due tabelle dedicate e conserva le vecchie colonne. Un manager può creare una **regola** che assegna un messaggio a **un gruppo** anziché a un utente, mantenendo condizioni AND/OR/NOT e filtro su messaggi nuovi.

## SMTP amministrativo e notifiche

Da **Caselle PEC → SMTP amministrativo e notifiche** configurare host, porta, SSL/TLS oppure STARTTLS, mittente, username, password e soglia quota. È un servizio **separato dagli SMTP PEC**. Password e configurazione non vengono inviate in chiaro nelle risposte API. La configurazione è inizialmente disabilitata. Dopo il salvataggio è disponibile una email di prova all'indirizzo dell'amministratore autenticato.

È possibile abilitare separatamente email per nuove PEC/assegnazioni, errori di sincronizzazione e quote. Si rispettano le preferenze personali delle notifiche e i controlli delle caselle. Gli eventi vengono accodati su database con chiave di deduplicazione e un **solo tentativo SMTP**: l'elemento passa a `attempting` prima della connessione, poi a `sent` oppure `unknown`. Se la risposta del server è incerta **non viene effettuato il retry automatico**, per evitare email duplicate; verificare la coda dalla dashboard. Per robustezza, usare un solo worker, come nel deployment esistente.

**Non ancora disponibili:** recupero password via email, integrazione Exchange/Graph e Web Push browser, oltre a gestione HA/concorrenza dei worker.

## Quote IMAP e soglia

In **Caselle PEC** la tabella «Quote e spazio caselle PEC» mostra le ultime misurazioni memorizzate e le caselle sopra soglia. In **Impostazioni casella** è possibile richiedere la lettura quota puntuale. Se SMTP amministrativo e avvisi quota sono attivi, il worker controlla le caselle attive ogni circa 30 minuti e può inviare avvisi giornalieri agli amministratori attivi che hanno abilitato gli errori. `QUOTA` non supportato viene mostrato come tale: non come spazio libero al 100%. Il valore si basa sulla risposta del provider, non sul volume EML locale.

## Directory LDAP — protezioni aggiuntive

Nella configurazione LDAP sono disponibili la risoluzione ricorsiva di gruppi annidati (limitata in profondità, con protezione cicli), la disattivazione **opzionale** degli account LDAP mancanti senza eliminare audit, un numero minimo di utenti attesi e un limite percentuale alle perdite di utenti/gruppi prima di bloccare la sincronizzazione. Prima di abilitare scheduling e disattivazione su una directory grande, misurare il numero atteso per la BaseDN e impostare soglie conservatrici; servono test su AD reale e filtri reali. La password degli utenti LDAP **non è in cache**.

## API introdotte

| Metodo | Percorso sotto `/api/v1` | Funzione |
|---|---|---|
| GET/POST | `/mailboxes/{id}/folders` | Elenco e creazione delle cartelle aggiuntive |
| PATCH | `/mailboxes/{id}/folders/{folder_id}` | Attiva/disattiva cartella |
| POST | `/mailboxes/{id}/folders/{folder_id}/revalidate` | Rivalidazione read-only, senza reset cursore |
| GET | `/mailboxes/{id}/quota` | Interroga la quota remota e aggiorna lo snapshot |
| GET | `/mailboxes/quota/summary` | Riepilogo quote registrate (admin) |
| GET | `/mailboxes/{id}/assignable-principals` | Ricerca server-side utenti e gruppi autorizzati |
| GET/PUT | `/messages/{id}/assignments` | Lettura/sostituzione multi-assegnatari, con ACL e audit |
| GET/PUT | `/system-mail/settings` | Lettura sicura e configurazione SMTP di sistema (admin) |
| POST | `/system-mail/test` | Email di test all'amministratore autenticato |
| GET | `/system-mail/outbox` | Stato degli ultimi 100 invii amministrativi |

L'endpoint precedente `PATCH /messages/{id}/assign` resta disponibile per compatibilità.

## Migrazione e ripristino

`009_enterprise_ops` segue `008_ldap_schedule`. Introduce nuove tabelle e colonne senza riscrivere gli UID della INBOX, gli EML, gli identificativi e la chiave Fernet. Le nuove cartelle sono opt-in; SMTP di sistema e disattivazione automatica LDAP restano disabilitati fino alla configurazione esplicita. Prima dell'upgrade fermare solo il worker, sospendere invii, verificare i mount dello stack `xtrapec`, salvare backup DB+EML e testare il restore in isolamento. **Non usare `docker compose down -v`, prune o downgrade Alembic automatici**. Il ritorno a un rilascio precedente richiede ripristino **coerente** di DB, EML e immagini precedenti, mantenendo la stessa Fernet key.
