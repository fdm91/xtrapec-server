# Collaudo e limiti della versione

## Checklist di accettazione

| Area | Prova attesa | Esito richiesto |
|---|---|---|
| Installazione | Nuovo DB integrato e/o esterno, migrator e health | PASS per topologia distribuita |
| Compatibilità | Schema precedente su clone → `036_rule_run_reports` | PASS, dati/EML/chiave conservati |
| Identità | Locale, LDAP TLS, MFA, passkey e reset | PASS con browser/provider reali applicabili |
| ACL | Accesso totale/controllato, grant negativi, API e download | Nessuna fuga fra utenti/caselle |
| PEC | IMAP, cartelle, SMTP, ricevute e tentativi incerti | PASS con casella e destinatari autorizzati |
| Workflow | Assegnazioni, regole, firme, campagne, lock | PASS e audit verificato |
| Backup | Copia completa + restore isolato | PASS con hash e RPO/RTO misurati |
| Operatività | Risorse, code, log, notifiche, mobile | PASS entro limiti del profilo |
| Sicurezza | Scansione immagini effettive, hardening e review | Nessun finding bloccante irrisolto |
| Documentazione | IT/EN, commit, versione online, esempi validati | PASS prima di GitHub/Docker Hub |

Registra versione, commit, digest, ambiente, timestamp, evidenza e limiti per ciascuna prova. PASS SQLite o fixture browser non prova PostgreSQL, provider e browser reali. Non trattare test storici come esito di questa versione. La QA della release candidata è distinta dal collaudo della propria installazione.

## Stato

Questa documentazione copre il sorgente 0.8.2, non certifica che sia una release stabile o pubblicata. Sono necessari collaudo dei Compose adattati, revisione schermata per schermata, sicurezza e approvazione esplicita prima della distribuzione pubblica. Non inviare dati reali nella demo o su istanze non approvate. I manuali delle versioni precedenti restano consultabili quando pubblicati come snapshot revisionati.

## Collaudo editoriale della guida operatore

Su installazione di prova della versione esatta, eseguire il tutorial con account distinti e dati sintetici: login/cambio password, ricerca e filtri, dettaglio/EML, risposta e bozza, smistamento, presa in carico, ricevute, campagna (se abilitata), notifiche e audit. Verificare non solo pulsanti esistenti ma esiti consentiti/negati e recupero da errori. In 0.8.2 aggiungere rifiuto assegnazione e anteprima/applicazione storico; non provarli in 0.7.1. Acquisire screenshot autentici IT/EN solo con dati sintetici. Registrare per ogni capitolo versione, ruolo, test e discrepanze; se un comportamento non è dimostrato, non approvare. La generazione HTML e la verifica dei sorgenti non sostituiscono il collaudo UI reale, provider, sicurezza o restore. Mantenere anteprima privata; il gate pubblico è fail-closed.

## Verifica specifica REV2

Il manutentore riferisce collaudo della candidata 0.8.2 REV2. Conservare il report effettivo e gli ID delle immagini prima di attestare i gate; i risultati locali precedenti erano 37 test mirati superati e uno saltato per dipendenza LDAP assente. I numeri previsti dal runner non sono esiti effettivi. In laboratorio provare rifiuto di PEC con Risposta ma non gestita, gruppo con due membri, sola lettura negata, lease attiva negata, nuovo assegnatario, badge manager diretto/gruppo e rimozione per retention; verificare anteprima zero, report XLSX, annullamento e risultati parziali. Verificare che non siano stati creati invii aggiuntivi. La conferma dell’autore non certifica da sola tutti i gate pubblici, commit o digest registry.
