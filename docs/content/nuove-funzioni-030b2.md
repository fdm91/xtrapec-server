# Nuove funzioni 0.3.0-beta.3

**Canale beta: utilizzare prima su PEC di prova e completare le verifiche prima di una pubblicazione.** I manuali tecnici contengono le cautele; la GUI mostra solo indicazioni operative indispensabili.

## Composizione e allegati

I campi **A**, **CC** e **CCN** convertono automaticamente gli indirizzi in chip premendo Enter, spazio, virgola, punto e virgola o incollando più indirizzi dalla clipboard. Un chip si rimuove con la sua X. Gli indirizzi non validi sono segnalati prima della spedizione. Fino a **5 allegati** da **20 MB ciascuno** e **100 MB totali**, in unità decimali. Con upload JSON/base64, il browser e FastAPI mantengono copie intermedie in memoria: su host da 2 GB di RAM evitare invii al limite prima di prove di carico. La soglia Nginx è 145 MB per la codifica del payload.

## Panoramica, navigazione e paginazione

Le card **Caselle accessibili**, **Messaggi in arrivo**, **Da gestire** e **Non letti da te** sono pulsanti navigabili da mouse/tastiera e impostano i filtri di destinazione. Il badge alto **N caselle** apre lo stato connessioni con errori visibili solo agli autorizzati. Le caselle con PEC da gestire mostrano un contatore; clic sulla card apre la posta in arrivo filtrata per quella casella. Il menu laterale scorre anche su schermi piccoli. Le liste contengono navigazione delle pagine e totali coerenti con la ricerca corrente.

## Modifica caselle

Solo gli amministratori modificano descrizione, nome, parametri SMTP/IMAP, intervallo e stato; password vuota significa **mantieni quella esistente**. Dopo l'acquisizione del primo snapshot UID, non è consentito modificare server, username o cartella IMAP nella stessa casella: la nuova identità potrebbe usare UID sovrapposti. Per quella modifica va predisposta una migrazione controllata o una nuova casella. La selezione originale della classificazione storica resta immutabile.

## Regole avanzate

L'editor crea condizioni oggetto/mittente/corpo con confronti «contiene», «non contiene», «uguale», «inizia con», «finisce con». È possibile combinare gruppi **AND**, **OR** e **NOT** annidati, ad esempio `A AND (B OR C) AND NOT D`. Il motore è deterministico e non esegue regex o codice arbitrario; limita la complessità a **40 nodi e 7 livelli**. Si applica soltanto ai nuovi messaggi in ingresso. In caso di regola non valida viene impedito il salvataggio.

## MFA TOTP e passkey

Al primo login dopo l'upgrade, gli amministratori senza fattori forti vengono reindirizzati alla configurazione; finché non completano l'attivazione non possono accedere alle PEC. Per TOTP servono la password corrente, la chiave segreta mostrata una sola volta e il codice a 6 cifre dell'app. Il segreto è cifrato nel DB con la chiave Fernet configurata. Non rimuovere l'ultimo fattore obbligatorio. Gli amministratori possono imporre MFA anche a singoli utenti.

Le passkey richiedono `APP_WEBAUTHN_RP_ID` e `APP_WEBAUTHN_ORIGIN` coerenti, su **HTTPS** (eccezione tecnica per localhost); esempio `APP_WEBAUTHN_RP_ID=pec.esempio.it` e `APP_WEBAUTHN_ORIGIN=https://pec.esempio.it`. Il browser deve usare lo stesso nome host. Senza queste variabili il modulo passkey resta inattivo e TOTP è disponibile. Registrazione e login passkey **devono essere verificati con un autenticatore reale** prima di una release pubblica: non basarsi solo sui test di backend.

## Verifiche della beta

49 test backend Python/SQLite superati. Il controllo dei destinatari incollati copre cinque casi, compresi formati con nome visualizzato. Migrazione SQLite `003→005` riuscita mantenendo account, dati della casella, cursor UID e messaggi. La build frontend Vite, l'integrazione WebAuthn HTTPS, le migrazioni PostgreSQL e i test browser reali **sono ancora da verificare**, non sono collaudati dal solo test statico.

## Upgrade e rollback

1. Arrestare temporaneamente **solo il worker XtraPEC** per snapshot EML, evitare invii contemporanei e verificare l'integrità del dump DB e dell'archivio EML; conservare Fernet nello stesso password manager della versione precedente.
2. In `/opt/xtrapec/XtraPEC_v0.3.0-beta.3/` costruire le nuove immagini e controllare `tsc -b && vite build`; installare le dipendenze Python includendo `webauthn==3.0.1`.
3. Modificare **lo stesso stack Portainer `xtrapec`** con il Compose preflight 0.3.0-beta.3, worker spento; Alembic deve concludere fino a `005_auth_factors`.
4. Verificare health API, primo accesso admin/TOTP, dati e permessi esistenti, paginazione, filtri, editor regole, anteprima `postacert.eml`, invio/allegati di prova.
5. Riattivare un solo worker tramite variante sync e verificare import senza duplicati. Testare WebAuthn solo su HTTPS in ambiente separato prima di abilitarlo per il pubblico.

**Vietati** reset volumi, `down -v`, prune indiscriminati, downgrade automatici dello schema e rigenerazione Fernet. Il ripristino deve riportare **insieme** DB + volume EML e le immagini versionate precedenti.

**Limiti noti:** gruppi e LDAP, obblighi MFA globali/di gruppo, invii massivi personalizzati, Web Push/Graph, verifica firme ricevute e conservazione a norma non sono inclusi. Pipeline GitHub/Docker Hub preparata ma non eseguita; la pubblicazione richiede lockfile npm, quality gate, scansioni e collaudo live.

### Fix build dipendenze — 23/11/2026

`webauthn==3.0.1` richiede `cryptography>=49.0.0`. Per risolvere il conflitto con il vecchio `46.0.4`, usare `cryptography==49.0.0` nell’artefatto FIX1 prima della build. Percorso corrente: `/opt/xtrapec/XtraPEC_v0.3.0-beta.3`. Nessun intervento a schema, volumi, stack o chiave Fernet. Build e verifiche passkey HTTPS ancora da eseguire sul server.

CI: corretta la chiave Fernet dummy dei workflow a 32 byte decodificati; 49 test backend locali superati.

### FIX2 — Rubrica e passkey: correzione compilazione frontend

La Rubrica ora include la navigazione paginata dei risultati (**25 contatti per pagina**) usando il conteggio totale restituito dall'API. Questa modifica completa il controllo già previsto senza aggiungere nuove diciture: le etichette di paginazione già presenti sono verificate in italiano e inglese. Nel modulo WebAuthn gli identificativi in JSON sono rappresentati come stringhe Base64URL fino alla conversione in dati binari prima della chiamata al browser. Le risposte di autenticazione vengono codificate rispettando anche l'offset di eventuali viste `Uint8Array`.

**Regressione:** test TypeScript isolato strict e simulazione API browser WebAuthn in `node scripts/test_webauthn_encoding.mjs` superati. La compilazione completa `npm run build` e l'autenticazione con passkey reale su HTTPS devono ancora essere confermate dall'installazione di collaudo. Il backend e il database non cambiano.
