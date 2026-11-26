# Centro notifiche e avvisi

## Ricevere e leggere gli avvisi

La campanella in alto mostra il numero di notifiche da leggere autorizzate; oltre 99 può mostrare 99+. Il pannello si aggiorna periodicamente (60 secondi nel frontend) e all'apertura, con pagine da 25. Un avviso non equivale a un nuovo messaggio PEC; può riguardare assegnazione, errore di sincronizzazione, quota o evento amministrativo secondo il ruolo. In accesso controllato la visibilità segue i diritti e le assegnazioni. La ricezione di un avviso non conferisce accesso permanente al messaggio: all'apertura l'ACL è rivalidata.

1. Apri la campanella e leggi titolo, tipo e ora. Seleziona la notifica per aprire il messaggio o la sezione pertinente (caselle/monitoraggio amministrativo a seconda dell'evento).
2. Se hai letto l'avviso ma la pratica è ancora da gestire, lasciala nello stato corretto. Una notifica letta non segna gestita la PEC. Segna tutte come lette modifica lo stato degli avvisi propri autorizzati, non le PEC.
3. La X sulla riga elimina quella notifica; **Elimina tutte** rimuove le notifiche proprie attualmente autorizzate, non solo quelle della pagina aperta. Non cancella le PEC, l'audit, le email già spedite o i job. Verifica di non aver bisogno del promemoria prima di eliminarlo.
4. Se il messaggio non si apre dopo una notifica, chiedi al manager se l'assegnazione è stata cambiata. Non tentare di raggiungerlo usando un URL copiato da un altro utente.

## Impostare i canali

In **Preferenze > Notifiche**, abilita Ricevi notifiche nel portale e Web Push e le categorie pertinenti (Nuove PEC e assegnazioni, Errori sincronizzazione; in Personal niente assegnazioni). Usa Salva notifiche. In **Email**, scegli le categorie disponibili, poi Salva preferenze email. Se compare Invio email non attivo sulla piattaforma oppure Disabilitato globalmente, le tue preferenze non possono attivare un servizio disattivato dall'admin.

In **Notifiche per casella PEC**, per ogni casella osserva la matrice Evento/Email/Notifiche. Le righe dipendono da modalità, ruolo e impostazioni globali. Imposta le categorie desiderate e usa **Salva casella** sulla card specifica. L'email errori/quota è limitata ai profili autorizzati, la preferenza globale prevale e il canale Web Push/in-app ha impostazioni condivise. Disabilitare un padre può azzerare opzioni figlie: se lo riattivi, rivedi anche le singole caselle e salva. Il consenso del browser resta separato.

## Web Push su un dispositivo fidato

Apri il portale tramite HTTPS. Nella sezione Notifiche Web Push disponibile nelle preferenze segui la richiesta di abilitazione e autorizza le notifiche del sito nel browser/OS. Una preferenza XtraPEC attiva non equivale al consenso del browser. Se hai scelto di non ricordartelo più, puoi riaprire la configurazione dalle preferenze. Se il dispositivo è condiviso, lascia disattivato il push: gli avvisi possono apparire sulla schermata di blocco. Per smettere di riceverli disattiva le preferenze pertinenti e revoca il permesso sito se non vuoi avvisi su quel dispositivo. Nessuna di queste azioni ferma la sincronizzazione PEC.

## Diagnosi di un avviso mancante

Controlla prima che esista una nuova PEC o assegnazione realmente visibile al tuo account. Poi campanella, preferenze globali, evento, casella, canale e salvataggi; per push controlla HTTPS, consenso browser, sistema operativo e sottoscrizione; per email chiedi all'admin se l'invio di sistema è configurato e se ci sono errori. Un provider di notifica email è distinto dall'SMTP della casella PEC. Se l'evento non è autorizzato, non riceverlo è corretto. Se manca solo l'avviso ma la PEC è presente, il problema è nel canale di notifica, non necessariamente in IMAP. Non usare le notifiche come unica lista di lavoro e non creare nuovi invii PEC per verificare la campanella. Per parametri vedi [preferenze](preferences-reference.md).
