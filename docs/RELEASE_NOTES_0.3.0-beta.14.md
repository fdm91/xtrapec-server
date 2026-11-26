# XtraPEC 0.3.0-beta.14 — Etichette IMAP, filtri e UI coerente

**Data:** 24/11/2026 · **Canale:** sviluppo beta · **Migrazione:** nessuna (schema invariato `013_imap_sources_archive`).

## Funzioni e correzioni

- Riparato il layout di "Cartelle IMAP e classificazione" e "Archivio PEC esterno" mediante il componente condiviso `UiPanel`, card con padding uniforme e pulsanti di discovery distinti. Anche il selettore iniziale durante la creazione della casella usa una card condivisa.
- Etichette automatiche per sottocartelle: una cartella `INBOX.Contratti` produce **Contratti**, non l'intero percorso. Per le etichette beta.13 già create, la riconciliazione rinomina soltanto etichette chiaramente automatiche quando non esiste una collisione e ricollega i messaggi delle cartelle effettivamente indicizzate. Non elimina etichette manuali, UID, EML o messaggi.
- Colori delle nuove etichette scelti in modo casuale da 16 colori distinti, evitando la palette principale blu/ciano della UI e, fino a disponibilità, i colori già occupati dalla stessa PEC. Colori modificabili da manager/admin in **Etichette e regole** con tracciatura audit. Le etichette già modificate da utenti non vengono ridipinte automaticamente.
- Posta in arrivo e Inviate: filtro per etichetta e presenza etichette, mittente, destinatario, oggetto, provenienza degli invii (XtraPEC/provider) oltre a ricerca, date, stato e lettura. Filtri SQL applicati **prima** di conteggio/paginazione e subordinati alle ACL messaggio/casella. Nuove opzioni di ricerca per Bozze e Campagne (campo testuale, PEC, allegati/stato).
- Controllo automatico `check_design_contract.cjs` ora rifiuta le sezioni IMAP senza il contenitore canonico; `check_release_lockfile.cjs` rifiuta la pubblicazione di un pacchetto senza lockfile npm versionato.
- `scripts/build_local_0.3.0-beta.14.sh` prova prima il lockfile della beta.13/.12/.11 solo con dipendenze identiche, altrimenti genera il lockfile mediante container temporaneo Node 22. La build delle immagini resta distinta dal deploy e non cambia Portainer.

## Sicurezza, compatibilità e limiti verificati

- Backend 148/148 test PASS su **SQLite isolato** (LDAP stub nei test). Test nuovi su nomi, colori, riconciliazione, autorizzazioni e filtri. Parsing TypeScript/TSX, i18n IT/EN, design contract, contrasto etichette e YAML/Bash controllati.
- Nessuna nuova migrazione database; ultima revisione `013_imap_sources_archive`. Nessun intervento su PostgreSQL, worker, volumi, archivi EML o chiave Fernet in esercizio.
- **Non verificato:** `npm ci && tsc -b && vite build` completo (npm registry non raggiungibile dall'ambiente di sviluppo), Docker reale, rendering nel browser desktop/mobile/zoom 200%, restore PostgreSQL+EML, riconciliazione sulla PEC reale e IAM/IMAP dei provider.
- Il lockfile ufficiale non è incluso in questo ZIP sorgente di sviluppo. Lo script può crearlo in sicurezza sulla VM con connessione npm: salvare poi `frontend/package-lock.json` nel repository e nel pacchetto definitivo PRIMA di una release pubblica. Non dichiarare un'immagine riproducibile basandosi su un file creato solo sulla VM.
- La riconciliazione collega fino a 500 messaggi già associati alla cartella per chiamata, ripetibile; per messaggi non ancora importati occorre la successiva sincronizzazione del worker. Se esiste un'etichetta manuale con nome uguale, non rinomina distruttivamente: la UI segnala la collisione.

## English summary

The canonical padded `UiPanel` now wraps both IMAP folder mapping and external archive forms. Imported `INBOX.Contracts` folders create short `Contracts` labels, selected from distinct, accessible non-brand colors, with a UI color editor. Existing indexed folder messages can be reconciled without changing UID or original EML. Inbox/Sent filtering by labels, label presence, address fields and sent origin is applied server-side before pagination; Drafts and Campaigns gain additional filters. The build-host script automatically reuses a validated prior npm lockfile or generates one with Node 22, but the lockfile must still be committed for a reproducible public release. 148 isolated SQLite backend tests pass; browser, npm/Vite build, PostgreSQL restore and live provider checks remain pending.
