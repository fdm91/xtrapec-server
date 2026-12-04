# 0.8.2 — Evidenza delle assegnazioni rifiutate

Candidata di sviluppo; schema invariato `036_rule_run_reports`. Nessun nuovo parametro, dipendenza, volume o modifica dei messaggi.

## Operatore e amministratore
In modalità aziendale, dopo il rifiuto di un'assegnazione, la PEC rimane non gestita e da assegnare. Nella lista In arrivo (anche Da assegnare) e nel dettaglio Admin e utenti con permesso effettivo di gestione della casella controllata vedono il badge rosso **Rifiutata** al posto di Non assegnata. Passare il mouse, usare Tab o toccare il badge per leggere il nome dell'operatore (nome visualizzato attuale, altrimenti username storico) e il motivo. Lo storico azioni resta disponibile anche per motivazioni lunghe. Il nome e la motivazione sono testo, non HTML. Gli operatori ordinari non ricevono il campo, neppure via API; valgono i permessi effettivi dell'identità impersonata in consultazione. Caselle condivise, modalità privata, ricevute tecniche, inviate, PEC già gestite/spam e assegnazioni presenti non mostrano il badge. Una nuova assegnazione, presa in carico o modifica esplicita degli assegnatari lo rimuove; regole di sola etichetta/stato non invalidano il rifiuto. Un nuovo rifiuto visualizza il motivo più recente. Se si torna allo stato non gestita senza riassegnazione, può ricomparire. Non è uno stato workflow aggiuntivo; i filtri e i contatori Da assegnare non cambiano. Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

