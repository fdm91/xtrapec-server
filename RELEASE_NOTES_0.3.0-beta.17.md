# XtraPEC 0.3.0-beta.17 — Mobile responsive e PWA

**Development beta, 24/11/2026.** Base beta.16; nessun nuovo schema Alembic (head `015_identity_roles_health`). Nessuna modifica alle query, ai permessi, ai messaggi, EML, cursori e worker. Non deployata.

## IT
- Design Policy v2.2 scritta prima del codice, aggiornata in-place: breakpoint 768 CSS px, record verticali, gap/padding, controlli touch 44 px, filtri compatti, safe area, regole PWA e test allargati. `AGENTS.md` impone il rispetto della policy.
- Tutte le 16 dichiarazioni di tabelle React annotate per visualizzare schede mobili con gli stessi dati/azioni: arrivo/inviate, audit, rubrica, bozze, campagne e destinatari, utenti, ruoli, quote, mappature IMAP, regole, token, policy, coda SMTP. Nessuna duplicazione UI/data fetch. Selezione multipla e dettagli audit conservati. Desktop resta tabellare.
- Filtri arrivo/inviate richiudibili (ricerca, nuova PEC e aggiorna a vista); 16 px tra standard e avanzati. Audit, campagne e bozze usano la stessa disclosure responsive; form di creazione e preferenze per casella richiudibili. Compattati navigazione, popup, drawer, KPI, form, paginazione, campanella, footer e login. Tradotto evento audit `user.preferences`.
- Manifest PWA standalone, icone ufficiali XtraPEC (192, 512, Apple Touch e maskable 512), service worker network-only, pagina offline sintetica IT/EN. API e invii non intercettati né archiviati. HTTPS e browser compatibile necessari; installazione Android/iOS reale da verificare.
- Zoom mobile bloccato di default via viewport su touch; preferenza locale per consentirlo (accessibilità). Desktop zoomabile; browser/OS possono ignorare il limite. Il blocco zoom non consente di dichiarare piena conformità WCAG.

## EN
- Design Policy v2.2 precedes implementation; all 16 table declarations use a single accessible DOM with mobile cards at <=768 CSS pixels; desktop stays tabular. No ACL/query/data changes. Compact shared filter disclosure (16px measured standard/advanced separation), search/compose/refresh remain visible; compact forms, overlays, navigation, pagination, notifications, and login. Local zoom accessibility preference overrides default touch viewport restriction.
- Installable-PWA groundwork: standalone manifest, original XtraPEC icon sizes and maskable derivative, network-only service worker with synthetic bilingual offline fallback; no private data cache or offline send queue. HTTPS and compatible browser required; real-device installation pending.
- Build, real browser/SPA, PostgreSQL/provider checks and public release gates remain mandatory. See QA report for actual results and limitations; do not infer test completion from source changes.
