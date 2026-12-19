# Audit, syslog e checkpoint

## Consultare ed esportare

Da amministratore apri Audit e limita intervallo, attore, casella, azione e identificativo del messaggio. Gli operatori e manager possono consultare soltanto eventi consentiti dal proprio ambito. L'audit distingue azioni umane, token e worker; per analizzare un incidente correla timestamp, ID messaggio e attore, non solo oggetto. Esporta soltanto il perimetro necessario, in un'area protetta; non includere segreti in ticket.

## Retention e invio esterno

Amministrazione → Registro log e syslog: la retention dell'audit va definita secondo obblighi e policy del titolare, non confusa con cancellazione PEC. Il valore 0 mantiene audit; l'intervallo consentito dalla UI è 1–36500 giorni. Verifica prima di attivare la scadenza. Configura syslog host/porta/trasporto TLS o TCP, preferisci TLS con CA verificata. Testa la connessione e monitora arretrato e data ultimo invio. I checkpoint esterni aiutano a rilevare alterazioni, ma non costituiscono certificazione legale o protezione da un host completamente compromesso. Conserva i checkpoint in una destinazione separata protetta da scrittura non autorizzata.

## Checkpoint audit esterno
In manutenzione con tutte le scritture congelate e worker fermo, eseguire `python -m app.cli.audit_checkpoint create /private/checkpoint.json --writes-frozen` nell'ambiente backend; file nuovo, permessi 0600. Conservare copia indipendente protetta da modifiche/cancellazioni (ad es. storage WORM), fuori dal database e dal sistema controllato. Verificare con `python -m app.cli.audit_checkpoint verify /private/checkpoint.json`. Exit 2 se non corrisponde. Rileva modifiche e cancellazioni rispetto al cutoff del checkpoint; non certifica lo storico anteriore alla creazione, non è una firma temporale qualificata, non protegge dal possessore della chiave HMAC che possa anche sostituire il checkpoint. Non archiviare chiavi nel checkpoint; conservare la chiave applicativa originale. Nessun export automatico.

## Ricostruzione di un evento e verifica esportazione

In Registro audit restringi data/ora, casella, utente e tipo evento; se conosci ID PEC usalo per distinguere pratiche con stesso oggetto. Apri dettaglio per codice evento, descrizione e riferimento operatore; verifica i dati storici senza attribuirli automaticamente al nome utente attuale. Esporta solo l'intervallo necessario e conserva CSV in area protetta, verificando filtri e numero righe. Ripeti con manager e lettore per confermare ambito autorizzato; il filtro non aumenta visibilità. Un evento di lettura o download descrive attività applicativa, non esito PEC. Per sigilli controlla snapshot e campioni, non dedurre integrità dell'intero archivio da pochi record validi. Se compare mismatch, conserva evidenze e coinvolgi responsabile sicurezza; non riscrivere audit o rigenerare sigilli per eliminare l'avviso. Vedi [assistenza operatore](operator-support.md) e [logging](logging-settings.md).

## Rifiuto e report di esecuzione

`message.assignment_rejected` conserva la motivazione nel dettaglio audit cifrato. La proiezione del badge considera gli eventi pertinenti più recenti fino a 32 per PEC e rispetta la retention; non è un nuovo registro permanente. `rule.run_report_downloaded` registra il download del report con ID esecuzione. Il report non sostituisce audit o ricevute, e deve essere archiviato secondo i permessi applicabili.

Nel candidato 1.1.0, le azioni audit contestuali aprono il registro esistente filtrato per ID esatto del messaggio o dell’operatore. Gli eventi di risposta e inoltro sul messaggio originale distinguono tentativo SMTP, accettazione, esito parziale ed esito incerto. Non attestano la consegna certificata.
