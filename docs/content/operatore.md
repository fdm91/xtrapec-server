> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

## Beta.25 — Notifiche e ricerca

La X rimuove una notifica dal pannello; Elimina tutte rimuove tutte le notifiche proprie attualmente autorizzate, non soltanto la pagina. Segna tutte come lette rimane disponibile. Pagine da 25, contatori server e aggiornamento; non cancella PEC, audit o code email/push. Le ricerche usano lo stesso campo con lente; nessun Donate me nelle impostazioni.

> **0.3.0-beta.24 — Development preview.** Le caselle disabilitate vengono nascoste e sospese mantenendo storico e permessi; la riattivazione è amministrativa. Donate me non cambia funzionalità o accessi. Le ricevute storiche richiedono evidenze esterne reali; i tentativi incerti non vengono reinviati.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: tolte presa visione personale e filtro solo caselle offline, stato condiviso Da gestire/Gestite invariato. Caselle disabilitate scompaiono e accessi negati. Rubrica: suggerimenti a sinistra e distacco mobile. Web Push: prompt facoltativo se abilitato, Non ricordarmelo più per account; riattiva in Preferenze > Notifiche > Notifiche Web Push. Invii massivi nascosti quando off.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

Sicurezza contiene Protezione account (password locale), Autenticazione a più fattori e Sessioni attive. La lista mostra la sessione corrente, browser dichiarato, IP della connessione (può essere del proxy), orario di accesso e scadenza. Aggiorna, termina una sessione diversa o tutte le altre; Esci termina quella corrente. La revoca è server-side alla richiesta successiva. Password LDAP nella directory. Se Ricordami è disponibile, selezionarlo solo su dispositivo personale: cookie 30 giorni senza salvare password, MFA invariata. Notifica email a login completato se configurata la posta di sistema.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** In arrivo apre Da gestire. Gestite/Tutti gli stati sono filtri espliciti. L’apertura PEC non cambia stato; Caselle offline appare soltanto dopo tre tentativi primari falliti e scompare al recupero. [Guida completa](identita-ruoli-030b16.md).

### Messaggi inviati — beta.13

## Beta.14 — Filtri etichetta, colori e posta

In arrivo e Inviate hanno filtri server-side per etichetta, presenza/assenza etichette, mittente, destinatario, oggetto e, per Inviate, origine provider/XtraPEC. Vedi [Etichette e filtri](etichette-filtri-030b14.md).

La vista **Inviate** include la cartella Sent sincronizzata dal provider; gli invii storici non vengono attribuiti a utenti XtraPEC e non hanno stato gestita/non gestita. L'autore viene mostrato solo per invii realmente effettuati tramite XtraPEC.

### Beta.12: utenti, quote e preferenze (24/11/2026)

- In **Utenti e gruppi > Elenco utenti**, aprire **Azioni** su una riga per **Modifica**, **Permessi**, **Disattiva** o **Riattiva**. **Permessi** apre un modal con le autorizzazioni per singola casella. Le identità LDAP rimangono amministrate dalla directory. L'owner non si può disattivare.
- L'autenticazione forte mostrata nel modal è quella **effettiva**: l'utente normale è facoltativo senza policy, l'amministratore ha sempre un fattore forte e le policy possono imporre TOTP, passkey o entrambi a utenti/gruppi.
- In **Amministrazione > Quote e spazio caselle PEC**, **Verifica quote IMAP** richiede al worker l'aggiornamento del provider (stati in attesa/verifica/supportato/non supportato/errore). Le card casella mostrano l'ultimo snapshot, non una quota stimata. Il pulsante non opera se il worker non viene eseguito.
- La configurazione **SMTP e notifiche** contiene solo impostazioni operative essenziali. Ogni utente decide in **Preferenze** quali email ricevere (nuove PEC, assegnazioni, errori, soglie quota), poi abilita/disabilita email nuove PEC e assegnazioni per ciascuna PEC autorizzata; le impostazioni globali di invio del sistema prevalgono.
- Quando una PEC è ad accesso controllato, le email dei messaggi arrivano solo ai veri assegnatari con accesso. **Segna tutte come lette** in Notifiche modifica solo quelle visibili e autorizzate. Gli originali EML non cambiano.
- **Stato:** beta.12 preparata e verificata localmente su SQLite, non testata su provider/VM PostgreSQL o nel browser; non deployata automaticamente.


