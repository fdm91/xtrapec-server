> **0.3.0-beta.24 — Development preview.** Hash EML indicizzato ricontrollato sui byte verificati; snapshot trust bundle, prova storica importabile tramite python -m app.cli.import_receipt_timestamp --receipt-id UUID --timestamp-file /percorso/prova.tsr con verifica e no overwrite. Non genera timestamp; prova data di esistenza, non data esatta firma o conservazione a norma. Riconciliazione solo evidenza firmata corrispondente al destinatario e Message-ID.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: presa visione individuale rimossa, storico conservato. Nuovo esito storico tramite RFC3161 esterna sui byte EML, CA/CRL PEC e TSA distinti, validazione al tempo attestato; senza evidenze fail closed. Non equivale a data esatta di firma o conservazione qualificata; non acquisisce TSR automaticamente.

---

# PEC avanzata e personalizzazione (beta.18)

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


- Panoramica: oggetto visualizzato senza prefisso di trasporto PEC; EML e oggetto archiviato invariati. Posta inviata: risoluzione dei nomi dei destinatari nella rubrica personale autorizzata (TO/CC/CCN nei dati disponibili), senza sostituire gli indirizzi originali.
- Personalizzazione amministrativa: cinque preset (XtraPEC, Oceano, Foresta, Prugna, Ardesia), palette primaria/accento personalizzabile e salvata nel DB; controllo contrasto colori rispetto al bianco. Login segue il sistema per default, oppure il tema chiaro/scuro globale deciso dall'admin; dopo l'accesso prevale l'aspetto personale. LDAP in Amministrazione. Preferenze organizzate in sezioni chiuse all'apertura.
- Conversazioni RFC: Message-ID originale, References e In-Reply-To, indici per casella, ACL a ogni passaggio, limite 500 risultati e 12 passaggi. Lo storico senza metadati usa una ricerca per oggetto esplicitamente euristica. CLI `python -m app.cli.reindex_threads` per analisi dello storico, `--apply` solo dopo backup su clone. Non alterare gli EML.
- Anteprima MIME: immagini CID locali raster normalizzate, senza richieste remote, limite dimensione/pixel; allegati MIME originali scaricabili secondo le ACL. L'EML di busta conserva i byte originali; il postacert.eml incorporato estratto tramite parser può essere riserializzato, quindi non è' una prova byte-per-byte.
- Ricevute: correlazione conservativa nella stessa casella a un solo Message-ID e verifica del destinatario, esiti per TO/CC/CCN; una ricevuta ambigua non attesta tutte le consegne. Distinguere accettazione, consegna, errori e conflitti. Le nuove regole di correlazione non riclassificano automaticamente lo storico.
- Verifica su richiesta dell'integrità CMS/S/MIME dell'EML di ricevuta tramite OpenSSL, con limite 16 MiB e timeout 10 s, permesso download e audit; non equivale alla validazione del gestore, della catena fiduciaria, revoca o tempo di firma. Non dichiarare valore probatorio. Esito non salvato come `signature_verified`.
- Presa visione personale manuale, separata dallo stato condiviso e dallo storico `message_reads`; non cambia assegnazioni, non avviene automaticamente alla lettura. Audit dell'azione. Solo PEC ricevute non di servizio.
- Regole AND/OR/NOT esistenti estese a destinatario singolo e pattern wildcard limitati, senza regex utente; applicate solo ai nuovi messaggi. Le regole preesistenti `all` mantengono il significato precedente.


## Amministratore e API

`GET /api/v1/branding/theme` espone esclusivamente impostazioni estetiche. `PUT` riservato agli amministratori. `PUT /api/v1/messages/{id}/personal-read` con `{ "read": true }`, `GET /api/v1/messages/{id}/conversation`, `GET /api/v1/messages/{id}/recipient-statuses`, `POST /api/v1/messages/{id}/receipts/{receipt_id}/verify` sono sottoposti alle ACL; verifica firma richiede download e audit. Consultare OpenAPI per metodi e campi.

## Correzione RC2

Verifica corrente delle ricevute con CA/CRL: snapshot trust, hash EML atteso e limiti di lettura; la verifica di revoca resta obbligatoria. La configurazione del trust provider e il test reale della catena restano a carico dell’amministratore. Nessuna attestazione di conservazione a norma.
