## Beta.25 — Estensione

Coda audit durabile, thread forwarding e retention limitata con prove firmate; record non esportati e incerti protetti, PG/collector da collaudare. Paginazione SQL notifiche e nuovo indice. Backup amministrativo completo in roadmap, non ancora disponibile.

> **0.3.0-beta.24 — Development preview.** Worker default combined singolo; modalità coordinator e imap sperimentali (PG, storage condiviso, tutte beta.24+, lock per casella sulla connessione ORM non sostituibile). Claim EML singolo, CAS e mai replay. Checkpoint automatico verifica ultimo autenticato prima di nuovo snapshot, data autenticata non mtime, indipendenza/WORM necessari. Test PG fault/load/restore non ancora eseguiti.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: worker unico con concorrenza IMAP PG 1–4 opzionale, row-lock claim, automatic reconciliation esatta max 1 riga/60s e 3 ricevute, nessun replay. Checkpoint automatico indipendente opzionale `python -m app.services.audit_archive create /mount`, `verify /mount/file.jsonl`; formato 2, HMAC, esatti ID, max 1M, storage WORM esterno. Stress/HA/restore reali pendenti.

---

# Affidabilità, prestazioni e impostazioni — 0.3.0-beta.20

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


Development preview, non candidata alla produzione finché i gate di collaudo non sono verdi.

## Impostazioni senza ridondanze

Preferenze e Amministrazione usano una sola card per sezione: titolo nel summary, contenuto e azioni immediatamente visibili all'apertura, senza secondo bordo/titolo/padding. LDAP mostra il form direttamente (nessun pulsante Configura). Mapping anagrafico e altre vere sottosezioni avanzate possono ancora essere espanse separatamente. Il form LDAP non è modificabile finché la configurazione non è stata caricata. La chiusura non azzera il form. Nessuna modifica alle autorizzazioni.

## Ricerca e paginazione

Nei filtri avanzati scegliere la ricerca per parole (PostgreSQL) oppure la ricerca per sottostringa esistente (default). Le parole sono combinate in AND, senza stemming, con dizionario `simple`; accenti e frazioni di parole non sono equivalenti. L'indice GIN comprende al massimo 4096 caratteri oggetto, 1024 mittente, 4096 destinatari TO serializzati e 32768 corpo testuale: non è un indice di allegati o dell'intero EML. Per ricerche fuori da questi limiti utilizzare la ricerca precedente. La migrazione 018 crea indici B-tree e GIN; richiede clone, spazio disco, lock e tempo misurati. Non avviare sul DB live senza piano di manutenzione.

`GET /api/v1/messages`: `search_mode=contains|fulltext`, `cursor` opaco opzionale restituito in `next_cursor`, filtri invariati. Ordinamento data/ID decrescente, total esatto sull'intera selezione autorizzata. Offset rimane per i numeri di pagina della UI; cursore disponibile ai client API, non snapshot immutabile. Per proseguire riutilizzare identici filtri, limit, autorizzazioni e cursore. La revoca si applica a ogni richiesta. SQLite non supporta la modalità parole e risponde 422. Il conteggio esatto può restare oneroso.

## Monitoraggio e audit

In Amministrazione, Monitoraggio e integrità: aggiorna manualmente DB, ultimo ciclo worker, durata, errori, caselle offline e conteggi di stato delle code. I dati non sono un sistema di allarme esterno. Endpoint admin `GET /api/v1/operations/health` e `GET /api/v1/operations/audit-integrity?limit=500&after=...`. Nuovi eventi autenticati da HMAC SHA-256 derivato dalla chiave Fernet esistente; eventi precedenti restano non sigillati. La scansione a lotti mostra validi, alterati, storici e non verificabili, non rileva cancellazioni, azzeramento del digest o riscritture da chi possiede la chiave. La cancellazione legittima di riferimenti FK può dare mismatch; investigare, non riparare automaticamente. Archiviazione esterna immutabile e ancoraggio sono ancora da progettare. Conservare la chiave invariata; una rotazione richiederà un piano separato.

