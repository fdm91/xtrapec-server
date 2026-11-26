# Interfaccia, audit e autorizzazioni — beta.11

Questa guida descrive la nuova organizzazione del Workspace e delle pagine amministrative. Le modifiche sono **presenti nei sorgenti beta.11**, non equivalgono al collaudo visivo su server/browser.

## Navigazione e amministrazione

**Workspace:** Panoramica, In arrivo, Inviate, Bozze, Rubrica, Caselle PEC, Invii massivi (solo per chi ha autorizzazione), Registro audit. Le operazioni giornaliere rimangono qui.

**Amministrazione:** Utenti e gruppi, configurazioni generali, SMTP e notifiche, attivazione globale invii massivi e intervallo, policy autenticazione forte, quote e diagnostica. La policy per gli amministratori è sempre almeno un fattore forte; in tabella compare un badge non modificabile invece di un selettore fuorviante. I controlli per gli altri utenti/gruppi continuano ad applicarsi in cumulo.

## Utenti locali

Nella pagina Utenti e gruppi, ricerca e paginazione server-side; scegliere **Azioni → Modifica** per cambiare nome, cognome, username, email e ruolo globale, oppure **Azioni → Disattiva/Riattiva**. I campi delle utenze LDAP non si editano manualmente. L'owner e l'amministratore corrente non si possono disattivare tramite Azioni; le protezioni backend anti-lockout restano attive. Nessun grant casella implicito alla creazione.

## Registro audit

Aprire Registro audit. I filtri frequenti sono Dalla data, Alla data e Tipo evento; scegliere **Filtri avanzati** per mittente, destinatario, oggetto, ID messaggio, operatore (admin) e caselle. Premere **Cerca** per applicare tutti i criteri, **Azzera filtri** per il reset, **Esporta CSV** per il report autorizzato. Aprire **Dettagli** su un evento per ID, IP e metadata tecnici. La pagina mostra soltanto audit che il backend autorizza per l'utente.

## Caselle, mittenti e quota

La card di una casella mostra l'occupazione IMAP usando l'ultimo snapshot disponibile se il provider supporta IMAP QUOTA. La barra può essere assente e NON indica zero utilizzo. I mittenti con alias di trasporto `posta-certificata@...` vengono mostrati senza il suffisso spurio, privilegiando il mittente effettivo. Se il mittente corrisponde a un contatto nella **rubrica personale**, compare il nome salvato. Il contenuto dei file EML originali non cambia.

## Invii massivi per utente/gruppo

Nella gestione permessi della specifica casella, attivare `Invii massivi` **oltre al permesso di invio ordinario** per l'utente/gruppo selezionato; i grant già esistenti NON ereditano questa capacità. La nuova pagina Workspace offre dati campagna, destinatari (testo/CSV/XLSX) e contenuto oggetto/corpo separati, quindi anteprima e bozza. L'amministratore deve abilitare globalmente le campagne da Amministrazione. Revocare il grant toglie l'accesso a API e blocca la coda del mittente al controllo successivo.

## Coerenza visiva

Titoli semplici nelle card, padding del contratto condiviso, bottone primario soltanto per l'azione prevalente, secondary per navigazione, danger per disattivare o cancellare, filtri avanzati progressivi, tabella con scroll a larghezze piccole. Tutte le nuove UI devono riusare `UiPanel`, `UiField`, `UiActionBar`, `tokens.css`, `components.css`, design system v1.1 e gate automatico. La rimozione completa del CSS legacy è un intervento ancora da completare con QA browser.
