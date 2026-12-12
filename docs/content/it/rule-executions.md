# Esecuzioni storiche e report Excel

Modalità aziendale, casella controllata, amministratore o curatore autorizzato. Le procedure introdotte nella 0.8.1 sono incluse nella 0.8.2 REV2. La normale sincronizzazione applica regole ai nuovi messaggi; Esegui ora valuta una sola regola sull'archivio inbound già presente. Non è un invio massivo e non produce PEC o notifiche massive. Occorre il worker combinato attivo.

## Preparare e modificare una regola

1. Aprire **Regole ed etichette**, selezionare la casella e la regola. Per modificarla, usare **Azioni → Modifica**: la stessa scheda di creazione diventa Modifica regola. Il focus viene spostato alla scheda; non si crea una nuova regola con un nuovo ID.
2. Definire nome, priorità crescente, stato attivo, condizioni e azioni. Aggiungere gruppi AND/OR e negazioni anche durante la modifica. Rileggere la descrizione parlante e le parentesi prima di **Salva modifiche**. Annulla esce dalla modifica senza applicare le modifiche non salvate.
3. Per dimensione scegliere valore e unità B, KB, MB, GB: la conversione è binaria, 1 KB = 1024 B. La API conserva un intero in byte. Operatori `equals`, `gt`, `lt`, `gte`, `lte` corrispondono a uguale, maggiore, inferiore, maggiore o uguale, inferiore o uguale. Un valore di 2 MB corrisponde a 2.097.152 byte; non interpretarlo come 2.000.000. Soglie pregresse conservano significato.
4. Esempio: (oggetto contiene «contratto» OR mittente contiene `contratti@example.invalid`) AND NOT oggetto contiene «annullamento». Verificare un caso positivo e più negativi, compreso un contratto annullato. NOT(AND) significa che non tutte le condizioni sono vere, non che tutte siano false. NOT(OR) significa che nessuna è vera.
5. Selezionare assegnatari, etichetta o stato coerenti con la responsabilità. Un Admin attivo autorizzato è un destinatario valido per la regola storica; la policy di assegnazione manuale non cambia. Non assegnare un'etichetta o lo stato Gestita senza sapere cosa si intende concludere. Salvare e verificare la regola su dati sintetici.

Salta regole successive interrompe la normale catena di regole dopo una corrispondenza, ordinata per priorità e ID. Non annulla le azioni già applicate. Esegui ora non esegue le altre regole della catena.

## Calcolare l'anteprima senza modificare le PEC

1. In Azioni della regola attiva scegliere **Esegui ora**. Controllare nome e casella. Una sola esecuzione attiva per casella; se occupata, attendere o chiedere al proprietario autorizzato di concludere il job.
2. Lasciare non selezionata l'opzione **Includi anche PEC già assegnate o gestite** per la prima prova. Il default protegge assegnate, gestite, spam e già risposte. L'inclusione esplicita può modificare assegnazioni/stato di pratiche già lavorate: usarla solo con motivazione e dopo verifica. Ricevute tecniche e risposte in corso restano escluse. La possibilità di rifiutare una propria assegnazione già risposta non cambia queste protezioni storiche.
3. Selezionare **Calcola anteprima**. Il worker scansisce in batch l'inbound esistente al cutoff iniziale; non effettua risincronizzazione del provider. Il pannello Calcolo anteprima mostra PEC esaminate, totale iniziale e interessate. Interessate significa cambiamenti previsti, non semplicemente condizioni vere. Eliminazioni concorrenti possono ridurre le esaminate rispetto al totale iniziale.
4. Attendere lo stato terminale o In attesa di conferma. Si può cambiare pagina: il job persiste sul server. Zero impatto comporta completamento automatico e nessuna conferma o report di esecuzione. Se l'impatto è inatteso, Annulla anteprima, correggere la regola e ricalcolare. Una preview non modifica contenuto, assegnazione o stato delle PEC.

