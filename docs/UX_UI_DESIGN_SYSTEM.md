# Design Policy v2.26 — 27/11/2026 / 2026-11-27

**IT — obbligatorio.** Un rifiuto corrente verificato lato server sostituisce Non assegnata con badge rosso Rifiutata in lista/dettaglio tramite `AssignmentSummary`, tag semantico esistente e variante badge di `UiHelp` per hover/focus/tocco. Motivazione e operatore solo per gestori autorizzati, testo non HTML; nessuno stato workflow aggiuntivo. Non duplicare tooltip/CSS o chiedere lo storico per ogni riga; usare campo opzionale autorizzato e query batch. I rifiuti scaduti o superati non sono ricostruiti. Il badge Risposta è indipendente dal badge Rifiutata e non impedisce il rifiuto se la PEC è ancora Da gestire e non è presente un lease attivo. Tutti i gate IT/EN, accessibilità, design, documentazione e pubblicazione restano vincolanti.

**EN — mandatory.** A server-verified current rejection replaces Unassigned with the red Rejected badge in list/detail using shared `AssignmentSummary`, the existing semantic tag and the `UiHelp` badge trigger for hover/focus/tap. Actor and reason only for authorized curators, plain text; no new workflow state. No duplicated CSS/tooltip or per-row history request; optional authorized field and batched query. Expired or superseded rejections are not reconstructed. The Reply badge is independent of Rejected and does not prevent rejection for unmanaged mail without an active lease. All bilingual, accessibility, design, documentation and publication gates remain mandatory.

---

# Design Policy v2.25 — 26/11/2026 / 2026-11-26

**IT — obbligatorio.** Creazione e modifica regola condividono la medesima card/form completa con AND/OR/NOT e unità; in modifica aggiornare titolo, focus e scroll. Anteprima e lista descrivono le condizioni con articoli naturali e logica esatta. Fasi di simulazione e applicazione separate: mai avvisi di modifiche effettuate in fase di anteprima; percentuale determinata dai dati persistenti, indicatore indeterminato se totale sconosciuto, zero risultati termina automaticamente. Badge testuale semantico in fondo a destra con UiActionBar, azioni/report e wrapping; in corso blu, completata verde, avvisi/errori ambra, fallita rosso. Riutilizzare progress e badge condivisi; non usare il colore come unico segnale. Report disponibile solo per esecuzioni confermate e terminali con dati effettivi. Rispettare tutti i gate IT/EN, design, documentazione e pubblicazione.

**EN — mandatory.** Rule create/edit share the complete card and AND/OR/NOT/size controls, edit title/focus/scroll. Natural localized narrative preserves Boolean semantics. Separate simulation and application copy; never claim message changes during preview. Persisted progress, indeterminate if unknown total, zero impact completes automatically. Shared semantic progress and bottom-right textual badge/action bar with wrapping, blue running, green complete, amber warnings/errors, red failed. Color is not the only signal. Reports only for confirmed terminal executions with real outcome records. All bilingual/design/docs/publication gates apply.

---

# Design Policy v2.24 — 26/11/2026 / 2026-11-26

**IT — obbligatorio, prevale sulle precedenti varianti.** Il pulsante Filtri con conteggio deve essere sempre il primo controllo in alto a sinistra della toolbar/sezione della lista o tabella, prima dei dati, su desktop e mobile. Utilizzare esclusivamente `UiFilterDialog` e il suo allineamento condiviso; refresh adiacente e azioni di creazione a destra. Non spostare i filtri in header a destra, a fondo lista o dopo i dati; filtri avanzati dentro lo stesso dialog. I selettori di contesto, i picker operativi e la ricerca di navigazione non sono filtri. Salvataggio e conferme di scrittura in fondo a destra tramite `UiActionBar`, con wrapping. Informazioni accessorie di sezione (`UiHelp`) accanto al titolo nella card-header/summary, mai icona isolata; il click sul controllo non deve aprire/chiudere la disclosure. Errori, avvisi e conseguenze obbligatorie restano visibili. Regole: anteprima parlante localizzata prima del salvataggio e nella colonna Condizione, preservando precedenze AND/OR/NOT e azioni. Esecuzioni storiche: conteggio determinato server-side, conferma esplicita, stato persistente e annullamento non retroattivo; distinguere scansione, impatto e modifiche. Statistiche: ultimi sette giorni inclusivi UTC per default. Ogni modifica deve aggiornare test, catalogo sidebar, IT/EN e documentazione pertinente.

**EN — mandatory.** Filters with count always come first at the upper left of each list/table toolbar or section, before data, on desktop and mobile. Use shared `UiFilterDialog` and its alignment, refresh adjacent, creation actions on the right. Never place list filters on the right or below data; advanced filters stay in the same dialog. Context selectors, operational pickers and navigation search are not list filters. Save/write confirmations use the bottom-right shared `UiActionBar`, wrapping as necessary. Section help sits beside the header/summary title, never as a standalone icon; activating it must not toggle the disclosure. Keep mandatory warnings and errors visible. Rules have localized human-readable previews before save and in the Condition column, with correct Boolean grouping and actions. Historical execution requires server-calculated impact, explicit confirmation, persistent progress and non-retroactive cancellation. Statistics default to the last seven inclusive UTC dates. Update tests, sidebar catalogue, bilingual strings and relevant documentation in the same change.

---

# Design Policy v2.23 — 26/11/2026 / 2026-11-26

**IT — obbligatorio.** I pulsanti Salva e le conferme di scrittura vanno in fondo alla sezione o form (`UiActionBar`); header per azioni di navigazione/creazione/refresh, non salvataggio. Toolbar liste PEC: refresh e filtri a sinistra, Nuova PEC autorizzata a destra; wrapping senza overflow. Titoli grafici allineati al contenuto, distribuzione centrata sulla torta, tooltip con conteggi numerici localizzati su hover e focus; valori zero e stati vuoti gestiti. Icone Lucide coerenti per Rispondi, Rispondi a tutti, Inoltra accanto a EML originale e Azioni. MFA amministrativa prima di moduli/riassegnazioni/conferme; prova 90s monouso, non memorizzare credenziali/prove. Password temporanea richiede cambio dopo MFA e prima del workspace. Firme imposte: selettore e salvataggio del default assenti; avviso leggibile.

**EN — mandatory.** Save/write confirmations belong at the bottom of sections/forms via UiActionBar; header reserved for navigation/create/refresh. PEC toolbar refresh/filters left, authorized New PEC right, responsive wrapping. Chart headings aligned to contents, donut heading centered, localized numeric tooltip on hover and keyboard focus, zero/empty states handled. Consistent Lucide reply/reply-all/forward icons. Administrative MFA before forms/reassignments/confirmation; 90s single-use proof, no credential/proof persistence. Temporary passwords require replacement after MFA and before workspace. Enforced signatures hide default selector/save and explain policy.

---

# Design Policy v2.22 — 26/11/2026 / 2026-11-26

**IT — vincoli obbligatori, prevalgono sulle precedenti varianti.** La ricerca sidebar indicizza esclusivamente voci di navigazione e titoli realmente presenti di pagina, sezione e disclosure; niente campi, checkbox, valori, placeholder o singole parole del form come destinazioni. Un alias può puntare solo a una destinazione reale. Ogni aggiunta/rinomina/rimozione aggiorna contestualmente `frontend/src/lib/settingsSearch.ts`, `pageNames.ts` quando necessario, IT/EN, ACL, test di navigazione e manuali. Non reinserire Password (min. 12): il campo è Password, la sezione è Policy password.

I filtri di liste e tabelle sono raccolti nel `UiFilterDialog` comune, pulsante Filtri con conteggio, campi e azioni nel dialog, mantenendo le semantiche live/applica esistenti. La ricerca della sidebar, i selettori di contesto e i picker per assegnazione/configurazione non sono filtri di lista. Usare `UiHelp` (i) accessibile per spiegazioni accessorie e `UiField.help` per il singolo campo; mantenere visibili errori, vincoli obbligatori, conseguenze distruttive e avvisi di sicurezza. Non aggiungere sottocard solo per una checkbox. Tre grafici nella stessa riga desktop, area grafico delimitata, max tre contatori compatti per casella senza Totali. Badge e icone stato centrati con gap condiviso. Dialog breve con variante compatta. Risposta/inoltro direttamente nel lettore, sempre in base ai permessi; conservare azioni della lista. Nessuna nuova bozza per mera apertura, prefilling o cambio formato senza input; allegati/EML scelti esplicitamente sono contenuto. Nuovi componenti riusano primitive condivise e focus dialog anche annidati.

**EN — mandatory overrides.** Sidebar search indexes only real navigation entries and visible section/disclosure/page titles; not fields, checkboxes, placeholders, arbitrary words or values. Aliases resolve only to real destinations. Every section/menu change updates the catalogue, localization, permission/feature filtering, tests and documentation in the same change. List/table filters use the shared Filtri/Filters dialog with count and original live/apply behavior; context selectors, assignment/configuration pickers and sidebar navigation search are not list filters. Use accessible inline information helpers for ancillary copy; keep errors, required constraints, destructive consequences and security warnings visible. Compact three-chart desktop row and at most three inline mailbox counters; align status icons, compact confirmation, permission-based direct reader actions. Do not autosave a new draft merely for opening/prefilling/format switch; explicit attachments count. Shared nested modal focus/scroll handling.

---

# Design Policy v2.21 — Statistiche, controlli compatti e Sidebar Policy (0.6.0)

26/11/2026. I grafici desktop usano viewport SVG delimitato e valori scalati al dominio, mai progress verticale dimensionato dalla card. Dati reali autorizzati, intervallo esplicito, legend e stati vuoti. Checkbox autonomi senza sottocard se azioni di filtro/header, spaziatura titolo/descrizione separata, griglia notifiche evento × canale, indicatori stato con testo, badge per stati operativi, contatori con wrapping. Test effettivo del layout compilato necessario. **Sidebar Policy obbligatoria:** ogni modifica, aggiunta o rimozione a menu/sezione/opzione deve aggiornare nello stesso commit `frontend/src/lib/settingsSearch.ts`, traduzioni IT/EN, autorizzazioni e destinazioni e test `test_sidebar_search_040rc4.cjs`. Ricerca non deve esporre valori o segreti né eseguire azioni; controllo route e apertura sezione.

EN: bound desktop charts to SVG viewport and real authorized values, explicit dates/empty states, compact unboxed filter controls, separated copy, notification event/channel matrix, semantic text/dots and badges. Real compiled layout acceptance mandatory. **Mandatory Sidebar Policy:** every menu/section/option change updates the static search catalogue, bilingual labels, ACL/navigation and regression tests in the same commit. Do not index values/secrets or execute actions.

---

# Design Policy v2.20 — Composizione, identità e monitoraggio (0.5.0)

