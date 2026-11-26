# 0.4.0-rc.4 — Development release notes / Note di sviluppo

**BLOCKED / NON DISTRIBUIRE**. Baseline RC3 REV2, schema `027_impersonation`, no new dependencies or mandatory environment settings. / Nessuna nuova dipendenza o variabile obbligatoria.

# Correzioni del collaudo — 0.4.0-rc.4

Checkpoint di sviluppo del 25/11/2026, non ancora approvato per distribuzione.

## Operatività

- Quando un utente o gruppo viene ritirato, le assegnazioni storiche conservate nelle PEC gestite o inviate non compaiono più come assegnatari operativi. Restano immutati lo storico e gli altri assegnatari. Una PEC non gestita con soli assegnatari ritirati torna disponibile per lo smistamento/presa in carico secondo ACL; non viene riaperta una PEC già gestita. La lista, i dettagli, la conversazione e le API di lettura mostrano gli assegnatari correnti. Nessuna cancellazione massiva o migrazione dello storico.
- Il menu Azioni apre direttamente il dialog dedicato per assegnazione, storico e conversazione, senza caricare il lettore completo; stato, etichette, risposta, inoltro e download conservano le rispettive azioni. Nel dialog di conversazione è possibile aprire esplicitamente un messaggio correlato.
- Lettore e composer condividono il drawer ampio (max 1240 px su desktop, adattivo su mobile). Gli assegnatari sono nel tooltip informativo accessibile via hover, focus e touch, senza nominativi permanenti nelle righe; il click sull'helper non apre il messaggio.
- Ricerca globale nella sidebar: cerca sezioni e 279 voci di impostazioni in 30 gruppi, anche in inglese, senza distinzione di accenti e con sinonimi (LDAP, MFA, XFF, SMTP). Mostra solo sezioni accessibili all'utente, apre la destinazione, espande i pannelli e evidenzia il controllo quando presente. Le impostazioni condizionali o in dialog richiedono la selezione manuale del profilo/casella/modalità; il risultato conduce alla sezione e non esegue azioni. Non indicizza valori, credenziali, PEC o altri dati privati. L'indice statico va aggiornato contestualmente a ogni modifica della GUI.

## Risposte alle PEC storiche

Il mittente è estratto da un unico header From valido del messaggio originale contenuto nella busta PEC (oppure dalla EML originale non imbustata). Si usa il Message-ID originale; il mittente della busta o quello dichiarato dal client non sono fallback accettabili. Se esiste un hash EML deve corrispondere; file assenti, alterati, ambigui, e buste senza originale vengono rifiutati. Su messaggi storici privi di hash, solo chi dispone di invio completo può usare la risposta dopo lettura del file e validazione sintattica, con avviso esplicito nel composer; non si dichiara verificata l'integrità e non si fabbrica un hash storico. L'utente con permesso di sola risposta continua a richiedere l'hash originale; nessuna estensione di privilegi. Il backend rivalida origine e permessi all'invio. Rispondi a tutti esclude mittente duplicato e CCN originali. L'errore dell'utente è stato osservato, ma non sono stati ispezionati file EML privati: la causa specifica nel runtime resta da confermare.

## Collaudo

Con account/caselle sintetici: ritirare l'unico assegnatario di PEC gestita/non gestita e uno tra più assegnatari; confrontare lista, dettaglio, contatori, claim e storico. Verificare ruolo manager, accesso totale e controllato, risposta/rispondi a tutti a PEC imbustata e non, hash corretto/assente/errato, permesso sola risposta, doppia sessione e mancato accesso a PEC altrui. Verificare modali, tooltip desktop/mobile e navigazione tastiera, ricerca IT/EN con ruoli differenti e impostazioni condizionali, temi e impersonificazione read-only. Usare solo destinatari di test. Prima del deploy privato verificare schema 027, immagini esatte, backup coerente DB/EML, health e unico worker. Schema, dipendenze e variabili obbligatorie invariati. Pubblicazione bloccata fino ai gate di sicurezza, collaudo e approvazione; nessun DR integrale attestato.

---

# Acceptance fixes — 0.4.0-rc.4

Development checkpoint, 2026-11-25. Not approved for distribution.

## Workflow

- Retired users and groups are excluded from current assignments in the list, details, conversations and read APIs. Historical assignments on handled and sent mail and the audit trail are preserved. Other assignees remain. Unmanaged mail with only retired assignees becomes available for assignment/claim under existing ACLs; handled messages are not reopened. No bulk history deletion or schema migration.
- The Actions menu opens focused assignment, history and conversation dialogs rather than the full message reader. Existing state/label/reply/forward/download actions remain. Related messages open the reader only when explicitly selected.
- The composer and reader share the wide drawer (1240 px maximum on desktop, responsive on mobile). Assignee names appear in the shared accessible help tooltip on hover, focus and touch; activating it does not open the message.
- Global sidebar search indexes sections and 279 settings labels in 30 groups in Italian and English, with accent-insensitive matching and aliases (LDAP, MFA, XFF, SMTP). Results respect accessible navigation and feature flags, open the relevant page, expand disclosure panels and highlight the rendered label. Conditional/dialog-only controls may require manually selecting the mailbox, profile or mode; search navigates but never triggers actions. No configuration values, credentials, email contents or private data are indexed. Maintain the static catalogue alongside UI changes.

## Historical replies

Extract the single valid From address and original Message-ID from the nested PEC message (or unwrapped original EML), never substitute the provider envelope sender or client input. Verify an existing EML digest, reject missing/altered/ambiguous files and transport envelopes without a valid original. For pre-hash historical mail, full-send users only may reply after parsing and syntax validation; show an explicit integrity warning, never fabricate historical hashes. Reply-only authorization still requires a matching stored digest; no privilege expansion. Origin and permissions are rechecked at send time. Reply-all excludes the duplicate sender and original Bcc recipients. The actual failing private EML was not inspected, so its specific root cause is not confirmed.

## Acceptance

Use synthetic identities and mailboxes. Retire sole and multiple assignees on managed/unmanaged messages; verify history, counts, claim and ACLs. Exercise ordinary/wrapped PEC with correct/missing/mismatched hashes, reply-only/full-send and concurrent sessions. Test focused dialogs, wide composer, keyboard/touch tooltip, search in IT/EN across roles and conditional forms, themes and read-only impersonation. Use only controlled recipients. Before private deployment verify the exact images, schema 027, coherent DB/EML backup, health and one worker. Schema, dependencies and mandatory settings unchanged. Public release remains blocked on security, remaining acceptance and explicit approval; full DR is not attested.
