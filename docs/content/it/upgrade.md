# Aggiornamenti e rollback

## Gate prima di ogni aggiornamento

Non promuovere una versione senza QA, scansione immagini, note di rilascio, documentazione IT/EN verificata per commit esatto e relativa versione online. La documentazione non equivale ad approvazione applicativa. Leggi migrazioni, dipendenze, cambi compatibilità e limiti. Per 0.8.2 lo schema atteso è `036_rule_run_reports`. Non sostituire immagini o usare `latest` sulla base di questa sola pagina.

## Procedura

1. Inventaria versione attiva, ID/digest immagini API/web/DB, schema Alembic, volumi, reti, variabili e risorse; non stampare segreti. Mantieni lo stesso progetto e topology.
2. Verifica le immagini candidate su host separato, con regressioni e upgrade su clone PostgreSQL coerente. Conserva backup DB+EML+chiave, prova il restore e definisci finestra.
3. Blocca nuove richieste, completa/ferma job e worker secondo procedura, esegui backup finale. Verifica che nessun writer resti attivo.
4. Applica solo il Compose di upgrade revisionato e i riferimenti immagini approvati, senza pull imprevisto. Esegui migrator e controlla codice 0 e schema; non saltare migrazione. Avvia API/web senza worker, verifica login, ACL, lettura, EML, impostazioni e UI.
5. Riattiva worker solo dopo autorizzazione; verifica sync, code, esiti incerti e servizi esterni. Registra evidenze e torna ad accesso ordinario.

## Rollback

Prima della migrazione, ritornare ai riferimenti precedenti può essere sufficiente se nessuno stato è cambiato. Dopo una migrazione o scritture della nuova versione, un cambio tag non è rollback garantito. Ripristina su target coerente DB, EML e chiavi pre-cutover con immagini compatibili; valuta eventuale perdita delle operazioni avvenute dopo il backup e riconcilia invii. Non eseguire downgrade Alembic improvvisato, `down -v` o re-encryption. Vedi [recovery](recovery.md) e [collaudo](acceptance.md).


## Prima di aggiornare
Identificare versione effettiva, modalità, immagini/digest, schema Alembic, progetto, volumi e mount reali, risorse, worker e code. Leggere note specifiche, verificare manifest/checksum e gate documentale. Non usare il nuovo template per sovrascrivere YAML esistente. Conservare configurazione/chiavi esatte. Preparare finestra, sospendere nuovi invii, verificare lease/job/SMTP incerti, fare backup coerente dopo freeze e prova restore su clone isolato. Rehearsal migrazione sul clone, confronto conteggi e byte/hash originali, audit e ACL; mantenere vecchi volumi protetti. Non usare `down -v`, prune o downgrade automatico.

## Cutover
Solo dopo esito PASS e autorizzazione, usare immagini approvate esatte e stesso mapping di volumi. Avviare migrator e API/web senza worker, verificare schema previsto, health, modalità, UI e PEC autorizzate, MFA, permessi e ricevute. Riattivare un solo worker dopo smoke test; osservare sync e test invio controllato. Conservare log privati, non caricare dati PEC. Non cambiare chiavi/reti senza motivazione approvata.

## Rollback
Se errore, bloccare nuove scritture e invii; non fare retry SMTP alla cieca. Rollback applicativo solo se compatibilità documentata; se schema cambiato, ripristinare DB+EML coerenti e chiavi originali in volumi separati, immagini precedenti esatte e verificare offline. Riconciliare invii e scritture successivi al backup prima di riaprire traffico. Ripristino dati non annulla PEC già spedite. Consultare [backup](backup.md).

## Migrazione e compatibilità di 0.8.2 REV2

| Versione di origine | Percorso da collaudare su clone |
|---|---|
| 0.7.1 / `034_password_change_required` | 034 → 035 → 036, conservare stop_processing false per regole preesistenti |
| 0.8.0 / `035_rule_runs` | 035 → `036_rule_run_reports`: quattro colonne operative e tabella `rule_run_results` |
| 0.8.1 / `036_rule_run_reports` | Schema invariato; verifica migrator e applicazione esatta REV2 |

Le migrazioni sono additive; non riscrivono PEC o EML e non richiedono nuove chiavi. Non eseguire downgrade manuale. Concludere/annullare job storici, verificare esiti SMTP incerti, mantenere mapping volumi, chiave e configurazione effettivi. I backup applicativi escludono job/report temporanei; il decoder accetta schema 035 e precedenti compatibili. Prima del freeze verificare backup coerente e prova restore. Un eventuale ritorno a 0.8.1 con schema 036 non richiede downgrade, ma deve essere verificata la compatibilità di scritture e configurazione; non è garanzia di rollback sicuro.

## Riferimenti operativi

[Versioni, tag e canali](release-channels.md) · [Messa in produzione e controlli](production-checklist.md)

## Decisioni durante il cutover

