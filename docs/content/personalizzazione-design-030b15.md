> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

# Personalizzazione e coerenza grafica (beta.15)

In Amministrazione > Personalizzazione, subito sopra Preferenze, l'admin può caricare/ripristinare un logo sidebar (PNG/JPEG/WebP, 1 MiB, 1600×600, statico). Il footer resta XtraPEC con versione e Developed by FDM91.

Card e filtri avanzati adottano padding e gap condivisi; il selettore colore delle etichette è compatto. Il logo sidebar può essere personalizzato dall'admin; l'attribuzione ufficiale resta nel footer a destra.

Logo: scritture solo admin autenticato con CSRF; immagine raster ricodificata tramite Pillow, metadati rimossi, nessun SVG/HTML/URL remoto, limite 1 MiB/1600×600; risposta autenticata PNG e nosniff. Audit senza contenuto immagine. Il backup database comprende il logo.

Design Policy canonica v2.0 (internal reference omitted). Collaudo completo React e PostgreSQL ancora richiesto.

Menu Azioni PEC singole e massive in popup fuori dalle tabelle, con altezza limitata al viewport. I cinque dialog/drawer usano un lifecycle condiviso di focus, Tab, Escape e ripristino; chiusura protetta durante salvataggio o invio. La verifica di layout Chromium misura le primitive, non la GUI React compilata. Il comando `python scripts/audit_ui_runtime.py --isolated-test-instance` è destinato esclusivamente a un ambiente di test con dati sintetici e Playwright installato; non salva password o sessioni.
