# Identità, ruoli PEC e sicurezza — beta.16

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

## In arrivo e caselle offline

L'apertura ordinaria di In arrivo seleziona Da gestire; scegliere Gestite o Tutti gli stati per recuperare storico. Spam resta una classificazione separata; Inviate mantiene stati consegna e non workflow. Nessun indicatore Letti/Non letti per PEC: consultazione non muta lo stato, ma resta auditata come `message.read`. I dati storici della tabella `message_reads` restano intatti, non vengono più aggiornati. Le notifiche in-app mantengono i loro stati propri. Panoramica: Caselle, Messaggi in arrivo, Da gestire, Gestite; il KPI Caselle offline appare solo quando esiste almeno una casella attiva e leggibile con almeno 3 accessi IMAP principali consecutivi falliti. Clic apre Caselle filtrate. Connessione/login/SELECT primaria in sola lettura sono il controllo; un SELECT riuscito azzera la serie, anche se un errore di importazione o archivio si verifica dopo. Errori SMTP, quote, LDAP, parsing e cartelle aggiuntive non determinano offline della casella primaria. Il worker persiste il contatore; la GUI aggiorna il riepilogo ogni 30 secondi quando visibile. Il dato non prova lo stato SMTP e non è una sonda in tempo reale a worker fermo.

## API esterne

Token con scope indipendenti `read`, `download`, `send`, `manage` e lista caselle. Il nuovo scope manage autorizza stato, assegnazioni multiple, associazione/rimozione etichette, amministrazione etichette e regole nelle sole caselle autorizzate. Le operazioni su etichette condivise richiedono scope su tutte le caselle coinvolte. Ogni richiesta verifica token, scadenza/revoca e amministratore creatore attivo. Audit identifica il token senza segreto. Non è un token di amministrazione globale, né abilita utenti, LDAP, impostazioni o campagne. Gli scope precedenti non acquisiscono automaticamente manage. API UI: `GET/POST /api/v1/mailbox-roles`, `PUT/DELETE /api/v1/mailbox-roles/{id}`; grant con `role_id`, `can_download`, `can_workflow`; `POST /api/v1/users/{id}/revoke-ldap-cache`. Per scollegare un modello inviare `role_id: null` esplicitamente; ometterlo conserva il modello esistente. `read_filter` PEC non è più supportato (422); usare `state=unmanaged|managed|spam`. Consultare OpenAPI locale per payload.

## Rilascio

Migrazione additiva `015_identity_roles_health`, senza toccare UID, EML, storico o grant esistenti. La beta è una preview di sviluppo: test SQLite e fixture UI non sostituiscono build Vite, PostgreSQL, LDAP/IMAP/SMTP e collaudo browser. Prima dell'upgrade leggere la guida e provare backup+restore su clone.