26/11/2026. Il polling non deve reinizializzare i form aperti: conservare snapshot delle scelte, aggiornare dati esterni separatamente. Composer con autosalvataggio personale serializzato, stato esplicito, allegati confermati alla chiusura/salvataggio, blocco di nuove scritture durante invio. Firma obbligatoria distinta dalla firma personale predefinita e validata dal server. Usare menu Azioni condiviso accanto a EML originale; corpo PEC su superficie leggermente più chiara, separare avviso busta e corpo con token di gap. Non mostrare controlli gestione/etichette inutilizzati. Stato mobile: pallino semantico e conteggio, nessun testo caselle; unknown distinto da online. Monitoraggio in sezioni distinte e statistiche solo desktop. Registro audit: titolo leggibile localizzato, codice grezzo sotto, email storica se disponibile. Identità attive di default, presenza con testo accessibile e indicatore semantico. Aspetto personale salvo imposizione admin, logo globale esclusivamente admin. Web Push e in-app condividono una preferenza; consenso del dispositivo resta distinto. Ripetere QA su SPA reale con viewport, temi, tastiera e ruoli.

EN: preserve open form edits across polling; serialize personal draft autosaves and final send, expose save state; use shared action menu and reader spacing tokens, distinguish mandatory/default signatures with server enforcement. Mobile status uses semantic dot and count, desktop-only statistics, separated monitoring, localized audit descriptions plus raw event codes and historical email when available. Personal palettes unless forced by administrator; administrator-only global logo. Unified notification preference, separate browser consent. Real compiled SPA acceptance remains mandatory.

---

# Design Policy v2.19 — Regole, ricerca, preferenze e recupero / Rules, search, preferences and recovery

26/11/2026. Le regole mostrano condizioni localizzate, azioni effettive (nomi autorizzati di assegnatario/gruppo, etichetta, stato) e stato di abilitazione, senza inventare nomi per identità non disponibili. Modifica e rimozione tramite menu Azioni; dialog focalizzato, stesso RuleBuilder e focus condiviso, nessuna applicazione retroattiva automatica. Ricerca: risultati distinti dai nav-item a quota fissa, altezza naturale, padding 12, gap 8, min 44 px, wrap, contrasto/token condivisi, scroll limitato; parole/prefissi nella lingua corrente e sinonimi tecnici, catalogo autorizzato senza dati/valori. Verificare coordinate effettive con `scripts/test_sidebar_layout_040rc6.py` oltre alla SPA reale. Preferenze: gruppi distinti email, in-app, Web Push; controlli per casella indipendenti e globali, salvataggio esplicito per casella. Nascondere una casella è preferenza admin personale e riguarda Panoramica, arrivo/inviate e i relativi conteggi server-side; mantenere Caselle, amministrazione, ACL, accesso diretto e sync. Non usare CSS per filtrare dati. Recupero: form condivisi e dialog focus-safe, input password e codice monouso, messaggi generici, errori localizzati, conferma esplicita per reset admin; nessun segreto in URL, audit, screenshot o storage browser. Non promettere un recapito non verificato. L'autenticazione forte e il server restano autoritativi. Test sintetici non equivalgono a collaudo SPA o security review.

EN: show localized rule conditions, actual authorized action names/labels/state and enabled state; reuse the rule builder and focused action dialog. No automatic retrospective application. Search results must use a separate shared natural-height control, 12px padding, 8px gap, >=44px touch area, wrap and bounded scrolling; localized word/prefix search and technical synonyms, authorized static catalogue only. Verify actual geometry and compiled SPA. Independent global/per-mailbox email, in-app and Web Push preferences; explicit per-mailbox save. Personal admin hiding applies to overview and Inbox/Sent counts/listings server-side, not administration, direct authorized access, ACL or sync. Recovery uses shared forms, masked passwords, one-time code entry, generic delivery response and localized errors, explicit admin confirmation; never put secrets in URL, audit, screenshots or browser storage. Preserve strong authentication and server enforcement; fixture tests are not full SPA/security acceptance.

---

# Design Policy v2.18 — Modalità di installazione, rubrica e audit mobile / Installation mode, contacts and mobile audit

25/11/2026. L'onboarding dell'owner autenticato con fattore forte richiede una scelta esplicita, non preselezionata, tra Uso aziendale e Uso privato; conferma definitiva server-side, nessun controllo per cambiarla in seguito. In privato nascondere gruppi, ruoli, smistamento, LDAP e azioni aziendali; preservare le primitive comuni, i dati e l'accesso amministrativo. Associazione esclusiva utente/casella e preferenze di visibilità in Panoramica e push dell'admin separate dalla sincronizzazione. Rubrica: menu condiviso con Conversazioni, modifica e rimozione autorizzate; dialog paginato, ricerca esatta dell'indirizzo sul metadata dei messaggi, ACL prima di conteggio e paginazione; aggiunta contatto precompilata dal menu PEC, senza riempire campi non noti. Le rubriche personali rimangono private. **In arrivo: Tutti di default**, prevale sulla precedente v2.1; spam separato e nessuna modifica agli stati persistiti.

Mobile: a <=768 px padding effettivo 16 px su tutti i lati delle card KPI e delle schede delle tabelle, distacco tra record >=16 px; inset dei wrapper e filtri dalla scala condivisa, senza doppia cornice/padding quando un pannello genitore lo fornisce. Non aggiungere padding a ogni controllo indiscriminatamente. Testare coordinate e stili calcolati, 320–1920, orizzontale e verticale, IT/EN, chiaro/scuro, tutti i ruoli, disclosure/dialog aperti, focus e safe area. Test di fixture e audit statico non sostituiscono l'intera SPA compilata. Contrasto e leggibilità devono rimanere verificabili.

EN: strong-authenticated owner onboarding requires an explicit unselected, irreversible enterprise/private choice; no later switch. Private mode removes enterprise controls without weakening server ACLs. One-to-one mailbox binding, separate admin dashboard visibility and push preferences; sync unaffected. Use shared contact actions and paginated focused dialogs; exact address metadata search with ACL before totals and paging; prefilled contact creation only for known addresses, keep personal contacts private. Inbox defaults to All (supersedes v2.1); Spam stays separate. At <=768 px, KPI and responsive record cards require 16 px padding on all four sides and >=16 px inter-record gap; reuse shared wrapper/filter insets and avoid double padding. Computed-style fixtures and source audits are not a compiled SPA audit; real all-role bilingual themed responsive and keyboard acceptance remains mandatory.

---

# Design Policy v2.17 — Dialog focalizzati e ricerca globale / Focused dialogs and global search

25/11/2026. Il menu Azioni deve eseguire l'azione diretta o aprire soltanto il dialog pertinente (`UiInfoDialog`, `UiActionBar` e focus condiviso), non l'intero lettore. Riusare `ui-drawer-wide` per lettore e composer (max 1240 px, mobile adattivo), non creare varianti per pagina. Gli assegnatari effettivi sono mostrati con lo stato sintetico e `UiHelp`, tooltip accessibile hover/focus/touch con elenco a righe; impedire propagazione del click all'apertura PEC. Non mostrare assegnatari ritirati come operativi. Ricerca globale sidebar con `UiSearchInput`, token condivisi e catalogo statico IT/EN mantenuto insieme alle impostazioni: limitare risultati alle pagine e funzionalità autorizzate, non indicizzare valori, dati privati o segreti; navigare, espandere e evidenziare la voce renderizzata senza azioni automatiche. Se un campo dipende da profilo/casella/modalità, indicare la selezione necessaria. Collaudo effettivo SPA, temi, viewport, tastiera e touch ancora obbligatorio.

EN: Actions must perform the chosen direct operation or open only its focused shared dialog; reuse focus and shared action primitives. Reader and composer use the same wide responsive drawer. Show effective assignees via concise status and shared accessible UiHelp tooltip, without triggering the reader or treating retired identities as current assignments. Global sidebar search reuses UiSearchInput, shared tokens and a maintained bilingual static settings catalogue, restricted to permitted navigation/features; never index values, private data or secrets. Navigate, expand and highlight actual controls, never execute actions automatically. Conditional controls may require selecting a profile/mailbox/mode. Actual SPA, theme, viewport, keyboard and touch acceptance remains mandatory.

---

# Design Policy v2.16 — Impersonificazione amministrativa / Administrative impersonation

25/11/2026. In Elenco utenti riusare `UiActionMenu`: Impersona utente solo per account non admin attivi; verifica TOTP/passkey in unico dialog con `UiField`, `UiActionBar`, focus condiviso, stato pending e errori IT/EN. Non mostrare o salvare segreti. Banner di contesto condiviso, semantica warning con testo esplicito, nominativi admin reale/utente, scadenza e ritorno; sticky nell’area di lavoro e ripetuto nel drawer PEC, wrap e token, nessuna modifica al layout ordinario fuori dalla modalità. Alla scadenza mostrare stato non disponibile, mai privilegi admin impliciti. Ricaricare la SPA e invalidare le schede obsolete al cambio contesto; nessun dato admin mescolato alla vista target. La vista è sola consultazione, azioni operative non autorizzate dal backend anche se visibili per valutazione dei diritti; account/security/registrazione push non disponibili. Audit identifica separatamente attore e destinatario. Il backend è fonte di verità; verificare contesto obsoleto, IT/EN, temi, keyboard, responsive e browser/WebAuthn reale. Nessuna dichiarazione di conformità basata solo su test statici.

EN: reuse shared user action menu and a single focus-managed strong-factor dialog, with pending/error state and no secret storage. Shared warning context banner identifies real admin, target, expiry and return; sticky workspace, repeated in reading drawer, token-based wrap and unchanged normal layout. Explicit expired state, never implicit administrator fallback. Reload workspace on context changes and invalidate stale tabs; read-only backend allowlist, preserve real effective ACL, block account/security/push writes. Audit distinguishes actor and target. Test actual bilingual themed responsive SPA, keyboard and browser WebAuthn; static checks alone are insufficient.

---

# Design Policy v2.15 — Composer HTML e posta inviata controllata / HTML composer and controlled sent mail

25/11/2026. Riutilizzare `BodyComposer`, `MailHtmlView`, `UiField`, `message-view-toggle`, `action-group` e `message-html`; nessun CSS dedicato alla pagina. Testo semplice/HTML con stato accessibile, conferma prima della perdita di formattazione, anteprima server-side con firma in iframe sandbox senza script, rete o link attivi; mai inserire markup utente nel DOM principale. Distinguere codice HTML da anteprima visiva. I pulsanti di formattazione conservano selezione/focus. Gli assegnatari della posta inviata controllata usano le stesse azioni e primitive dei ricevuti; distinguere non assegnata e visibilità dell'autore, non inventare autore o gruppo. Backend fonte di verità; verificare revoca e accesso diretto, IT/EN, desktop/mobile, tastiera e temi. Test statici non sostituiscono SPA reale.