---

> **Beta.11:** la voce Invii massivi appare nel Workspace solo con il diritto specifico sulla casella. Registro audit dispone ora di filtri avanzati espandibili e dettagli evento. Mittenti nella rubrica privata mostrano il nome salvato. [Guida UI](interfaccia-audit-030b11.md).

## Beta.10 — Invii massivi personalizzati

Un gestore autorizzato può creare una bozza di campagna, validare CSV/XLSX/testo e placeholder, avviare una PEC distinta per destinatario e scaricare il report: [Guida invii massivi](invii-massivi-030b10.md). Il modulo non viene avviato automaticamente dopo upgrade.

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Guida operatore

**0.3.0-beta.3:** i destinatari A/CC/CCN sono chip; allegati fino a 5 file da 20 MB e 100 MB complessivi; paginazione di liste e caselle; le card in Panoramica aprono i filtri relativi. [Guida](nuove-funzioni-030b2.md).


**0.3.0-beta.1:** quando il messaggio contiene una busta PEC riconosciuta, XtraPEC visualizza il corpo di `postacert.eml` direttamente nel dettaglio. Le ricevute tecniche sono nascoste inizialmente dalla Inbox (toggle per mostrarle) e, negli invii, il riquadro ricevute è chiuso per impostazione predefinita. Filtro inviati per stato *Consegnata*, date e ricerca nel corpo indicizzato. [Guida operativa](pec-originale-localizzazione-030.md).


Accedere tramite la UI, selezionare la casella dal filtro e aprire un messaggio. La vista mostra mittente, destinatari, oggetto, testo e allegati. Il download di EML/allegati viene registrato nell'audit.

## Messaggi in arrivo

- `Da gestire`: la mail è ancora nel flusso di lavorazione.
- `Gestita`: uno stato interno impostato manualmente da un operatore autorizzato o automaticamente solo per lo storico iniziale, se scelto dall'amministratore.
- `Spam`: etichetta manuale, non è presente un classificatore antispam avanzato in questa preview.

La lettura è tracciata per operatore. Non viene modificato il flag IMAP sul provider. In modalità ad accesso controllato, gli assegnatari vedono solo i messaggi assegnati e i gestori possono smistare la coda.

## Invio

L'operatore abilitato può comporre un messaggio di testo, allegare fino a 5 file, gestire A/CC/CCN, salvare una bozza oppure inviare. La sezione Posta inviata mostra `submitted` dopo risposta positiva del server SMTP. **Non** equivale a una ricevuta di accettazione o consegna PEC. La 0.2.0 presenta ricevute tecniche osservate e scaricabili, ma **non ne verifica la firma digitale**: controllare sempre i documenti del provider. Vedi [Bozze e workflow](operativita-020.md).

## Preferenze

