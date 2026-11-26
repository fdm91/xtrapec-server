# Mobile e PWA — beta.17

Le liste diventano schede a larghezza schermo fino a 768 CSS px: mittente, oggetto, stato, data, etichette e azioni rimangono nello stesso record. Le tabelle amministrative, audit, rubrica, bozze e campagne seguono la stessa struttura. Nessuna variazione di permessi o dati. Su desktop restano tabelle. In Arrivo e Inviate ricerca, aggiornamento e Nuova PEC restano visibili; aprire **Filtri** per casella, stato, data, etichette, ricevute e **Filtri avanzati**. I filtri mantengono i propri valori e la paginazione continua sul server. Il pannello avanzato ha un distacco di 16 px dai filtri standard. Altri moduli adottano la stessa disclosure. I form lunghi di creazione sono richiudibili.

## Installazione come app

Usare il sito HTTPS in un browser compatibile. Android: aprire il menu di Chrome, selezionare Installa app o Aggiungi alla schermata Home; iOS: Safari, Condividi, Aggiungi alla schermata Home. I nomi delle voci dipendono dal browser. Logo ufficiale XtraPEC; il logo sidebar personalizzato non cambia l'icona installata. Non si tratta di un archivio offline: il service worker gestisce solo navigazioni `/`, sempre dalla rete, e mostra una pagina offline senza dati personali. API, allegati e operazioni SMTP non sono memorizzati o accodati.

Dalla beta.19, il viewport touch richiede scala fissa senza opzione zoom applicativa; browser/OS possono ignorare il vincolo. Zoom desktop disponibile.

## Conformità

La Design Policy v2.2 (`docs/UX_UI_DESIGN_SYSTEM.md`, `AGENTS.md`) è obbligatoria; test statici e fixture non sostituiscono browser SPA e dispositivo reale. Vedere il rapporto QA, build e installazione reale ancora da collaudare. Nessuna nuova migrazione.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).
