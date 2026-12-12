# Personalizzazione e interfaccia

## Personalizzazione senza cambiare le autorizzazioni

Dalla sezione di personalizzazione amministrativa imposta logo, palette e preset disponibili. Valuta contrasto testo, focus, stati errore e leggibilità con temi chiaro/scuro e mobile. Salva e apri una sessione separata per verificare login e layout. Il singolo utente seleziona lingua e tema nelle preferenze consentite; il branding non modifica ACL o accesso. Usa soltanto immagini autorizzate e verifica limiti del caricamento. Non iniettare HTML, CSS o JavaScript arbitrario.

## Approfondimento


In Amministrazione > Personalizzazione, subito sopra Preferenze, l'admin può caricare/ripristinare un logo sidebar (PNG/JPEG/WebP, 1 MiB, 1600×600, statico). Il footer resta xtraPEC con versione e attribuzione ufficiale.

Il footer condiviso mostra la versione applicativa 1.0.0 anche prima del login e durante l’MFA; dopo l’accesso completo il controllo versione apre le informazioni sulla release. Il collegamento testuale **Developed by FDM91** punta al [profilo GitHub ufficiale](https://github.com/fdm91), apre una nuova scheda e rimane indipendente dalla personalizzazione amministrativa.

Card e filtri avanzati adottano padding e gap condivisi; il selettore colore delle etichette è compatto. Il logo sidebar può essere personalizzato dall'admin; l'attribuzione ufficiale resta nel footer a destra.

Logo: scritture solo admin autenticato con CSRF; immagine raster ricodificata tramite Pillow, metadati rimossi, nessun SVG/HTML/URL remoto, limite 1 MiB/1600×600; risposta autenticata PNG e nosniff. Audit senza contenuto immagine. Il backup database comprende il logo.


Menu Azioni PEC singole e massive in popup fuori dalle tabelle, con altezza limitata al viewport. I cinque dialog/drawer usano un lifecycle condiviso di focus, Tab, Escape e ripristino; chiusura protetta durante salvataggio o invio. La verifica di layout Chromium misura le primitive, non la GUI React compilata. Il comando `python scripts/audit_ui_runtime.py --isolated-test-instance` è destinato esclusivamente a un ambiente di test con dati sintetici e Playwright installato; non salva password o sessioni.

## Parametri — LogoIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `image_base64` | `str` | `Obbligatorio` | `min_length=4, max_length=MAX_ENCODED` | Logo raster codificato; limiti immagine e ricodifica server; non SVG. |

## Parametri — ThemeIn

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `preset` | `Literal['xtrapec', 'ocean', 'forest', 'plum', 'slate', 'custom']` | `'xtrapec'` | — | Preset tema piattaforma, xtrapec è predefinito. |
| `login_theme` | `Literal['system', 'light', 'dark']` | `'system'` | — | Tema login sistema/chiaro/scuro. |
| `primary` | `str` | `'#286acc'` | `pattern='^#[0-9a-fA-F]{6}$'` | Colore primario HEX custom con contrasto validato. |
| `accent` | `str` | `'#087e78'` | `pattern='^#[0-9a-fA-F]{6}$'` | Colore accento HEX custom con contrasto validato. |
| `force_theme` | `bool` | `False` | — | Impone il tema agli utenti se true. |

## Verifica di una modifica grafica amministrativa

Salva riferimento al preset attuale, modalità imposta o personale e logo già approvato. Carica solo un'immagine conforme ai limiti del form; non usare loghi contenenti dati personali o risorse remote. Seleziona il preset e valuta anteprima chiaro/scuro, login, sidebar, pulsanti, stati e contrasto; salva e prova in una seconda sessione e su schermo piccolo. Un tema personale non deve modificare autorizzazioni; un tema imposto prevale sul selettore personale. Non promettere che il logo cambi l'icona PWA: il branding dell'interfaccia e l'icona installabile sono distinti. Se la leggibilità peggiora, ripristina il preset precedente, verifica accesso al login e ai menu amministrativi. Non modificare CSS direttamente sul container per correggere un tema.


### Grafica delle schede

Aurora è la grafica predefinita delle schede riepilogative e delle caselle PEC: cinque curve statiche riprese dalla geometria Android. In Personalizzazione → Tema personale scegliere Aurora, Bubbles, Nessun tema (grafica precedente) oppure Eclipse, quindi Salva grafica. La scelta personale è indipendente dai colori e dall'aspetto chiaro/scuro/sistema; se l'amministratore impone il tema viene utilizzata Aurora. L'anteprima è isolata. La preferenza non modifica dati PEC, schema o permessi. API autenticata `GET/PUT /api/v1/branding/card-motif` (PUT con `motif`: `aurora`, `bubbles`, `none`, `eclipse`; risposta `motif`, `forced`). Scrittura CSRF, 403 se tema imposto, 422 per valori non validi. Nessun cambiamento al contratto precedente delle palette.