Selezionare modalità chiara, scura o sistema; la preferenza di lingua viene memorizzata (l'interfaccia italiana è prioritaria, la traduzione completa inglese non è ancora terminata). Cambiare la propria password nella schermata Preferenze.

### FIX2 — Paginazione Rubrica e compatibilità passkey

La Rubrica ora include la navigazione paginata dei risultati (**25 contatti per pagina**) usando il conteggio totale restituito dall'API. Questa modifica completa il controllo già previsto senza aggiungere nuove diciture: le etichette di paginazione già presenti sono verificate in italiano e inglese. Nel modulo WebAuthn gli identificativi in JSON sono rappresentati come stringhe Base64URL fino alla conversione in dati binari prima della chiamata al browser. Le risposte di autenticazione vengono codificate rispettando anche l'offset di eventuali viste `Uint8Array`.

**Regressione:** test TypeScript isolato strict e simulazione API browser WebAuthn in `node scripts/test_webauthn_encoding.mjs` superati. La compilazione completa `npm run build` e l'autenticazione con passkey reale su HTTPS devono ancora essere confermate dall'installazione di collaudo. Il backend e il database non cambiano.


## Beta.4 — utenti, gruppi e passkey

Consultare [Identità, gruppi, LDAP e passkey](identita-gruppi-ldap-030b4.md). Il permesso operativo dipende dalla singola casella e dalle appartenenze ai gruppi. Passkey: accedere tramite origine HTTPS corrispondente al RP ID configurato.

## Beta.5 — azioni PEC

Vedere [Operazioni PEC](operazioni-pec-030b5.md) per nota obbligatoria, etichette condivise, storico e selezione multipla.

## Beta.6 - azioni, HTML e conversazioni

Vedere [Interfaccia PEC e audit](interfaccia-azioni-030b6.md). Pannello Azioni per riga, selezione da una PEC, etichette leggibili, corpo HTML sanificato e storico degli stati Da -> A.

## Beta.7 — azioni dirette e download massivo

[Guida azioni dirette/massive](azioni-massive-030b7.md): lo stato non gestito e lo spam si applicano subito dal menu di riga; la gestione mantiene la nota obbligatoria in un solo dialog. Selezionando più PEC appare «Azioni massive». Scarica fino a 50 EML autorizzati in un ZIP.


## Beta.15 — Personalizzazione e Design Policy

Card e filtri avanzati adottano padding e gap condivisi; il selettore colore delle etichette è compatto. Il logo sidebar può essere personalizzato dall'admin; l'attribuzione ufficiale resta nel footer a destra.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.


- [PEC avanzata e presa visione personale](pec-avanzata-030b18.md)

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

La [vista di impersonificazione amministrativa](impersonificazione-040rc3.md) è distinta dalla sessione reale dell’operatore; non modifica PEC o notifiche e i log identificano l’amministratore.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

Filtri in dialog, grafici compatti e azioni dirette nel lettore. Una bozza nuova non viene creata dalla sola apertura. Le firme disponibili e obbligatorie sono calcolate lato server. Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: cambio password, statistiche e firme

Al primo login con password assegnata da un amministratore o dopo un reset amministrativo, completare MFA se richiesta e scegliere una password personale diversa prima di accedere alle PEC. In Panoramica, hover/focus sui grafici mostra i conteggi. Le firme obbligatorie non sono modificabili in Personalizzazione.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.


## Aggiornamento 0.8.1


In In arrivo → Azioni della singola PEC (oppure nel lettore), l'assegnatario diretto unico, o un membro dell'unico gruppo assegnato, può scegliere Rifiuta assegnazione. Casella controllata, diritto effettivo di lettura, account attivo non Read Only, PEC non gestita e senza lease attivo (dalla 0.8.2 anche con risposta già registrata). Non è più necessario il permesso generale di modifica del workflow; non si concedono altri diritti. Motivazione obbligatoria (max 1000 caratteri); la PEC torna da assegnare. Il motivo è cifrato in audit e consultabile dai manager autorizzati. Se più principal indipendenti sono assegnati, il ritiro resta del manager. L'impersonificazione in sola lettura non autorizza scritture.




## Aggiornamento 0.8.2

In modalità aziendale, dopo il rifiuto di un'assegnazione, la PEC rimane non gestita e da assegnare. Nella lista In arrivo (anche Da assegnare) e nel dettaglio Admin e utenti con permesso effettivo di gestione della casella controllata vedono il badge rosso **Rifiutata** al posto di Non assegnata. Passare il mouse, usare Tab o toccare il badge per leggere il nome dell'operatore (nome visualizzato attuale, altrimenti username storico) e il motivo. Lo storico azioni resta disponibile anche per motivazioni lunghe. Il nome e la motivazione sono testo, non HTML. Gli operatori ordinari non ricevono il campo, neppure via API; valgono i permessi effettivi dell'identità impersonata in consultazione. Caselle condivise, modalità privata, ricevute tecniche, inviate, PEC già gestite/spam e assegnazioni presenti non mostrano il badge. Una nuova assegnazione, presa in carico o modifica esplicita degli assegnatari lo rimuove; regole di sola etichetta/stato non invalidano il rifiuto. Un nuovo rifiuto visualizza il motivo più recente. Se si torna allo stato non gestita senza riassegnazione, può ricomparire. Non è uno stato workflow aggiuntivo; i filtri e i contatori Da assegnare non cambiano. Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.
