# 0.8.2 — Evidenza delle assegnazioni rifiutate

Candidata di sviluppo; schema invariato `036_rule_run_reports`. Nessun nuovo parametro, dipendenza, volume o modifica dei messaggi.

## Operatore e amministratore
In modalità aziendale, dopo il rifiuto di un'assegnazione, la PEC rimane non gestita e da assegnare. Nella lista In arrivo (anche Da assegnare) e nel dettaglio Admin e utenti con permesso effettivo di gestione della casella controllata vedono il badge rosso **Rifiutata** al posto di Non assegnata. Passare il mouse, usare Tab o toccare il badge per leggere il nome dell'operatore (nome visualizzato attuale, altrimenti username storico) e il motivo. Lo storico azioni resta disponibile anche per motivazioni lunghe. Il nome e la motivazione sono testo, non HTML. Gli operatori ordinari non ricevono il campo, neppure via API; valgono i permessi effettivi dell'identità impersonata in consultazione. Caselle condivise, modalità privata, ricevute tecniche, inviate, PEC già gestite/spam e assegnazioni presenti non mostrano il badge. Una nuova assegnazione, presa in carico o modifica esplicita degli assegnatari lo rimuove; regole di sola etichetta/stato non invalidano il rifiuto. Un nuovo rifiuto visualizza il motivo più recente. Se si torna allo stato non gestita senza riassegnazione, può ricomparire. Non è uno stato workflow aggiuntivo; i filtri e i contatori Da assegnare non cambiano. Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