EN: reuse shared composer, sandboxed mail renderer, field/toggle/action primitives; no page-specific CSS. Accessible plain/source modes, confirm formatting loss, server-rendered signature preview with no script/network/active links or raw markup in app DOM; preserve selection/focus. Sent controlled-mail assignments reuse existing shared controls and distinguish unassigned/author visibility without invented attribution. Server ACL is authoritative. Actual bilingual responsive/keyboard/theme SPA acceptance remains required.

---

# Design Policy v2.14 — Assegnazioni e composizione / Assignment and composition (0.4.0)

- Il drawer di lettura PEC usa la variante condivisa `ui-drawer-wide` (1240 px massimi, non oltre viewport; full screen mobile); composer e altri drawer mantengono larghezza corrente. Focus e scroll condivisi invariati.
- Assegnatari: `ui-section-stack` con gap canonico, `principal-picked` con padding condiviso, nome separato dal pulsante di rimozione con icona e label accessibile; nessun testo ambiguo. In lista, stato assegnazione e nomi distinti dallo stato operativo, contenuti con wrap, nessuna nuova query per riga. Azioni Assegna e Aggiungi etichetta distinte. Card Da assegnare prima di Da gestire, filtro omonimo limitato al perimetro gestito.
- In composizione, Rispondi a tutti include destinatari originali TO/CC autorizzati, esclusa la casella corrente; mai inferire o copiare CCN dal messaggio. Il destinatario obbligatorio della sola risposta è un chip immutabile e accessibile; CCN è nascosto se negato. Il lucchetto rosso con testo accessibile e tooltip/focus indica il nominativo dell’operatore; disattivare entrambe le azioni di risposta quando bloccate. Usare primitive e token condivisi.
- EN: wide message-reading drawer only (1240 px cap, viewport bounded, mobile full width); shared spacing/focus, distinct principal name and accessible remove control; assignment metadata distinct from workflow state, batch-loaded. Assign/Add label separate. Unassigned card precedes To handle, manager-scoped filter. Reply all includes original visible To/Cc excluding the sending mailbox, never copies Bcc. Mandatory recipient chips and red lease icons use shared semantic styles and accessible names; both reply actions are disabled for an active lease. Denied Bcc is hidden. Test actual compiled SPA and both languages before promotion.

- Firme: nome e formato espliciti, selezione scoped nel composer, editor testo/HTML con anteprima non eseguibile, sanitizzazione server-side; nessun caricamento esterno. Preferenze personali solo se autorizzate. Bozze: opzione privata/gruppo e nome gruppo visibile, distinzione tra consultazione/modifica, mantenere i permessi del messaggio originale. Dialog ritiro identità: contatore per casella e scelta esplicita per ciascuna, avviso su Ignora, non rimuovere lo storico gestito. PST: avviso esplicito EML ricostruito, mai badge di prova originale.
- EN: named text/HTML signatures, scoped selector, inert preview and server sanitization; no remote resources. Personal signatures only when allowed. Private/group draft visibility and group name, separate view/edit rights, original message ACL preserved. Identity retirement requires an explicit decision per mailbox with counts and an Ignore warning; retain managed history. Reconstructed PST EML must be labelled, never shown as original proof. Actual desktop/mobile SPA validation remains mandatory.

---

# Design Policy v2.13 — Aggiornamenti RC1 / RC1 updates

Nel dialog versione autenticato usare le primitive condivise, stati veritieri e link ufficiali con `noopener noreferrer`. Percorso ordinato esplicito e stato compatibilità non verificabile distinto da aggiornamento disponibile. Avviso amministrativo passivo nel footer riusa `footer-version`, non modifica attribuzione e non compare prima del login. Nessun CSS ad hoc, nessun aggiornamento automatico dei container. IT/EN e verifica SPA reale obbligatori.

EN: shared authenticated dialog, truthful states, official safe links, ordered tested path and distinct unverified compatibility. Passive admin footer notice reuses the existing version control; keep attribution and unauthenticated layout. No page-specific CSS or automatic container upgrades. Actual SPA/IT/EN acceptance required.

---

# Design Policy v2.12 — Versione autenticata e spazio disco (beta.30)

25/11/2026. Footer attribuzione invariata, versione testuale in login/MFA e pulsante accessibile solo dopo login completo, con target touch condiviso. Dialog `UiInfoDialog` e `UiDetailList`, note locali IT/EN, verifica esplicita e stati reali dal backend; nessun aggiornamento automatico. In Monitoraggio usare griglia health e progress condiviso con token semantici warning/negative, percentuale e testo stato; dati scaduti/indisponibili non equivalgono a zero o normale. Soglie >80%/>90% calcolate prima dell'arrotondamento. Nessun dato remoto inventato. Preservare tema e responsive, test reale SPA ancora obbligatorio.

EN: preserve attribution, plain version on login/MFA and accessible version button only after completed login; shared dialog/detail list, localized local notes, explicit check and truthful states. Reuse health grid/progress tokens, distinguish stale/missing from normal, thresholds evaluated before rounding. No invented remote filesystem values. Actual SPA acceptance remains required.

---

# Design Policy v2.11 — Dati tabellari e dettagli operativi (beta.27)

25/11/2026. I valori primari, sottotitoli e metadati nelle tabelle devono essere blocchi distinti (`UiStackedCell`), non testo concatenato. Le categorie sono un elenco leggibile, espandibile nei piani e completo nel dettaglio. Per i dettagli strutturati usare `UiInfoDialog` con contenuto React e `UiDetailList` semantico label/valore, su due colonne desktop e una mobile, senza card annidate. Hash, percorsi e nomi lunghi vanno a capo; gli stati derivano dal server; durata e dimensioni sconosciute non sono zero. Azioni header senza separatore da footer. Riutilizzare token e focus dialog, IT/EN e test. Non confondere test destinazione, verifica archivio e restore.

EN: separate primary/secondary table values in `UiStackedCell`; show expandable categories in plans and complete structured categories in details. Use shared `UiInfoDialog` with React children and semantic `UiDetailList`, two columns desktop / one mobile, wrapping long identifiers. Keep actual server states and distinguish probes, archives and restores. Header actions have no footer divider. Retain prior accessibility and localization contracts; actual SPA remains a gate.

---

# Design Policy v2.10 — Backup e ripristino (beta.26)

Normativa 25/11/2026. Amministrazione usa disclosure condivisa inizialmente chiusa, piani, profili e cronologia in sezioni/pannelli canonici. Selezione esplicita di tutte le categorie con checkbox native e preset; nessuna scelta nascosta o trasferimento automatico. Form provider specifici, campi segreti write-only, aiuti solo su parametri tecnici; operazioni, catalogo paginato e stato server reale. Tabel­le responsive con label localizzate e menu azioni comune; conferma ripristino isolato e sessione forte recente lato server. Distinguere test destinazione, verifica archivio, restore isolato e DR reale. Non inventare esiti o dichiarare conformità da fixture. Riutilizzare token e primitive, IT/EN e test; build e SPA reale restano gate.

EN: use canonical collapsed Administration disclosure, shared plans/profile/history panels, explicit native checkboxes and presets, typed provider fields and write-only secrets, technical contextual help, paginated responsive tables with shared actions, isolated-restore confirmation and server-enforced recent strong login. Distinguish probe, archive verification, isolated recovery and actual DR. No fake states or fixture-only conformance claims. Full compiled SPA/IT/EN remain gates.

---

# Design Policy v2.9 — Ricerca, stato disabilitato, notifiche e attribuzione (beta.25)

Normativa 25/11/2026; prevale sulle precedenti indicazioni incompatibili.
- Tutti i campi testuali di ricerca usano esclusivamente `UiSearchInput` in `UiPrimitives.tsx`, con icona lente, superficie soft, bordo, focus, altezza e padding condivisi; modello canonico: Elenco utenti. Elenco gruppi usa anche la stessa griglia. Non applicare il componente a normali campi di configurazione o filtri specialistici (date, select, indirizzi destinatari). Nessuna copia di `.search-box` nel CSS legacy. Test statico obbligatorio nel design contract; misurare lo stile calcolato su tutti i consumer.
- Casella PEC disabilitata: testo e bordo card con token semantico warning/arancio, anche se selezionata; non verde. Il testo esplicito rimane, con contrasto verificato; comportamento ACL e sync invariato.
- Donate me esclusivamente ultimo link testuale HTML del footer comune dopo attribuzione Developed by FDM91 e logo, sia login sia applicazione, wrap mobile. Nessuna card, sezione, pulsante, opzione o testo placeholder nella GUI. URL ufficiale statico nei sorgenti `projectDonation.ts`, nullo finché non fornito dal titolare (link omesso, non fittizio). Non configurabile via API/DB/env.
- In Utenti assegnati/permessi: tentativo di aggiungere un amministratore informa tramite dialog condiviso che dispone già di visibilità globale; backend rifiuta nuove associazioni ridondanti, non elimina quelle storiche. Dialog unico, focus e tasti leggibili. Notifiche: X per singolo elemento e Elimina tutte; separate dal pulsante di apertura, operazioni server-side, conteggi/paginazione autorizzati, no centinaia di elementi DOM. Monitoraggio: niente tile database ridondante; mostra syslog se abilitato, stato, timestamp, coda, esito test, non equiparare trasporto riuscito ad archiviazione.
- EN: one shared icon search control, identical users/groups layout; semantic warning border and label for disabled mailboxes. Static author-owned donation anchor exclusively at the end of the common footer, hidden until official URL supplied; no placeholder card. Informative admin-assignment dialog and server-side prevention of new redundant assignments. Notification dismiss controls are separate from navigation, with bounded server pages and exact authorized totals. Hide redundant database tile; collector status must distinguish transport from retention/durability. Run `scripts/test_ui_030b25.py` and full compiled SPA gate before RC1.

---

# Design Policy v2.8 — Azioni esplicite, tabelle nei dialog e donazioni (beta.24)

Normativa 25/11/2026, prevale sulle precedenti regole incompatibili.
- Caselle PEC: accanto a Test connessioni usare pulsante Disabilita (`btn-danger`) o Abilita (`btn-primary`) secondo stato server. Disabilita apre un solo modal con conferma, chiarisce nascondimento e sospensione sync e conservazione storico; nessun checkbox o salvataggio generale richiesto. PATCH solo active, UI pending e feedback; mai reintrodurre active nel salvataggio ordinario. Backend obbligatorio.
- Utenti e gruppi: ordine Elenco utenti, Elenco gruppi, Ruoli PEC. Tabelle piccole nei dialog adottano variante condivisa `ui-table-compact` con min-width zero, layout controllato e wrap email/identità/azioni; mobile conserva schede e label semantiche. Misurare scrollWidth/clientWidth del contenitore, non solo viewport. Non mascherare overflow con hidden o abbreviazioni illeggibili.
- Donate me: card statica distinta, di proprietà del progetto e dell'autore, mai campo configurabile da amministratore o endpoint, mai override via `.env`. URL ufficiale solo costante sorgente maintainer, nessuna destinazione di pagamento finché non fornita e verificata. Nessuna funzione a pagamento. Niente pulsanti finti o link inventati.
- EN: mailbox actions beside Test connections, danger Disable with one explicit confirmation, primary Enable; independent active-only patch with server state and feedback. Users, Groups, PEC roles order. Small dialog tables use shared compact min-width-zero wrapping variant; measure local scroll overflow and preserve mobile cards. Donate me is author-owned release constant, no admin/database/env override, no unverified payment destination. Run beta24 fixtures and actual compiled SPA validation; fixtures are not full acceptance.

