# Operazioni PEC, etichette e regole — beta.5

## Beta.14 — etichette e filtri

Ora le etichette delle sottocartelle IMAP usano il solo nome visibile (es. `Contratti`), colori casuali non-brand e modifica colore autorizzata. In arrivo e Inviate possono filtrare per etichette a livello SQL: [guida](etichette-filtri-030b14.md).


**Stato:** implementazione in beta di sviluppo, non installata sul server. I controlli di accesso sono verificati nel backend ma la build Vite completa va ancora effettuata.

## Operazioni
Per marcare una PEC come gestita, inserire una nota obbligatoria e confermare; l'API rifiuta richieste prive di nota o conferma. Per annullare, usare **Segna non gestita**. I messaggi che sono ricevute tecniche non hanno stati operativi. Gli operatori con sola lettura possono consultare e scaricare, non modificare.

Nello storico della PEC sono elencati eventi di audit per messaggio (autore e data) nei limiti dei permessi. Più messaggi possono essere selezionati per aggiornare lo stato o le etichette, dopo un controllo delle autorizzazioni per ogni messaggio.

## Etichette e regole
Un'etichetta può essere disponibile su più caselle PEC; è conservata come singola identità e associata alle caselle selezionate. Le etichette applicate compaiono nella tabella dei messaggi. L'editor di condizioni supporta una sola condizione oppure combinazioni annidate AND/OR/NOT, con eliminazione dei nodi e semplificazione.

## Paginazione e credenziali
I menu supportati consentono 20 (predefinito), 50, 100 o 250 elementi per pagina. I moduli casella consentono di riutilizzare le credenziali IMAP per SMTP PEC in creazione e modifica. I preset PEC sono modificabili prima del salvataggio.

**Non disponibili in questa beta:** archivi IMAP/Sent, SMTP per notifiche di sistema e reset password, report quote IMAP/alert 90%, assegnazione multipla a gruppi, invii massivi e altri requisiti elencati nella roadmap. Vedere le release notes per il perimetro dettagliato.