## Confermare e seguire gli esiti

Per una preview con interessate maggiori di zero, usare **Conferma applicazione** entro 30 minuti; la conferma include il conteggio esatto. Prima verificare casella, regola, inclusione delle già elaborate e risultato atteso. Il worker rivalida proprietà del job, permessi, regola e stato di ogni PEC. Un messaggio cambiato o non più disponibile viene saltato; errori previsti sulla singola PEC sono isolati, mentre errori globali fermano il job. Non vengono inviate nuove PEC.

| Indicatore | Significato |
|---|---|
| PEC esaminate | Scansione effettuata durante preview |
| PEC interessate | Piano di modifiche effettive al termine della preview |
| PEC modificate | Modifiche applicate e committate |
| PEC saltate | Non più idonee, cambiate, non disponibili o altra causa riportata |
| PEC fallite | Errore della singola operazione, registrato senza annullare successi precedenti |
| PEC non elaborate | Residue dopo annullamento o arresto; differenza tra interessate e modificate/saltate/fallite |

Esempio illustrativo: 240 esaminate, 18 interessate, 14 modificate, 2 saltate, 1 fallita e 1 non elaborata in caso di arresto. La verifica è 14+2+1+1=18. Non sommare interessate a esaminate. In coda e In corso non sono esiti conclusivi; Completata con avvisi indica saltate, Completata con errori indica fallite, Fallita indica arresto del job. Annullata e Scaduta non implicano rollback. Se si annulla prima della conferma non cambia alcuna PEC; dopo la conferma si fermano batch futuri, non quelli già committati. Non rilanciare alla cieca l'intera regola dopo un arresto. Valutare i singoli esiti e ricalcolare solo dopo aver corretto la causa.

## Scaricare e leggere il report Excel

Per le nuove esecuzioni confermate e terminate il pannello espone **Scarica report Excel**. Occorre essere il proprietario del job con i permessi di gestione correnti sulla casella; non basta essere un altro amministratore. Il file XLSX è generato su richiesta, con foglio Riepilogo e fogli Esiti numerati. Riepilogo contiene identificativi, nome regola, orari UTC, stato, contatori e causa arresto. Esiti contiene ID PEC, esito, motivazione, codice; comprende anche le non elaborate. Le celle stringa sono testo, non formule; non sono inclusi oggetto, mittente, destinatario, corpo o allegati della PEC. Gli ID restano riservati. Il download viene registrato in audit.

1. Scaricare prima della scadenza: i job terminali vengono mantenuti per sette giorni. Non aspettare la scadenza per l'esportazione richiesta dal proprio processo.
2. Aprire il file con uno strumento compatibile XLSX. Verificare ID esecuzione e casella, orari e contatori. Filtrare gli Esiti per Fallita/Saltata/Non elaborata; usare il codice per l'assistenza. Una riga Modificata non prova che una PEC sia stata spedita o consegnata.
3. Conservare la copia secondo la policy aziendale. Il report non è un backup dell'archivio e non è ricostruito per job legacy già confermati senza esiti. Se non disponibile (HTTP 409), controllare stato, conferma, retention e versione. Non tentare di leggere tabelle del DB per ricostruire un report mancante.

## Verifica e manutenzione

Prima di una migrazione concludere o annullare i job attivi. Il backup applicativo non esporta i job/report transitori, quello fisico coerente sì; il ripristino applicativo li azzera. Lo schema 036 aggiunge `total`, `confirmed_at`, `failed_count`, `error_code` e `rule_run_results`; non riscrive le PEC. Verificare in lab: zero impatto, modifica parziale, cambio concorrente di stato, annullamento, revoca permessi, XLSX con testo che inizia con `=`, e nessun invio aggiuntivo. Misurare i tempi con il proprio archivio; non assumere throughput costante. Vedi [regole](workflow.md), [API](api.md), [backup](backup.md) e [collaudo](acceptance.md).