---

# Design Policy v2.7 — Allineamento e semplificazione (beta.23)

Normativa 25/11/2026. Prevale sulle indicazioni incompatibili.
- Campo con e senza UiHelp nella stessa griglia deve riservare lo stesso spazio label: 24px desktop, area touch canonica mobile. Usare primitive condivise, verificare in browser coordinate dei controlli, non soltanto bottom align delle azioni. Con testo lungo prevedere wrap e reflow, non riduzione font. Su mobile una colonna.
- Tutti i record-card mobili sotto toolbar/ricerca mantengono almeno 16px di distacco tra bordo toolbar e primo record; regola condivisa delle tabelle, non fix isolato Rubrica. Suggerimenti indirizzo da rubrica sempre testo allineato a sinistra, wrap su indirizzi lunghi, stesso componente per TO/CC/BCC desktop/mobile.
- Elenco gruppi come utenti: azioni Modifica, Utenti assegnati, Permessi, tre dialog con focus comune; elenco paginato, form nuovo gruppo su richiesta, LDAP read-only per nome/appartenenza. Ruoli globali Utente/Admin, ruoli PEC solo nel relativo editor. Nessuna conversione automatica legacy che possa elevare accessi. PEC disabilitata resta visibile solo in configurazione admin e non nelle liste operative, nessun filtro solo offline, niente presa visione personale. Invii massivi nascosti anche agli admin se globalmente disabilitati. Backend fonte di verita.
- Web Push reminder solo autenticato, compatibile e abilitato, mai sopra setup MFA; click per consenso browser, opt-out persistente per account con istruzione esatta Preferenze > Notifiche > Notifiche Web Push. Non interrompere l'accesso se non disponibile. Configurazione IP con helper tecnici, test e motivo del risultato; non inventare IP client.
- EN: reserve identical shared label height with/without help, measure controls in browser, wrap on long text. Mobile search-to-record gap >=16px, left aligned contact suggestions. Groups mirror users with separate edit/member/permission dialogs. Only User/Admin editable global roles; preserve legacy restrictions until explicit migration. Disabled mailboxes excluded from workspace, offline-only filter and personal acknowledgement removed; global bulk off hides nav for all. Accessible push opt-in reminder with persisted suppression, no forced prompt; proxy IP test explicit. Run all source gates, `scripts/test_ui_030b23.py` and real compiled SPA audit before claiming compliance.

---

# Design Policy v2.6 — Nomi delle pagine, tooltip e spaziature (beta.22)

Normativa, 24/11/2026. Prevale sulle precedenti indicazioni incompatibili, in particolare sul modal di aiuto v2.5.