## API, riservatezza e prestazioni
`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.

## Verifica e aggiornamento
Verificare su dati sintetici rifiuto, accesso Admin/Manager diretto e tramite gruppo, negazione operatore/Read Only, nuova assegnazione/annullamento, retention, lista e dettaglio IT/EN, hover/focus/touch, nessun HTML eseguibile. Conservare immagini 0.8.1 e backup coerente; non modificare database, rete, env o chiavi. Eseguire build e QA isolate dal nuovo SOURCE; non aggiornare Portainer o pubblicare prima dei gate previsti. Il rollback applicativo 0.8.1 non richiede downgrade di schema se la configurazione e i dati sono rimasti compatibili; in caso di incidente valutare backup e scritture successive. Nessun intervento su Personal, website, demo o NPM. Pubblicazione e produzione bloccate fino a tutti i gate, inclusa documentazione HTTPS approvata per commit/digest esatti.

## Modifiche introdotte nella 0.8.1 e presenti nella REV2

Le modifiche alle regole e ai report sono cumulative. Per il rifiuto vale esclusivamente la procedura REV2 sopra e nel [manuale dedicato](assignment-rejection.md).

## Regole: creazione e modifica
In Regole, selezionare la casella controllata gestita dall'operatore. Azioni → Modifica compila la stessa card di creazione, intitolata Modifica regola, e porta il focus alla sezione. Aggiungi condizione AND/OR, negazione, gruppi, priorità e azioni sono disponibili anche in modifica. Salva modifiche conserva l'identità della regola; Annulla esce dalla modifica. I campi obbligatori e la validazione server rimangono invariati. La descrizione testuale in anteprima e nella lista usa gli articoli e gli operatori localizzati, con parentesi solo per rendere evidente la logica. Una regola con NOT(AND) significa che non tutte le condizioni devono essere vere, non che tutte devono essere false.

La condizione Dimensione messaggio accetta valore e unità B, KB, MB o GB. Il valore viene convertito in un numero intero di byte; 1 KB = 1024 B, 1 MB = 1024 KB, 1 GB = 1024 MB. Gli operatori sono uguale (`equals`), maggiore (`gt`), inferiore (`lt`), maggiore o uguale (`gte`) e inferiore o uguale (`lte`). Le soglie e gli operatori già salvati non cambiano significato; i dati API restano byte, senza unità UI. L'Admin attivo e autorizzato è un destinatario valido delle regole storiche; la policy delle assegnazioni manuali non cambia.

## Esegui ora
1. In Azioni della regola selezionare Esegui ora. Per impostazione predefinita le PEC già assegnate, gestite, spam o risposte sono protette; l'opzione di inclusione è esplicita. Ricevute tecniche e risposta in corso restano escluse. Il worker combinato deve essere attivo.
2. Calcola anteprima esamina solo l'archivio inbound della casella selezionata. La progress bar indica esaminate/totale iniziale; il numero interessate cresce durante la scansione. Il totale è una fotografia iniziale: eliminazioni concorrenti possono ridurre le PEC esaminate. Non vengono modificate PEC, assegnazioni o stati durante l'anteprima. Nessun impatto: completamento automatico, avviso e nessuna conferma. Un'anteprima con risultati è in attesa di conferma, con scadenza di 30 minuti.
3. Conferma applicazione richiede il conteggio esatto e mantiene i controlli ACL, regola e stato di ciascuna PEC. L'esecuzione mostra modificate, saltate, fallite, avanzamento sul totale interessato. Le modifiche già confermate restano valide se si annulla l'esecuzione. Gli errori attesi su una PEC sono isolati mediante savepoint; gli errori globali interrompono il job. Le PEC cambiate o mancanti vengono saltate. Non si inviano PEC o notifiche massive.
4. Stato in fondo a destra: in corso (blu), completata (verde), con avvisi/errori (ambra), fallita (rosso), in attesa, in coda, annullata o scaduta. Il badge contiene sempre testo. L'annullamento dell'anteprima non modifica le PEC. Il worker ripara anche le anteprime 035 rimaste pronte a zero risultati; un job già confermato legacy non riceve un report ricostruito.
5. Scarica report Excel compare per le nuove esecuzioni confermate e terminate. File XLSX nativo con Riepilogo ed Esiti, ID esecuzione/regola/casella, contatori, orari UTC, ID PEC, esito, motivazione e codice. Comprende le PEC non elaborate dopo annullamento/arresto. Nessun corpo, allegato, oggetto o indirizzo mittente/destinatario. Le stringhe sono celle di testo, non formule. I report sono generati su richiesta, non condivisi tramite URL pubblico, accessibili solo all'autore del job con i permessi correnti richiesti sulla casella. Download registrato in audit. Scadenza dei job terminali dopo sette giorni; nessun nuovo archivio permanente dei report. Scaricare prima della scadenza e trattare il file come dato riservato.


## Stato del collaudo

Il manutentore riferisce collaudo della 0.8.2 REV2. Questa indicazione non equivale a pubblicazione stable: consultare [collaudo e limiti](acceptance.md) e [aggiornamenti](upgrade.md). Il portale identifica la versione applicativa 0.8.2 e la revisione sorgente REV2 separatamente.

## Preparazione release

Aggiornati i controlli PWA IT/EN e l’avvio manuale CI; comportamento applicativo invariato.

La CI risolve ora TypeScript dal lockfile frontend anche per i controlli avviati dalla root; nessuna modifica applicativa.

Corretto inoltre lo smoke test PostgreSQL della CI: genera una chiave temporanea valida per la migrazione 032 senza modificare la catena delle migrazioni.

Reso indipendente dalla serializzazione CSS del browser il controllo del footer: verifica geometrica su desktop/mobile e prova negativa. Nessuna modifica al layout applicativo.

Corretto anche il collaudo PWA in un profilo Chromium temporaneo non in incognito; il controllo di installabilità resta obbligatorio e nessuna protezione applicativa cambia.

Packaging candidato: Python 3.13 Alpine con dipendenze vincolate; Web non-root 8080; PostgreSQL 17 non-root senza gosu. Nessuna modifica funzionale, schema 036 invariato. Test separati dall'immagine finale; nuova CI e scansioni sulle immagini definitive obbligatorie.

## Chiarimento legale (documentazione, 03/12/2026)

Precisati l'indipendenza del progetto, l'assenza di affiliazione con marchi terzi, la fornitura senza garanzie nei limiti di legge e la distinzione tra licenza MIT del codice originale e licenze dei componenti terzi. Nessuna modifica funzionale, di schema, di dipendenze o di licenza; verifica delle condizioni di redistribuzione ancora necessaria prima della pubblicazione.

## Raccolta licenze (documentazione, 03/12/2026)

Predisposti testi upstream e avvisi preliminari in `LICENSES/` e `THIRD_PARTY_NOTICES.md` per la futura 0.8.3; licenza MIT originale invariata. Restano da verificare i testi delle dipendenze transitive e gli obblighi di redistribuzione e sorgenti corrispondenti. Nessuna modifica runtime o autorizzazione al rilascio.

### Raccolta per 0.8.3 (03/12/2026)

Acquisiti i testi root dei 238 moduli Go, le licenze dei sei pacchetti npm runtime e gli avvisi installati Python/Nginx. La raccolta versionata conserva 328 testi distinti e inventari con mapping a componenti/versioni. Il modulo LGPL-3.0 `cloudsoda/sddl` incorporato staticamente in rclone richiede sorgenti e istruzioni di ricompilazione/ricombinazione. La verifica di altri sorgenti corrispondenti e delle licenze native/di sistema resta da completare; raccolta non equivalente a conformità di redistribuzione. Nessuna modifica runtime.

### Aggiornamento raccolta sorgenti e avvisi (04/12/2026)

Per la candidata privata server 0.8.3 sono stati predisposti quattro archivi locali di sorgenti, relativi a 82 revisioni Alpine runtime/ereditate, 238 moduli Go collegati, ulteriori input Go di build e sorgenti Python/nativi selezionati. Superata la ricompilazione isolata di rclone con libreria LGPL-3.0 modificata. Un supplemento versionato conserva 504 testi originali (728 riferimenti) byte per byte; il testo MIT upstream esatto di http_ece 1.2.1 è incluso separatamente, gli avvisi et_xmlfile/openpyxl nel supplemento. Nessuna modifica runtime o release pubblica. Gli archivi e gli avvisi devono essere riconciliati con gli artefatti esatti della prima stable 1.0.0 e resi effettivamente accessibili ai destinatari ove richiesto; revisione degli avvisi nativi/embedded e consegna finale ancora aperte.
