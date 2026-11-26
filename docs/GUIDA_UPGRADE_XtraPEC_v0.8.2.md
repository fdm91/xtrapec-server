# Aggiornamento / Upgrade XtraPEC 0.8.2

Candidata di sviluppo; schema 036 invariato. Verificare ZIP e SOURCE_SHA256SUMS in una directory distinta. Eseguire `QA_LOW_MEMORY=1 bash scripts/check_development_082.sh` su host di collaudo; nessun mount live, nessun arresto o deploy automatico, nessun pull di immagini base. Il runner compila con cache Docker disponibile, riesegue le regressioni e il collaudo PostgreSQL sintetico. Exit 3 = soli gate di sviluppo PASS; exit 2/altro = STOP. Conservare ZIP evidenze. Prima del cutover verificare effettiva 0.8.1/schema036, job e code, backup coerente recente, ripristino e autorizzazioni, browser, security e gate documentale. Nessuna modifica ai volumi, chiavi o reti. Solo dopo approvazione aggiornare i quattro riferimenti immagine enterprise nello YAML esistente senza repull; verificare health, schema/ID/mount, lettura e ACL. Rollback alle immagini 0.8.1 se schema/config/dati compatibili; altrimenti recovery coerente. Non usare come autorizzazione di produzione o pubblicazione.

Development candidate, unchanged 036. Verify archive/manifest, extract separately and run the isolated harness above. Exit 3 is a development-only pass. Preserve evidence, exact previous images/config/keys and coherent rollback. Verify actual baseline, jobs, DR, browser/security and official HTTPS documentation gates before any approved cutover; do not alter volumes, keys or networks. Update only existing enterprise image references after approval, no repull. No automatic deployment/publication.


## 0.8.2 REV2

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.