Il worker PostgreSQL usa un advisory lock di sessione dedicata per serializzare cicli concorrenti. Mantenere una sola replica, nessuna HA o garanzia exactly-once con SMTP o perdita del lock su guasto rete. SQLite ha soltanto un lock di processo. Mai ritentare automaticamente invii incerti.

## PEC avanzata

Estrazione RFC822 annidata dai byte originali (incluse codifiche 7bit/8bit/binary/base64/quoted-printable): nessuna riserializzazione di fallback per originali malformati/non supportati. In inoltro, opzione esplicita per allegare l'EML completo originale in forma opaca, inclusi gli allegati che contiene. Si applicano ACL download e limiti composer (5 file, 20 MB ciascuno, 100 MB totali). Valutare la presenza di destinatari/dati riservati nell'EML prima dell'invio. Nessuna modifica dell'originale archiviato.

Verifica firma CMS e, opzionalmente, validazione della catena e CRL al tempo corrente. Per abilitare montare in sola lettura nel servizio API il file PEM privato di configurazione (CA e CRL attendibili e aggiornate, provenienza verificata), es. `/etc/xtrapec/trust/pec.pem`, e impostare `PEC_TRUST_BUNDLE=/etc/xtrapec/trust/pec.pem` nell'environment del container API. Non usare il trust store generico del sistema come lista gestori PEC. Di default non configurato. Nessun download automatico di CRL/OCSP o riconoscimento del gestore; non convalida timestamp, stato storico di revoca, conservazione a norma o validità legale. Firma integra non implica fiducia nel gestore. Test con CA/CRL reali e procedura di aggiornamento pendenti.

Per ricorrelare ricevute già indicizzate ma non collegate: su clone e worker fermo eseguire nel container API `python -m app.cli.reconcile_receipts --mailbox-id UUID --max-items 1000` (simulazione default). Valutare il report aggregato; soltanto dopo backup e autorizzazione usare `--apply` e eventualmente `--after` con `resume_after`. Il tool controlla hash EML, metadati estratti e associazione univoca alla stessa casella; non reimporta EML non indicizzati, non deduce prove crittografiche e non reinvia. Lo stato del messaggio è osservazionale; lo stato operativo delle singole righe campagna resta da riconciliare. Regole avanzate includono dominio mittente/destinatario, non un motore antispam a reputazione o analisi contenuto automatica.

## Backup, restore e benchmark

Congelare tutte le mutazioni API/invii, fermare il solo worker, conservare Fernet, verificare i mount, poi `XTRAPEC_CONFIRM_WRITES_FROZEN=yes bash scripts/preupgrade_backup_0.3.0-beta.20.sh /percorso/privato/nuovo-backup`. Le immagini `postgres:17-alpine` e `alpine:3.21` devono essere disponibili localmente. Non attivare il flag se le scritture sono ancora possibili. Il backup non ferma autonomamente il servizio. `bash scripts/verify_restore_030b20.sh /percorso/privato/nuovo-backup` prova dump su container PostgreSQL senza rete o volumi live e confronta i percorsi EML nel tar, senza estrarlo. Prima dell'upgrade verificare anche tutti gli hash EML, allegati, credenziali, ACL, storage e avvio dell'app con clone isolato e worker disabilitato. Lo script di restore non è un restore di produzione e non è stato eseguito in questo ambiente (Docker assente).

`python scripts/benchmark_030b20.py` genera 500.000 messaggi / 15.000 utenti sintetici in un DB SQLite temporaneo e misura offset, keyset, count autorizzato semplificato, ricerca sottostringa e quattro lettori concorrenti. Nessun dato o DB reale. Vedere rapporto QA per misure; non prova performance PostgreSQL, GIN, API/ACL reali o invii concorrenti. Prima di RC1: EXPLAIN ANALYZE su dataset sintetico PostgreSQL, test due worker e guasti, test provider, restore, full build, lockfile, security assessment.