- Ogni destinazione della sidebar ha un unico nome localizzato, dichiarato in `frontend/src/lib/pageNames.ts`: voce menu, breadcrumb e `UiPageTitle` (h1) riusano la stessa chiave. Nessun sinonimo fra le tre superfici, anche in IT/EN. Badge/contatori non fanno parte del titolo. Regole ed etichette è il nome canonico; Sicurezza è una pagina personale per tutti i ruoli, distinta da Preferenze.
- `UiHelp` è un tooltip informativo non interattivo, senza click obbligatorio né modal: pointer enter su icona = apertura, pointer leave = chiusura immediata; focus da tastiera e attivazione touch accessibili, Escape/blur e click esterno chiudono. Testo breve, nessun link o controllo nel tooltip; popup confinato nel viewport. Aggiungere solo per configurazioni realmente ambigue o tecniche; niente duplicazione della label o spiegazioni banali. Formati, requisiti e rischi essenziali devono restare leggibili inline quando necessari. Il comportamento richiesto (non hoverable fuori dall'icona) non dimostra conformità WCAG 1.4.13 integrale.
- Padding e gap sono misure distinte: ogni pannello autonomo ha padding su tutti e quattro i lati (24px desktop >768, 16px mobile/tablet <=768), e gli elementi fratelli hanno gap da token. `.ui-section` è grid con gap 16px; gruppi checkbox `.ui-pref-checks` hanno gap 12px fra bordi e `.ui-checkline` ha padding 12px su tutti i lati. Form e sottosezioni distano almeno 16px; niente checkbox adiacenti o incollate ai campi seguenti. La variante embedded resta senza doppia cornice/padding quando il disclosure lo fornisce. Eccezioni: celle tabellari/controlli di selezione e toolbar a tutta larghezza usano le rispettive primitive. Non aggiungere margin/padding arbitrari a singole pagine.
- Prima di ogni release eseguire `node scripts/audit_spacing_030b22.cjs`, `node scripts/check_design_contract.cjs`, `node scripts/audit_ui_source.cjs`, fixture Chromium e audit runtime dell'intera SPA compilata isolata, includendo sezioni aperte, checkbox, modali, tutti i ruoli, IT/EN, temi e viewport. Verificare coordinate reali dei bordi; una scansione sorgente e fixture non attestano che ogni schermata sia priva di difetti. Se build o browser reali non disponibili, documentare esplicitamente il gate non completato.

**EN:** menu, breadcrumb and page h1 use the same localized route title registry. Security is a personal page for every role. Contextual help is reserved for genuinely complex controls; pointer hover opens immediately and pointer exit closes immediately, keyboard focus/touch access and Escape remain available, no interactive content. Essential constraints stay visible. This requested non-hoverable tooltip is not a claim of full WCAG 1.4.13 conformance. Independent four-side panel padding (24 desktop/16 at <=768), shared section grid gap 16, checkbox group gap and checkbox padding 12, no touching siblings; preserve embedded and table exceptions. Run full-source and actual compiled-application regression audits, not fixture-only acceptance.

---

# Design Policy v2.5 — Titoli, aiuto contestuale e monitoraggio (beta.21)

Normativa per tutte le release future; prevale sulle indicazioni precedenti incompatibili.
- Un unico titolo h1 per pagina, senza eyebrow, kicker, intestazioni di categoria sopra il titolo, ne in italiano ne in inglese. Anche i drawer hanno un solo titolo. Sottotitolo solo se utile; no microcopy ridondante.
- Per campi complessi e impostazioni tecniche usare il componente condiviso UiField con help contestuale / UiHelp: icona informativa accanto alla label, click/touch/tastiera apre un piccolo dialog in sovraimpressione, testo IT/EN con scopo, formato, esempio, default e rischio ove pertinente. Non usare hover come unico accesso, non annidare controlli interattivi nella label, mantenere focus trap/Escape e restituzione focus. Niente segreti negli esempi. Gli avvisi operativi critici restano visibili.
- Ogni pulsante affiancato a input/dropdown si allinea al bordo inferiore del controllo, non al centro del gruppo label+controllo. Usare UiFieldActionRow / ui-field-action-row condiviso; su mobile wrap coerente, nessun ritaglio. Verificare coordinate effettive in browser.
- Monitoraggio sempre visibile in Amministrazione (non disclosure): snapshot automatico all'ingresso, polling ogni 30 s quando visibile, refresh manuale senza nuovi accessi IMAP; data/ora snapshot e ultima verifica effettiva, stale/error/never distinti, stati con pallino semantico e testo. Stato online solo da SELECT IMAP riuscita documentata, offline dopo 3 fallimenti primari, degradata prima della soglia, sconosciuta se mai verificata, sospesa se disattivata. Indicatori worker e code leggibili; non confondere refresh dello snapshot con un nuovo test del provider. Integrità audit separata, campione automatico iniziale di massimo 100 eventi recenti, batch manuale esplicito di massimo 500 dalla UI, esiti e limiti consultabili tramite (i). Nessuna scansione illimitata automatica.
- EN: one page/dialog title, no eyebrow or category heading. Contextual clickable help beside complex labels via shared accessible dialog, with purpose, format, example, limits, localized IT/EN. Align field action buttons to control bottom, not label+control center; responsive wrap. Always-visible health overview, immediate fetch, 30s visible polling and manual snapshot refresh, actual verification timestamps, semantic dot plus text, unknown/degraded/offline/paused/stale distinct. Audit verification remains bounded and separate (initial sample of up to 100 recent events; explicit manual batches of up to 500); no fake healthy state or unlimited automatic scans.

---

# Design Policy v2.4 — Single disclosure surface (beta.20)

- Amministrazione e Preferenze: una sola superficie per sezione, summary unico, corpo con padding canonico; niente card/titoli duplicati. Sezioni chiuse inizialmente, form non rimontati al toggle. LDAP mostra direttamente i campi e le azioni, senza secondo pulsante Configura; salvataggio bloccato finché i valori server non sono caricati. Sottosezioni funzionalmente distinte ammesse senza bordi ridondanti. Riutilizzare UiPanel variante embedded, non mascherare card con CSS.
- EN: one surface and summary per settings disclosure, preserve form state, no nested duplicate title/border/padding, LDAP form directly available after expansion. Keep meaningful subsection headings and actions.

---

# Design Policy v2.3 — beta.19 (24/11/2026)

- Il preset amministrativo deve colorare tutte le superfici principali, navigazione, bordi, testo, login e accenti, in chiaro e scuro; semantica degli stati invariata. La preview sintetica usa gli stessi token in iframe sandbox senza script, rete o dati reali, e non modifica il tema salvato. Footer login usa il colore secondario del tema, non un valore fisso.
- Tutte le sezioni di Amministrazione e Preferenze inizialmente chiuse mediante disclosure condivisa; mantenere stato form durante apertura/chiusura.
- Mobile touch: viewport maximum-scale=1, user-scalable=no, senza opzione applicativa e ignorando la precedente preferenza locale. Desktop zoom invariato. Browser e OS possono comunque ignorare il limite; nessuna dichiarazione di conformità WCAG completa. Questo sostituisce le indicazioni storiche confliggenti.
- EN: full light/dark platform palette, shared tokens and isolated synthetic preview; theme-aware sign-in footer. Administration and Preferences initially collapsed; no app-level mobile zoom override. Browser/OS overrides remain possible.

---

# Design Policy v2.2 — Mobile e PWA (normativa, beta.17)

Questa sezione prevale sulle precedenti indicazioni incompatibili. Approvazione requisiti: 24/11/2026. Leggere prima di qualsiasi modifica UI, anche da agenti AI e nuove chat. Desktop e mobile sono due presentazioni degli stessi dati, permessi, azioni e componenti, non due applicazioni.

## Viewport, densità e accessibilità
- Breakpoint strutturale condiviso: fino a 768 CSS px inclusi, layout a schede verticali; da 769 px tabelle desktop con larghezze minime e scorrimento confinato se necessario. Test 320, 360, 375, 390, 412, 768, 1024, 1920 px, orientamento orizzontale e verticale, IT/EN, chiaro/scuro, testi lunghi e vuoti. Misurare DOM e screenshot reali, non solo assenza di overflow a livello documento.
- Pagina mobile: margine 12 px, gap e padding card 16 px, distanza interna 8/12 px; header compatto, safe area, titoli 22/18 px, corpo 14 px, metadati 12 px, campi testuali 16 px (evita zoom automatico iOS), azioni touch 44 px. Nessun elemento può imporre un min-width superiore al contenitore. Non nascondere problemi con overflow-x:hidden sul body.
- Non comprimere colonne fino a spezzare parole, pulsanti o badge. A capo agli spazi; solo indirizzi/UUID lunghi possono spezzarsi su tutta la larghezza. Troncamento consentito esclusivamente per anteprime con dettaglio accessibile. Pulsanti e icone non devono essere deformati; label brevi su una riga, quelle lunghe a parole intere.
- Su browser mobile touch e PWA mobile, viewport width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no (richiesta utente); preservare zoom desktop, ingrandimenti di sistema e preferenze di accessibilità del browser; non intercettare pinch o disattivare funzioni OS. I browser possono ignorare il limite: non promettere un blocco assoluto. Il blocco dello zoom richiesto e una deroga al requisito di ridimensionamento testo WCAG: non dichiarare piena conformità WCAG. Offrire preferenza locale di zoom accessibile e non penalizzare testo grande/reflow.

## Liste e filtri (obbligatorio in tutto il portale)
- Ogni tabella dati ha classe ui-responsive-table, semantica esplicita table/rowgroup/row/columnheader/cell e celle marcate con data-label localizzato. Su mobile intestazioni non interattive visivamente nascoste (ma accessibili), ciascun record diventa una scheda verticale con titolo principale, campi secondari con etichetta, azioni leggibili in coda. Le checkbox di selezione pagina/record restano operabili. Colspan di dettaglio su tutta larghezza. Niente tabelle parallele, niente perdita di campi, nessun nuovo fetch e ACL immutate. PEC: mittente/destinatario, oggetto, anteprima/etichette, data, stato e Azioni nello stesso record; non occorre scroll orizzontale. Tutti i consumer (audit, rubrica, bozze, campagne, utenti, ruoli, quote, mappature, token, regole, policy, SMTP) rispettano lo stesso contratto. I dati tecnici lunghi possono andare a capo nel proprio blocco. Il desktop resta tabellare.
- Arrivo/Inviate: ricerca, Nuova PEC e Aggiorna subito visibili. Tutti gli altri filtri standard (casella, stato, date, etichetta, ricevute) raccolti in disclosure mobile Filtri, chiusa all'apertura, con indicatore dei filtri attivi; Filtri avanzati e relativo Applica/Reimposta nello stesso contenitore, separati dal precedente blocco da almeno 16 px. Su desktop standard sempre visibili, avanzati chiusi; entrambi con inset/padding coerenti e gap di almeno 16 px. Non duplicare i controlli o gli handler; conservare valori al cambio di viewport. Gli altri moduli con filtri multipli usano la stessa disclosure responsive, anche audit e campagne/bozze. Ricerca singola resta a vista. Evitare form enormi prima delle liste: creazione/configurazioni lunghe richiudibili su mobile senza perdere stato.
- Paginazione compatta: dimensione pagina e intervallo/total su riga separata, prev/current/next e first/last se spazio; elementi touch, wrap senza ritaglio. Modali/drawer scrollabili entro 100dvh, safe area, focus condiviso, pulsanti azione visibili e raggiungibili con tastiera aperta. Menu in portal con clamp e chiusura Escape. Navigazione mobile a sidebar richiudibile, nessuna voce tagliata e niente overflow dei breadcrumb. Footer con attribuzione intatta, wrap con criterio.

## PWA: installabile, non archivio locale
- Riutilizzare esclusivamente le icone ufficiali XtraPEC già presenti (192/512 e Apple touch); marchio PWA indipendente dal logo personalizzato. Manifest stesso origin, id/start_url/scope '/', display standalone, nome e theme/background, icone any e maskable solo se con safe zone verificata. Aggiungere service worker registrato solo secure context; HTTPS (localhost di test consentito). Installazione dal menu browser, eventuale prompt quando disponibile; iOS Aggiungi alla schermata Home. Non promettere installazione su ogni browser.
- PEC e sessioni richiedono connessione: service worker network-only per API, documenti, allegati, EML, credenziali, branding e navigazione; nessuna cache di contenuti personali, nessuna coda offline e nessun retry automatico di invio. Fallback offline sintetico soltanto per navigazioni al documento dell'app, senza dati personali, invita a riprovare. No intercettazione di POST/PUT/DELETE/download API. Rete e policy server restano fonte di verita. Aggiornamenti SW senza blocco di nuove versioni, senza cancellare cache di altre app. Push non incluso in questa tranche.

**English normative summary:** mobile at <=768 CSS px uses one semantic DOM with responsive record cards for every data table, localized cell labels, full-width metadata and intact actions/selections. Compact search/compose/refresh toolbar; collapsible standard and advanced filters with >=16 px separation and preserved state, shared disclosure for other multi-filter pages. Touch controls 44 px, input text 16 px, safe areas, 320–768 px reflow, no page overflow masking. Desktop stays tabular and zoomable. Touch mobile/PWA viewport requests fixed scale (browser/OS overrides remain; provide accessible local zoom option, do not claim full WCAG conformity). Official PWA icons, manifest standalone and network-only service worker, synthetic offline fallback, never store/cache private PEC, credentials or queue sends. Test realistic content, IT/EN, themes, rendered SPA and real devices before claiming compliance. This addendum overrides incompatible historical rules.

---

# XtraPEC — Design Policy v2.1 (normativa, beta.16; base v2.0)

**Fonte di verità obbligatoria per l'intero portale**, non una guida facoltativa. Data: 24/11/2026. Proprietà: XtraPEC / FDM91. Si applica a qualsiasi modifica React, CSS, navigazione, testo, interazione e template, inclusi fix minimi, pagine nuove, sviluppi AI e sessioni future. Le decisioni storiche v1.x restano in fondo; in caso di conflitto prevale v2.0. Prima di toccare codice leggere integralmente questo documento, `AGENTS.md`, README cumulativo e sorgenti dei componenti condivisi. Nessuna implementazione UI può essere considerata pronta senza conformità misurata.

## Addendum vincolante beta.16 / Mandatory v2.1 addendum

- Un solo workflow condiviso delle PEC ricevute: In arrivo parte da **Da gestire**; filtro Gestite/Tutti, Spam separato; vietati badge/contatori/filtri letto/non letto per PEC. Conservare audit delle consultazioni e stati propri delle notifiche.
- Panoramica usa la griglia KPI canonica. **Caselle offline** solo con `offline_count > 0`, valore derivato dal backend dopo tre accessi primari falliti consecutivi, colore semantico `--ui-status-negative` e testo esplicito; click filtra le caselle. Non inferire offline da errori di altri servizi; reset a SELECT IMAP riuscito. Non inventare una diversa palette o griglia.
- Ruoli per casella e permessi manuali: riusare `RightsEditor` e `RightsMatrix`, `UiPanel`, `UiField`, `UiDisclosure`, `UiActionBar`, `UiActionMenu`, tabelle scrollabili. Mostrare i sei diritti distinti, vincoli di dipendenza, ruolo globale e valori effettivi; nessuna scelta nascosta dietro un colore. Le verifiche server sono vincolanti, non la sola UI. Campi anagrafici opzionali in disclosure condivisa; proteggere dati privati e rendere i campi directory-managed read-only. Cache LDAP off di default, limiti e rischio comprensibili, revoca esplicita con conferma.
- EN: shared workflow only; default To manage, Managed/All filters, no message read/unread UI. Offline KPI is conditional on backend count with semantic negative color and a filtered mailbox link. Use shared role matrix, layout and disclosure components, enforce server ACL, preserve profile privacy and clearly disclose cache constraints. All previous v2.0 normative rules remain in force. Run source/design/i18n gates and Chromium fixtures; full React/browser validation remains a separate gate.

## 1. Gerarchia delle fonti e responsabilità

| Fonte | Uso obbligatorio |
|---|---|
| `frontend/src/styles/tokens.css` | Scale, colori semantici, tipografia, raggi, dimensioni e stati; un solo valore canonico per ogni ruolo. |
| `frontend/src/styles/components.css` | Unica fonte per componenti condivisi, card, form, pulsanti, filtri, etichette, tabelle e breakpoint comuni. |
| `frontend/src/components/UiPrimitives.tsx` | Riutilizzare `UiPanel`, `UiField`, `UiActionBar`, `UiActionMenu`, `UiDisclosure`, `UiColorInput`, `useDialogFocus`. |
| `frontend/src/components/LabelBadge.tsx`, `Pagination.tsx`, `PrincipalSearch.tsx`, `RecipientChips.tsx`, `RightsEditor.tsx` | Unico comportamento per lo stesso oggetto in ogni pagina. |
| `frontend/src/styles.css` | Compatibilità e layout specializzati legacy. Non aggiungere duplicati né override generici per pagina. Migrare gradualmente a componenti comuni. |
| `Brand.tsx` | Logo ufficiale e footer di attribuzione; soltanto il logo sidebar può essere sostituito dalla configurazione. |

Niente `!important` nuovi, niente CSS inline per dimensioni/colori/spaziature statici. Eccezioni ammesse soltanto per dati realmente dinamici (colore etichetta, posizione popup, progressi, metrica reale) o documentato vincolo di terza parte. Non affidarsi all'ordine accidentale della cascata: i test devono leggere lo stile calcolato. Ogni eccezione nuova richiede motivazione, alternativa valutata e test. Non copiare componenti. Se manca un componente, estendere il design system prima di usarlo, aggiornare policy e test contestualmente. Vietato aggiungere un contenitore vuoto soltanto per simulare spaziatura.

## 2. Sistema di misura

Tutte le misure in CSS pixel; zoom e preferenze utente devono continuare a funzionare. Scala: 4 / 8 / 12 / 16 / 20 / 24 / 32, dai token `--ui-space-*`. Per layout nuovi usare esclusivamente la scala; eccezioni iconografiche e dimensioni specifiche sotto definite. Non comprimere testi riducendo font o padding.

| Elemento | Desktop/tablet >660 px | Mobile <=660 px |
|---|---:|---:|
| Gap effettivo tra bordi di card/sezioni sorelle (`--ui-section-gap`) | 24 | 16 |
| Padding interno card e filtri avanzati (`--ui-card-padding`) | 24 | 16 |
| Gap interno di form e griglie | 16 | 16 |
| Gap etichetta-controllo | 8 | 8 |
| Gap azioni | 12; compatte 8 | 8–12, wrap |
| Raggi: controllo / pannello interno / card | 8 / 12 / 16 | identici |
| Controllo normale / azione compatta | min 42 / 34 | min 42 / 34 |
| Color picker compatto | 34 × 34, padding 3 | identico |
| Icone: inline / azione / navigazione / KPI | 14–16 / 16–18 / 19–20 / 24 | identico |
| Footer logo statico | 22 × 22 | 22 × 22 |

Non confondere padding (interno) e gap (esterno). Il padre di più card DEVE essere `page-stack`, `ui-section-stack` o griglia canonica. Non basta assegnare `surface-panel` a ogni figlio. Nessuna card consecutiva deve toccare la precedente o la successiva. Per tabelle a tutta larghezza la card può avere padding 0 esclusivamente se header, toolbar, paginazione e filtri hanno padding proprio. Ogni sezione espandibile usa `UiDisclosure` con `ui-disclosure-body` separato; verificare chiusa e aperta. Header e azioni non sono attaccati ai bordi.

## 3. Colori, tema, testo e contrasto

- Temi chiaro, scuro e sistema; stessi componenti e semantica, mai un layout diverso per tema. Usare `--bg`, `--surface`, `--surface-soft`, `--ink`, `--muted`, `--line`, `--ui-primary`, `--ui-danger`, `--ui-success` e token di focus; nessun colore decorativo arbitrario per feature. Stati non dipendono solo dal colore. Testare contrasto effettivo di testo, placeholder, icone, badge, disabled e focus (WCAG 2.2 AA, 4.5:1 testo ordinario e 3:1 grandi testi e controlli pertinenti). Un contrasto non verificato resta un blocker, non un PASS.
- Titolo pagina `h1` una volta, titolo card `h2`, sottosezione `h3`; base 14 px, label e testo secondario 12 px, card 19 px, sottotitolo 16 px. Nessuna label sotto 12 px nei nuovi componenti. Testo breve, operativo, leggibile, tradotto IT/EN, senza slogan, disclaimer ripetuti, spiegazioni di implementazione o acronimi non necessari. Non inventare valori in attesa di risposta: mostrare stato reale. Non spezzare email/identificativi in modo ambiguo: wrap dove possibile e tooltip/accessible name se troncati.
- Icone Lucide coerenti, senza emoji decorative, silhouette diversa per azione diversa. Le intestazioni testuali di card non hanno icone decorative; icone ammesse in nav, KPI, azioni, stati, empty state, login. Un pulsante solo icona ha `aria-label` localizzato e tooltip quando utile. Non ridurre l'area di attivazione per la dimensione della grafica.
- Etichette: `LabelBadge`, contrasto calcolato da colore reale; palette automatica diversificata non coincidente con i colori del brand, niente ripetizione finché possibile, nomi brevi e leggibili. Il colore persistito è rispettato, edit solo autorizzato; picker nativo compatto 34 × 34 e label accessibile specifica. Non ricolorare o rinominare dati manuali senza autorizzazione.

## 4. Componenti e comportamenti obbligatori

| Oggetto | Regola / accettazione |
|---|---|
| Card / pannello | `UiPanel` preferito; `surface-panel` solo compatibilità, contenitore padre a gap. Titolo e azione coerenti, descrizione soltanto utile. Annidamento massimo ragionevole, niente bordi decorativi nidificati senza necessità. |
| KPI / dashboard | Dimensioni e griglie uniformi, azione cliccabile reale, contatori dal backend. Stato vuoto o errore con testo preciso. |
| Form | `UiField`, griglie `ui-form-grid`, `ui-grid-two`, `ui-field-full`. Label sempre visibile, hint/errori sotto il campo, required chiaro, password mai in log, niente input testuali al posto di select/checkbox. Focus visibile, disabled coerente, errori conservano valori. |
| Pulsanti | `.btn-primary` azione principale unica per gruppo; `.btn-secondary` alternative; `.btn-danger` distruttive, `.btn-success` esiti positivi, `.btn-quiet` discreti. Sempre type appropriato; `btn-sm` solo nelle righe. Salvataggio disabilitato durante richiesta; non nascondere esito. Azioni non primarie non devono avere tutte lo stesso peso del primario. |
| Checkbox/radio/switch | Input nativo 18 px, label cliccabile; gruppo `ui-checkline` con area minima 44 px. Vietato ereditare width 100% dei campi testo. |
| Filtri | Prima fascia con ricerca e selezioni frequenti; avanzati in `UiDisclosure`, contenuto interno imbottito. Applica/Azzera coerenti, reset paginazione; filtri applicati al server e contatori aggiornati prima della paginazione; per INBOX, SENT, bozze, campagne, audit e identità preservare filtri specializzati. |
| Tabelle / liste | `ui-table-wrap` o `table-wrap` per scroll orizzontale locale; header semantico, colonne allineate, celle leggibili, nessun overflow del documento, paginazione condivisa e conteggio server-side. Azioni di riga sullo stesso lato; selezioni massive con menu condiviso e contatore. Dati lunghi wrap/troncamento accessibile; lo stato non è solo un colore. |
| Menu azioni | `UiActionMenu` o menu PEC condiviso, popup in portal fuori da overflow di tabelle (anche Azioni massive), altezza limitata al viewport con scroll interno, voci localizzate, Escape/chiusura esterna, focus ripristinato; azioni pericolose distinguibili e confermate quando necessario. Tastiera, touch e scroll verificati. |
| Modal / drawer | Un solo dialog attivo, `role=dialog`, `aria-modal`, nome accessibile, `useDialogFocus` obbligatorio per gestione focus iniziale/trap/restauro, Escape sicuro se non busy, body scroll contenuto, chiudi visibile, azioni in footer. Nessuna conferma inutile; operazioni irreversibili esplicite. Verificare su mobile e zoom. |
| Allegati / composer / destinatari | `RecipientChips`, label accessibili, validazione e feedback, limiti server, nessuna perdita bozza su errore, nessun invio collettivo involontario. MIME/EML originali invariati. |
| Notifiche / errori / loading | Stati loading, empty, successo ed errore realmente distinti. Toast con chiusura e ruolo appropriato; azioni operative ripetibili o idempotenti, errori tradotti senza dati sensibili. Notifiche e badge rispettano preferenze e accessi. |
| Progressi / quote | Barra progress con nome accessibile, valore e unità reali, soglie leggibili, nessuna quota inventata; unsupported/queued/error distinti. |
| Logo / navigazione / footer | Sidebar con logo personalizzabile da admin; fallback ufficiale. Personalizzazione sopra Preferenze. Solo immagini raster validate e ricodificate, niente URL/SVG/HTML. Footer statico indipendente, marchio originale 22 px, © XtraPEC, versione corrente e Developed by FDM91 in un gruppo allineato a destra, wrap su mobile, anche login. Non rimuovere attribuzione. |

## 5. Inventario per pagina (nessuna esclusa)

- Login, MFA e passkey, bootstrap: card centrata, label, focus e messaggi operativi; branding ufficiale, form sicuri.
- Panoramica: KPI cliccabili e totali reali, griglie/pannelli di stato e recenti coerenti.
- Caselle PEC: card compatte; stato, quota, badge, pulsanti e impostazioni con gap costante. Permessi, mapping INBOX/SENT e archivio separato sono pannelli distinti; non toccare cursor, EML e regole storiche per una correzione grafica.
- In arrivo/Inviate: toolbar, ricerca, filtri avanzati, label, selezioni e menu di riga coerenti; azioni workflow solo in arrivo; liste, dettaglio e drawer. Ricevute, HTML sanificato, stati e autore reale distinti.
- Bozze, composer, rubrica: filtri, tabelle, salvataggio, destinatari, allegati, errori e azioni condivise.
- Etichette e regole: palette, picker 34 px, salva/disabilita chiari, builder ricorsivo leggibile anche mobile; lista ed eliminazione con conferma.
- Invii massivi: editor separato in dati/destinatari/contenuto; preview, conferma, coda, progressi e report; permessi server-side indipendenti.
- Utenti e gruppi / LDAP: azioni per riga, modali, form e ACL; owner e admin protetti; stati directory espliciti, ricerca paginata.
- Audit: filtri avanzati con padding e applicazione esplicita, export accanto ai risultati, dettagli evento leggibili, permessi.
- API e token: form, scopes, lista, creazione e revoca; segreto una sola volta.
- Amministrazione: SMTP, campagne, policy sicurezza, quota, sezioni omogenee. Personalizzazione: anteprima e upload/ripristino, chiara separazione logo/attribuzione. Preferenze: profilo, lingua, tema, sicurezza, notifiche globali e per casella.
- Elementi trasversali: sidebar mobile, header, popover, dropdown, footer, tooltip, accessibilità, scroll, errori, empty states, skeleton, titoli e testi lunghi.

## 6. Responsive e accessibilità

Viewport obbligatori: 1920×1080, 1024×768, 375×812, 320 px, zoom browser reale 200%. Nessuno scroll orizzontale dell'intera pagina, salvo dentro una tabella o contenuto intrinsecamente bidimensionale; griglie a colonne minmax(0,1fr), riduzione colonne al breakpoint, azioni wrap, menu viewport-safe. Sidebar e drawer hanno scroll indipendente; elementi sticky non coprono focus/contenuti. Layout verificato con etichette/email lunghe, zero dati e molti dati, in entrambe le lingue. Navigazione Tab/Shift+Tab, Enter/Space, Escape; focus visibile e non tagliato; rispettare `prefers-reduced-motion`. Usare semantica HTML nativa e ARIA soltanto dove necessaria. Testare anche utenti admin, manager, operatore e readonly; nascondere un bottone non è una misura di sicurezza.

## 7. Gate obbligatori prima di ogni modifica/rilascio

1. **Prima del codice:** leggere questo documento, `AGENTS.md`, README cumulativo, componenti/tokens esistenti; elencare aree e invarianti toccate. Nessun nuovo stile arbitrario.
2. **Durante:** usare le primitive; controllare tutti i consumer dei componenti modificati, non solo la pagina della richiesta. Non cambiare ACL/API/dati per sistemare layout. Tradurre IT e EN e aggiornare documentazione pertinente contestualmente.
3. **Controllo sorgenti:** `node scripts/check_design_contract.cjs`, `node scripts/audit_ui_source.cjs`, `node scripts/check_i18n.cjs`, `node scripts/check_ui_copy.cjs`, `node scripts/test_label_contrast.cjs`, test specifici. Registrare l'inventario dei file e ogni difformità/correzione/debito. La scansione statica non prova layout.
4. **Controllo browser:** `python scripts/test_ui_layout.py` misura stile calcolato (gap, padding, colori picker, footer e overflow) con Chromium. Obbligatori inoltre build completa `npm ci && npm run build`, app reale e schermate di ciascun percorso toccato, 4 viewport, zoom 200%, chiaro/scuro, IT/EN e tastiera. Il test fixture non sostituisce questa fase. `scripts/audit_ui_runtime.py --isolated-test-instance` percorre la sidebar di un ambiente isolato con dati sintetici e produce screenshot/metriche; è un supporto al collaudo, non sostituisce test manuali di ogni ruolo, tema, lingua e dialog. Non eseguirlo su dati reali. Verificare visivamente tutte le pagine se sono cambiati token o primitive globali.
5. **Release:** backend e migrazioni test, build Docker, lockfile reale versionato e `node scripts/check_release_lockfile.cjs`, sicurezza, docs IT/EN, screenshot/report e QA su PostgreSQL reale quando serve. Se uno di questi controlli non è eseguito, segnalarlo come NON VERIFICATO; non chiamare la release conforme o stable. Non bypassare le regole per urgenza.

## English normative summary

This is the mandatory portal-wide design contract. Read the full policy, `AGENTS.md`, cumulative project README and shared components before changing any UI. Use token-based 24 px desktop / 16 px mobile separation AND inner card padding, not card padding in place of external gap. Controls min 42 px, compact actions 34 px, color picker 34×34, footer logo 22×22. Shared `UiPanel`, `UiField`, `UiDisclosure`, `UiActionBar`, `UiActionMenu`, `UiColorInput`, `LabelBadge`, pagination and server-side filters; no duplicate generic CSS in page-specific rules. Follow all component and page requirements above, including semantic typography, accessible contrast, focus, mobile reflow, real states and permission checks. Sidebar customization is admin-only, validated raster image; footer attribution is immutable through configuration. Check ALL consumers of changed shared CSS, not only the reported page. Run static gates and Chromium computed-style regression, full TypeScript/Vite build and real application browser/keyboard/zoom QA; do not equate fixture results or syntax checks with full conformance. Record failures and unverified cases. Update bilingual documentation and the same Drive policy and README every release. Historical decisions below are preserved; v2.0 takes precedence.

---

## Historical design decisions v1.0–v1.4 (preserved)

# XtraPEC UI/UX/CSS design contract v1.4 — beta.14

This version is mandatory for new and changed pages and keeps v1.0-v1.3 decisions below.

- **All standalone feature sections must be inside `UiPanel` or an approved shared card.** No bare `<section>` without standard padding for IMAP folder classification, external PEC archive or mailbox onboarding. Reuse `.ui-folder-panel` and `.ui-section-stack`; no page-specific copy of button/field selectors.
- **Buttons have unambiguous targets:** `Rileva cartelle della PEC` detects the primary account; `Rileva cartelle archivio` detects the separate archive identity. One operation, one result.
- **Labels:** show only the last IMAP folder segment (`INBOX.Contratti` -> `Contratti`), and avoid brand blue/cyan backgrounds for randomly assigned colors. Use shared `LabelBadge` contrast calculation; color changes go through authorized server API and are audited. Never silently rename user-customized labels.
- **Filters:** primary controls visible, advanced `details` collapsible, Apply/Clear together, server-side filtering before pagination and ACL verification. The same layout hierarchy applies to Inbox, Sent, Drafts and Campaigns. Retain specialized audit/users/contacts filters.
- **Machine-enforced gate:** `node scripts/check_design_contract.cjs` requires `UiPanel` wrappers for primary/archive and new-mailbox discovery and distinguishes their controls, in addition to shared tokens/components. The source cannot be promoted if this check fails.
- **Build reproducibility:** build-host helper may create a lockfile, but a public release is invalid without a committed `frontend/package-lock.json`; `node scripts/check_release_lockfile.cjs` is a required gate.
- **QA:** test IT+EN, keyboard focus, dark/light contrast, browser desktop/tablet/mobile and zoom 200%, layout of long folder names, button affordances and different user permissions. Static code checks do not substitute for screenshot/browser QA.

---

## v1.3 — beta.13 IMAP and archive UI standards

- Folder discovery is one shared picker for create/edit/archive. Choices and labels are standardized, never overloaded by the word “Archivio”.
- In UI, distinguish *main IMAP subfolder*, *Sent provider*, and *external archive IMAP account*.
- Sent has no managed-state actions; unknown operator is shown explicitly, without attributing historic messages.
- Quota copy is precise: “unavailable via IMAP” when the supported protocol yields no measurement, not a categorical claim of provider incompatibility.
- Reuse existing buttons/cards/inputs, shared spacing and IT/EN translation contract; no page-specific arbitrary CSS for these workflows.

# XtraPEC UI/UX/CSS design contract v1.2 — beta.12

**Mandatory for all upcoming changes; updated in beta.12.** Supersedes conflicting v1.0 operational patterns; v1.0 historical details below are retained. Every modified page must reuse the same code, tokens and interaction conventions.

## Information architecture

Workspace contains daily work (mailboxes, Inbox/Sent, drafts, contacts, bulk campaigns for authorized principals, audit). Administration contains platform configuration (system SMTP, global campaign settings, quotas and authentication policies, users/groups). Do not mix administrative settings into the operator mailbox/workspace views.

## Canonical layout primitives

- Use `UiPanel`, `UiField`, `UiActionBar` from `frontend/src/components/UiPrimitives.tsx`, `.ui-table-wrap`, `.ui-grid-two`, `.ui-section-stack`, `.ui-audit-filter-grid`, `.ui-campaign-section`, and semantic `.btn` variants defined ONCE in `frontend/src/styles/components.css`. Style scales always come from `tokens.css` (`4/8/12/16/20/24/32px`). **No new page-only button, select, input, card or toolbar CSS** where a shared primitive exists.
- Page heading has one heading (`h1`), optional short operational subtitle, and actions on the opposite side with a 16px gap; mobile stacks safely. Card headings (`h2/h3`) show text **without decorative icons**. Action labels are direct and distinguish primary/secondary/destructive actions; no redundant confirmations. Use accessible focus rings, 42px controls, 34px compact row actions, min 16px form gaps, 24px card padding (16px mobile).
- Forms use bounded columns; subject and body fields fill the available width. Group related fields into titled sections, with explanatory text where operationally needed. Tables have compact semantic headings, zebra/hover only through shared styles, horizontal overflow on narrow screens, and pagination. Never place a cluster of unrelated controls in a single toolbar.
- Audit uses progressive disclosure: date/type first; advanced user/mailbox/message/sender/recipient/subject filters hidden by default. Apply explicitly via Search, not every keystroke. Event data expands on the selected row. CSV export is near the result heading, not in the filter form.
- Users have a coherent `Actions` control for edit/disable/enable; protected admin identity indicates readonly enforcement. Security policies show an **uneditable** strong factor requirement for admin accounts. LDAP identity attributes remain directory-managed.
- Mailbox cards show a stored IMAP QUOTA progress bar ONLY when supported, never a fake 0%. Sender display prefers the real PEC sender and the current user's contact display name; original MIME/EML is unmodified.

## Role and access coherence

- `bulk_send`/`can_bulk_send` is independent of `read`, `send`, `manage`; requires effective send and an explicitly granted bulk bit from a user or active group. Existing grants default DENY; admin retains global capability. API, worker and UI enforce the same rule and re-evaluate after revocation.
- Backend is always the source of truth: `disabled` controls and hidden menu items are convenience, not security. Actions must invoke actual API changes and show a localized result; dangerous actions confirm only when necessary.

## Release blockers

1. IT and EN string/doc/release-note parity on **every** changed feature.
2. `node scripts/check_i18n.cjs`, `node scripts/check_design_contract.cjs`, WCAG AA contrast tests, `npm ci && npm run build` with **versioned** `frontend/package-lock.json`.
3. Desktop (1920x1080), tablet (1024x768), mobile (375x812), zoom 200%, keyboard/aria/focus tests plus edge cases (long email names, no mailboxes, large audit exports, permission revocation).
4. Backend tests and migration from prior schema; PostgreSQL clone, matched DB+EML backup + isolated restore, provider/LDAP/WebAuthn E2E before any production/stable claim.
5. Legacy `styles.css` may still contain old code; migrate progressively, never claim entire UI audited without screenshot/browser QA.

---

# XtraPEC - Contratto di design system e CSS

**Versione:** 1.0 - 0.3.0-beta.6. **Applicabilità:** qualsiasi modifica UI, IT e EN. **Classificazione:** specifica interna, sorgente di verità per sviluppatori e contributor.

## Regola di conformità obbligatoria

Prima di modificare React/CSS: **cercare per nome e semantica i componenti e le classi già esistenti** in `frontend/src/components/`, `frontend/src/styles/tokens.css`, `frontend/src/styles/components.css` e nello storico `frontend/src/styles.css`. **Riutilizzare** i componenti. Non creare un nuovo bottone, pannello, input, tag, checkbox, select o modal CSS solo per una pagina. Quando un caso non è' coperto, aggiungere la variante a un componente condiviso con documentazione e test. Vietati CSS duplicati, `!important` per nascondere inconsistenze, valori magici e override per selettori identici.

**Quality gates:** compilazione `tsc -b && vite build`, i18n IT/EN, test contrasto, breakpoint desktop/tablet/mobile, focus tastiera, aria-label e permessi, test screenshot o checklist visuale. Qualsiasi differenza UI deve essere documentata nelle release notes e, quando cambia l'uso, nelle guide IT/EN. Nessun merge stable senza questi gate.

## File e ownership

| File | Responsabilità | Azione |
|---|---|---|
| `src/styles/tokens.css` | Scala unificata, temi, raggi, spaziature, colori semantic | **Unica fonte** per nuove dimensioni e colori di sistema |
| `src/styles/components.css` | Classi primitive condivise (button, badges, panels, forms, actions, audit) | Modificare qui e riutilizzare |
| `src/styles.css` | CSS storico/layout legacy | Non aggiungere ulteriori regole nuove qui; migrare progressivamente le vecchie a tokens/components |
| `src/components/LabelBadge.tsx` | Badge etichetta, contrasto automatico | Usare in tutte le viste, non duplicare JSX/CSS |
| `src/lib/display.ts` | Formattazione di presentazione e contrasto | Nessuna modifica agli header EML originali |
| `src/App.tsx` e componenti | Assemblaggio delle viste | Niente stili ad hoc/inline, salvo i colori dinamici etichetta |

## Spacing / tipografia / controlli

- Spaziature: `--ui-space-{1,2,3,4,5,6,8}` = 4/8/12/16/20/24/32 px. Padding card e drawer generalmente 24 px, 16 px sotto 660 px. Gap dei form 12-16 px.
- Raggi: `--ui-radius-{sm,md,lg}` = 8/12/16 px. Bottoni e input allineati alla stessa altezza minima `--ui-control-height: 42px`.
- Testi: base `--ui-font-md:14px`; etichette 12 px; heading gerarchici 16-26 px. Non usare testo < 11 px per controlli operativi.
- Un unico focus evidente `:focus-visible`, contrasto WCAG AA per testo e icone, hit target almeno 34 px (preferiti 42 px), nessun `overflow:hidden` che nasconda contenuti importanti.
- Responsive: a 660 px i form diventano a colonna singola, toolbar wraps; le tabelle scorrono orizzontalmente; sidebar scrollabile indipendentemente dall'area messaggi; drawer e pannelli hanno scrolling contenuto.

## Classi/componenti canonici

| Tipo | Contratto CSS/React | Uso |
|---|---|---|
| Bottone primario | `.btn.btn-primary` | Invio, conferma, salva, segna gestita |
| Bottone distruttivo/alert | `.btn.btn-danger` | Segna non gestita, rimuovi, azione irreversibile previa conferma |
| Bottone positivo | `.btn.btn-success` | Ripristini o conferme positive |
| Bottone non prioritario | `.btn.btn-secondary`, `.btn.btn-quiet` | Azioni minori/annulla |
| Piccole azioni in riga | `.btn.btn-sm` | Azioni contestuali e tabelle |
| Card e sezioni | `.surface-panel`, `.ui-section`, `.ui-section-heading` | Tutte le pagine |
| Form responsive | `.field`, `.ui-form-grid`, `.ui-checkline` | Input, select, checkbox (allineati) |
| Toolbar comune | `.ui-toolbar` | Filtri, tabelle, azioni massive |
| Etichette | `<LabelBadge label={...}/>` + `.label-chip` | Renders full background/foreground auto-contrast |
| Azioni messaggi | `.message-action-cell`, `.message-menu` | Menu singolo e selezione multipla |
| Render email | `.message-html`, `.message-text-view`, `.message-view-toggle` | HTML protetto con fallback testo, scorrimento |
| Audit/storico | `.history-list`, `.history-event`, `.history-transition` | Stato DA -> A, operatore, data, nota |
| Ricerca identità | `.principal-picker`, `.principal-results`, `.principal-grant` | User/group grants, dataset >15k |

## Semantica di colore e interazioni

- Primario = azione di completamento (`.btn-primary`), danger = annullamento gestione (`.btn-danger`), secondario = consultazione (`.btn-secondary`). Non confondere stati del workflow con colori decorativi.
- **Etichette:** il background è *esattamente* il colore `#RRGGBB` scelto dall'utente; il testo è scelto automaticamente bianco o nero pieno con algoritmo di luminanza WCAG, indipendente dal tema. Il server valida esadecimale e il client non usa testo bianco fisso.
- **Risposte/azioni:** ogni operazione cliccabile ha un handler reale e aria-label; bulk disponibile da una selezione; l'API riapplica RBAC e conferma/nota. Non mascherare privilegi con sola visibilità UI.
- **Email HTML:** render esclusivamente HTML sanificato nel browser in `iframe sandbox` senza script, form o risorse remote; `srcDoc` con CSP e `referrerpolicy=no-referrer`. Mai `dangerouslySetInnerHTML` nella pagina principale. I link devono aprire tab separate e non avere accesso al contesto applicativo.

## Checklist prima di consegnare una beta

1. Ispezione diff delle classi: cercare definizioni duplicate, ID hardcoded, larghezze insensate e layout stretti.
2. Verificare in desktop 1920x1080, tablet 1024x768, mobile 375x812 e zoom 200%; tastiera e screen reader, contrasto in tema light e dark.
3. Testare ogni flusso: un record e molti, utenti admin/manager/readonly, label chiare e scure, email HTML/solo testo, audit da->a, dati lunghi, scroll mobile.
4. Verificare test automatici, `npm ci`, `npm run build`, backend e migrazioni in PostgreSQL test, backup/restore coerente DB+EML, no regressioni.

## Debt tecnici intenzionali

Il foglio `src/styles.css` pre-beta.6 contiene selettori ripetuti per retrocompatibilità e deve essere rifattorizzato progressivamente, con test visuali. I nuovi token e primitive centralizzano da ora le implementazioni successive. L'esistenza dei nuovi file **non equivale** a revisione visuale completa dei flussi non ancora aggiornati.

## Contratto UX beta.7 — azioni singole/massive

Una voce nel menu Azioni della PEC deve compiere l'azione richiesta: non può modificare indirettamente la selezione o precompilare una toolbar separata. Solo la gestione con nota obbligatoria e la scelta di etichetta richiedono un dialog dedicato, una singola conferma e validazione server-side. Per più PEC selezionate mostrare un menu Azioni massive di pari semantica, senza select + pulsante Apply. Le operazioni su un set misto devono essere nascoste se non applicabili a **tutti** gli elementi; lo ZIP degli EML resta disponibile ai soli utenti con lettura autorizzata. Riutilizzare `.message-menu`, `.ui-toolbar`, `.action-modal` e i token condivisi. Verificare focus, tastiera, desktop/mobile, double click e 1/2/50/51 selezioni. Tutte le stringhe IT/EN aggiornate nello stesso cambio.

## UI/UX/CSS v1.2 — notifiche, permessi e stato operazioni (24/11/2026)

**Queste regole integrano obbligatoriamente v1.1; valgono per ogni futuro cambiamento di frontend.**

- **Menu Azioni:** usare sempre il componente condiviso `UiActionMenu` con popup nel portal e viewport clamp; le operazioni vanno eseguite davvero, mai rinviate a form disallineati. Se un'azione richiede parametri, aprire un solo modal concentrato (`UiPanel`/`UiActionBar`) e mostrare l'esito. Gli utenti adottano `Modifica / Permessi / Disattiva / Riattiva` e non un grappolo di pulsanti inline.
- **Permessi:** editor utente per singola casella dentro un unico modal, preferire `RightsEditor` già presente; niente card autonoma di permessi utente; owner/ultimo admin protetti lato API. I permessi di gruppo restano nell'area di gestione gruppi.
- **MFA:** mostrare la **policy effettiva** `optional/any/totp/passkey/both`, calcolata lato API, non etichette fisse. Solo amministratori hanno floor obbligatorio per ruolo; utenti possono essere obbligati da policy globali/di gruppo/utente esplicite. Campo readonly nel modal; configurazione in Amministrazione.
- **Quota:** **Aggiorna** deve richiedere davvero il controllo nel backend, ritornare uno stato di coda e mostrare "In attesa", "Verifica in corso", "Quota disponibile", "IMAP QUOTA non supportato" o "Errore", senza percentuali finte e senza retry concorrenti incontrollati. Le barre sulle card usano l'ultimo snapshot autorizzato. L'utente deve capire che il controllo dipende dal worker e dal provider.
- **Notifiche:** distinguere esplicitamente *nel pannello* e *email*. Preferenze email globali personali per 4 eventi, due flag per singola casella; admin abilita/disabilita centralmente canali SMTP. Usare `.ui-pref-checks`, `.ui-mailbox-pref-grid`, `.ui-checkline`, `.ui-permissions-box`; mai copiare checkbox CSS per pagina. Non permettere che l'opt-out sia bypassato da email già in coda.
- **Microcopy:** eliminare descrizioni tecniche ridondanti da GUI, in particolare "SMTP separato" e dettagli su retry SMTP; questi appartengono a manuali e log amministrativi. Testi in UI: istruzioni pratiche essenziali, stato dell'azione, errori comprensibili. Tutte le modifiche localizzate IT/EN.
- **Accessibilità/QA:** menu visibile fuori dagli overflow delle tabelle, Escape/outside click, focus e viewport a 375/768/1024/1920px, zoom 200%, aria per azioni e stati, no collisioni di bottone. Mantenere classi in `src/styles/components.css`, token in `tokens.css`; divieto di aggiungere nuove regole in CSS legacy. Il test statico non sostituisce il test visivo browser.

**English:** shared viewport-safe action popovers and per-user permissions dialogs, effective role/group/global MFA display, explicit worker-driven quota states, independently controllable in-app/email and per-mailbox preferences, no unnecessary technical UI prose. All future pages must reuse shared UI primitives and pass bilingual/design checks plus full Vite/browser tests before stable release.



## Addendum beta.18 / IT + EN

Palette amministrativa globale attraverso token condivisi, cinque preset e custom validato per contrasto; login system di default, eventuale override globale chiaro/scuro, utente autenticato con preferenza personale. Usare `UiDisclosure` per sezioni Preferenze chiuse inizialmente; LDAP in Amministrazione. Presa visione personale distinta dal workflow condiviso.

Global admin palette through shared tokens, five presets plus contrast-validated custom colors; system sign-in default or admin light/dark override, personal appearance after login. Preferences use initially collapsed shared disclosure; LDAP in Administration. Personal acknowledgement is distinct from shared workflow. Full real-browser QA still required.


### Regola editoriale — revisione documentale beta.27

I testi italiani, le label e la documentazione utilizzano accenti corretti in UTF-8: «è», «sarà», «può», «più», «perché», «attività». Non confondere le congiunzioni e i pronomi con le forme accentate. La verifica linguistica è parte del gate di qualità e non deve alterare stringhe tecniche, URL o comandi. Riferimenti ufficiali: https://github.com/fdm91github/xtrapec (repository previsto, non ancora pubblicato).


### Card artwork / Grafica delle schede


### Grafica delle schede

Aurora è la grafica predefinita delle schede riepilogative e delle caselle PEC: cinque curve statiche riprese dalla geometria Android. In Personalizzazione → Tema personale scegliere Aurora, Bubbles, Nessun tema (grafica precedente) oppure Eclipse, quindi Salva grafica. La scelta personale è indipendente dai colori e dall'aspetto chiaro/scuro/sistema; se l'amministratore impone il tema viene utilizzata Aurora. L'anteprima è isolata. La preferenza non modifica dati PEC, schema o permessi. API autenticata `GET/PUT /api/v1/branding/card-motif` (PUT con `motif`: `aurora`, `bubbles`, `none`, `eclipse`; risposta `motif`, `forced`). Scrittura CSRF, 403 se tema imposto, 422 per valori non validi. Nessun cambiamento al contratto precedente delle palette.


### Card artwork

Aurora is the default artwork for summary and mailbox cards: five static curves derived from Android geometry. Under Personalization → Personal theme choose Aurora, Bubbles, No theme (previous appearance), or Eclipse, then Save artwork. This personal choice is independent of colors and light/dark/system appearance; an enforced administrator theme uses Aurora. Preview is isolated. The preference does not change PEC data, schema or permissions. Authenticated `GET/PUT /api/v1/branding/card-motif` (PUT with `motif`: `aurora`, `bubbles`, `none`, `eclipse`; response `motif`, `forced`). CSRF-protected write, 403 when enforced, 422 for invalid values. The previous palette contract is unchanged.

Use only shared tokens and the shared card selector. Static, low-opacity artwork; no animation, no overlay, no change to semantic state colors or control backgrounds. None retains existing styles. Aurora uses five independent Android crests; browser qualification is required.