## API, riservatezza e prestazioni
`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.

## Verifica e aggiornamento
Verificare su dati sintetici rifiuto, accesso Admin/Manager diretto e tramite gruppo, negazione operatore/Read Only, nuova assegnazione/annullamento, retention, lista e dettaglio IT/EN, hover/focus/touch, nessun HTML eseguibile. Conservare immagini 0.8.1 e backup coerente; non modificare database, rete, env o chiavi. Eseguire build e QA isolate dal nuovo SOURCE; non aggiornare Portainer o pubblicare prima dei gate previsti. Il rollback applicativo 0.8.1 non richiede downgrade di schema se la configurazione e i dati sono rimasti compatibili; in caso di incidente valutare backup e scritture successive. Nessun intervento su Personal, website, demo o NPM. Pubblicazione e produzione bloccate fino a tutti i gate, inclusa documentazione HTTPS approvata per commit/digest esatti.

---

# 0.8.2 — Rejected assignment visibility

Development candidate; unchanged schema `036_rule_run_reports`. No new settings, dependencies, volumes or message mutations.

## Operator and administrator
In enterprise mode a rejected assignment remains unmanaged and unassigned. In Inbox (including Unassigned) and message details, administrators and users with effective manage permission on the controlled mailbox see a red **Rejected** badge instead of Unassigned. Hover, use Tab or tap the badge to read the operator's name (current display name, falling back to historical username) and reason. Full action history remains available for long reasons. Name and reason are plain text, not HTML. Ordinary operators never receive the field, including via API; read-only impersonation uses the effective identity's permissions. Shared mailboxes, private mode, receipts, sent mail, managed/spam messages and assigned messages do not show the badge. Reassignment, claim or explicit assignee change clears it; state/label-only rules do not invalidate the rejection. A new rejection shows the latest reason. Returning to unmanaged without reassignment may show it again. No additional workflow state; unassigned filters and counts are unchanged. A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.

## API, confidentiality and performance
`GET /api/v1/messages` and `GET /api/v1/messages/{message_id}` may include optional `assignment_rejection` (object: `actor` string/null, `reason` string 1–1000 characters), only for visible unassigned messages when the requester has effective manage permission on the controlled mailbox in enterprise mode. Otherwise the field is omitted. No new route or ACL/token expansion. Existing encrypted audit is authoritative, ordered by timestamp and ID; no duplicate persistent reason. At most 32 relevant events per visible message are inspected; if a current rejection cannot be established, the badge is omitted. Existing audit retention applies, so expired history cannot be reconstructed. Unknown legacy rule actions prevent stale rejection display. Batched queries limited to the authorized page (maximum 250 messages); no per-row HTTP requests. No backup or migration change, no resend.

## Verification and upgrade
Use synthetic data to check rejection, administrator/direct and group manager access, operator/Read Only denial, reassignment/clear, retention, IT/EN list and detail, hover/focus/tap and inert text. Retain 0.8.1 images and coherent backup; no DB, network, environment or key changes. Build and test from the separate new SOURCE; do not update Portainer or publish until required gates pass. Application rollback to 0.8.1 does not require schema downgrade if configuration/data remain compatible; evaluate backup and subsequent writes on incident. No Personal, website, demo or NPM changes. Publication and production remain blocked until all gates, including reviewed HTTPS documentation bound to exact commit/digests.

## Preparazione della prima pubblicazione / First publication preparation

IT: CI avviabile anche manualmente; il test isolato PWA ora verifica il testo generico IT/EN, la riservatezza del payload e il fallback. Nessuna modifica funzionale, di schema o di dipendenze.

EN: CI can also be dispatched manually; the isolated PWA test now verifies generic IT/EN copy, payload privacy and fallback. No functional, schema or dependency changes.

IT: corretto il percorso delle dipendenze TypeScript nei controlli CI dalla root, con verifica della versione del lockfile. Nessuna dipendenza aggiunta o modificata.

EN: fixed TypeScript dependency resolution for root-level CI checks, with lockfile version verification. No added or changed dependencies.

IT: smoke PostgreSQL CI con chiave temporanea valida per la migrazione 032; nessuna modifica alle migrazioni o alle protezioni crittografiche.

EN: PostgreSQL CI smoke uses a valid ephemeral key for migration 032; migration chain and cryptographic protections unchanged.

IT: controllo CI del footer basato sulla geometria effettiva e prova negativa, indipendente da `flex-end`/`flow-end`. CSS e runtime invariati.

EN: CI footer check uses rendered geometry and a negative control, independently of `flex-end`/`flow-end`. CSS and runtime unchanged.

IT: il test PWA reale usa un profilo Chromium temporaneo non in incognito e non ignora errori CDP. Nessuna modifica al service worker o al prodotto.

EN: real PWA testing uses a disposable non-incognito Chromium profile and does not ignore CDP errors. Service worker and product unchanged.

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.

## Chiarimento legale (documentazione, 03/12/2026)

Precisati l'indipendenza del progetto, l'assenza di affiliazione con marchi terzi, la fornitura senza garanzie nei limiti di legge e la distinzione tra licenza MIT del codice originale e licenze dei componenti terzi. Nessuna modifica funzionale, di schema, di dipendenze o di licenza; verifica delle condizioni di redistribuzione ancora necessaria prima della pubblicazione.

## Legal clarification (documentation, 2026-12-03)

Clarified project independence, no affiliation with third-party marks, provision without warranties within applicable legal limits, and the distinction between the MIT license of original code and third-party component licenses. No functional, schema, dependency or license change; redistribution compliance must still be verified before publication.

## Raccolta licenze (documentazione, 03/12/2026)

Predisposti testi upstream e avvisi preliminari in `LICENSES/` e `THIRD_PARTY_NOTICES.md` per la futura 0.8.3; licenza MIT originale invariata. Restano da verificare i testi delle dipendenze transitive e gli obblighi di redistribuzione e sorgenti corrispondenti. Nessuna modifica runtime o autorizzazione al rilascio.

## License collection (documentation, 2026-12-03)

Prepared upstream texts and preliminary notices in `LICENSES/` and `THIRD_PARTY_NOTICES.md` for the planned 0.8.3 release; original MIT license unchanged. Transitive dependency license texts, redistribution and corresponding-source duties remain to be verified. No runtime change or release approval.

### Raccolta per 0.8.3 (03/12/2026)

Acquisiti i testi root dei 238 moduli Go, le licenze dei sei pacchetti npm runtime e gli avvisi installati Python/Nginx. La raccolta versionata conserva 328 testi distinti e inventari con mapping a componenti/versioni. Il modulo LGPL-3.0 `cloudsoda/sddl` incorporato staticamente in rclone richiede sorgenti e istruzioni di ricompilazione/ricombinazione. La verifica di altri sorgenti corrispondenti e delle licenze native/di sistema resta da completare; raccolta non equivalente a conformità di redistribuzione. Nessuna modifica runtime.

### Collection for 0.8.3 (2026-12-03)

Collected root license texts of 238 Go modules, all six npm runtime package notices, and installed Python/Nginx notices. The versioned collection retains 328 distinct texts and component/version inventories. LGPL-3.0 `cloudsoda/sddl` statically linked into rclone requires corresponding source and rebuild/relink instructions. Other corresponding-source and native/system license obligations remain to be completed; collection is not redistribution approval. No runtime change.

### Aggiornamento raccolta sorgenti e avvisi (04/12/2026)

Per la candidata privata server 0.8.3 sono stati predisposti quattro archivi locali di sorgenti, relativi a 82 revisioni Alpine runtime/ereditate, 238 moduli Go collegati, ulteriori input Go di build e sorgenti Python/nativi selezionati. Superata la ricompilazione isolata di rclone con libreria LGPL-3.0 modificata. Un supplemento versionato conserva 504 testi originali (728 riferimenti) byte per byte; il testo MIT upstream esatto di http_ece 1.2.1 è incluso separatamente, gli avvisi et_xmlfile/openpyxl nel supplemento. Nessuna modifica runtime o release pubblica. Gli archivi e gli avvisi devono essere riconciliati con gli artefatti esatti della prima stable 1.0.0 e resi effettivamente accessibili ai destinatari ove richiesto; revisione degli avvisi nativi/embedded e consegna finale ancora aperte.

### Source and notice collection update (2026-12-04)

The 0.8.3 private server candidate now has four locally staged source archives covering 82 exact Alpine runtime/inherited recipe revisions, 238 linked Go modules, retained additional Go build inputs and selected Python/native sources. The isolated rclone rebuild with a modified LGPL-3.0 library passed. A versioned supplemental collection preserves 504 original notice files (728 references) byte-for-byte; the exact upstream http_ece 1.2.1 MIT text is included separately, and et_xmlfile/openpyxl notices are in the supplement. No runtime change or public release. The source archives and notices must be reconciled against the exact first stable 1.0.0 artifacts and actually made available to recipients where required; native/embedded notice review and release delivery remain open.