Rileva versione effettiva, schema, modalità, ID/digest API/web/DB, volumi e mapping correnti. Leggi release notes e manuale di destinazione. Conserva copia privata YAML/env/chiavi e backup coerente recente, verifica ripristino e migrazione su clone; confronta byte EML e dati preesistenti secondo il piano. Pianifica finestra e blocca nuovi invii, campagne, backup e job. Gli esiti SMTP incerti richiedono riconciliazione prima di cambiare versione; non trasformarli in pending. Arresta solo writer interessati dopo verifica stato; conserva originali. Aggiorna riferimenti immagini coerenti con manifest e schema, senza pull indiscriminato o cambio volume. Avvia DB/migrator/API/web senza worker, controlla exit0/schema/health, login, visibilità, lettura, firme e funzioni modificate; poi riattiva worker previsto e prova un ciclo autorizzato.

Se migrate fallisce, conserva log e DB; non usare stamp o downgrade arbitrario. Se il nuovo schema è già scritto, tornare al vecchio tag non è rollback sufficiente: ripristina insieme coerente di DB/file/config/chiavi compatibili, valutando le scritture e gli invii successivi al cutover. Se non è possibile riconciliare senza duplicati o perdita, mantieni freeze e gestisci incidente. Nessuna promozione pubblica prima del gate documentale approvato, collaudo sicurezza e backup.

## Packaging della candidata 0.8.2

La nuova immagine API usa Python 3.13 su Alpine e mantiene UID/GID `10001:10001`; le dipendenze runtime sono vincolate alle versioni osservate nel laboratorio AMD64. `pip` ed `ensurepip` non sono disponibili nel runtime; il target `qa` è esclusivamente per test, non per installazione. Web usa Nginx non-root sulla porta interna `8080`; la porta host resta `127.0.0.1:${APP_HTTP_PORT:-8088}`. Il proxy Docker/NPM deve raggiungere l'alias Web su `8080`, non `80`. PostgreSQL 17 integrato parte direttamente come utente `postgres` senza `gosu` e senza correzione automatica dei proprietari dei volumi da root. Non sostituire immagini o porta interna separatamente.

Per upgrade, prima verificare UID/GID effettivi della nuova immagine in laboratorio e proprietari/permessi di PGDATA e mount esistenti; i volumi nominati fresh sono gestiti da Docker, i bind mount devono essere predisposti dal gestore. Non eseguire `chmod -R 777` o chown indiscriminati: in caso di differenza arrestare il piano, verificare un clone con backup coerente DB/EML/chiavi e concordare la correzione mirata. Mantenere nome progetto, volumi e chiave. La nuova candidata non è ancora approvata per deploy; verificare CI, immagini/digest, QA, restore e documentazione HTTPS prima del rilascio.


## Android 0.8.3

La candidata 0.8.3 aggiunge due tabelle transitorie con migrazione 037. Il decoder legge archivi 036, ma l'upgrade 036→037 e il ripristino reale devono essere verificati in laboratorio. Conservare esatti digest 0.8.2, backup DB/storage/config e chiave; nessun downgrade automatico, nessun nuovo digest pubblicato. Il kit 0.8.2 non è un kit di release 0.8.3. Non aggiornare un'istanza produttiva prima di tutti i gate.

## Passkey Android

L'associazione nativa è facoltativa e vuota per default. Prima di abilitarla o disabilitarla verificare i fattori alternativi consentiti, il certificato APK effettivo e DAL HTTPS. Non cambiare RP ID, non cancellare passkey e non disabilitare TLS/MFA per risolvere un errore. Vedere [Mobile](mobile.md) per parametri, verifica e rollback.


### Registro retention IMAP (issue #7, candidata privata)

Migrazione additiva `038_provider_retention` da `037_mobile_push`: policy assente/disattivata per le caselle esistenti, generazione della configurazione, registro per posizione con UID/UIDVALIDITY, prova EML, stato tentativo e UID ripristinato. La prova e il tentativo sono impegnati nel DB prima della scrittura IMAP; esiti ambigui si riconciliano esclusivamente in lettura. Il backup logico include policy e registro nelle categorie caselle e messaggi; gli archivi precedenti rimangono leggibili secondo il nuovo decoder, con regressione integrata ancora da eseguire. In un clone ripristinato le policy sono disattivate, i lavori non tentati annullati, gli esiti tentati non confermati restano incerti, le sessioni non riutilizzabili. Conservare separatamente il vault cifrato `.xpr` e la chiave di recupero su storage e backup indipendenti; il solo archivio logico non include il vault. Rollback mediante backup coerente e riconciliazione dello stato remoto, non downgrade automatico. Orchestrazione verificata con DB SQLite e IMAP sintetici; integrazione runtime, API, UI, PostgreSQL e QA provider ancora pendenti. Nessuna cancellazione attivabile.

Gli asset ufficiali Server e `upgrade-manifest.json` sono distribuiti tramite le [release di xtraPEC Server](https://github.com/fdm91/xtrapec-server/releases) dopo il superamento dei gate di rilascio. Non dipendere dai redirect dei repository storici privati. Un manifest non disponibile o non verificato non autorizza un aggiornamento.

La prima release pubblica, Server 1.0.0, è destinata alle nuove installazioni. Le release successive includono il manifest solo quando dispongono di un percorso di aggiornamento verificato.


La 1.2.0 abilita la verifica periodica delle release. Prima di applicare un percorso verificato, crea un backup e provalo in un ambiente isolato. Se il manifest non è disponibile o non coincide con i digest pubblici, verifica le istruzioni della release.
