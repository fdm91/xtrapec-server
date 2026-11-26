# XtraPEC 0.3.0-beta.9 — Release notes / Note di rilascio

**Data 24/11/2026 — Development beta, non stable. Sorgenti preparati; NESSUN deploy o pubblicazione GitHub/Docker Hub.**

## Italiano — funzionalità aggiunte

1. **IMAP multi-cartella opzionale:** worker read-only per Sent/archivi, UIDVALIDITY e cursori indipendenti, snapshot storico separato, identificazione delle posizioni per folder+UID e deduplicazione di EML byte-identici via SHA-256. Sent importa come `delivery_status=imported`, non simula ricevute PEC. Errore UIDVALIDITY non modifica il cursore; rivalidazione di una cartella disabilitata senza reset.
2. **Assegnazioni a più utenti e gruppi:** tabelle di join e API atomica con controlli dei permessi, nuova UI di assegnazione con ricerca dei principal autorizzati e compatibilità single-assignee. Regole automatiche possono assegnare a gruppo. Ricontrollo ACL per elenchi, dettaglio, download e notifiche.
3. **SMTP amministrativo autonomo:** dashboard configurazione SSL/TLS/STARTTLS, secret cifrato, invio prova, email opzionali per nuovi messaggi, assegnazioni e guasti; outbox persistente e deduplicata. Incertezza SMTP = `unknown` senza retry automatico.
4. **Quote IMAP:** snapshot persistente, riepilogo in Caselle PEC, lettura puntuale, soglia configurabile e avvisi email amministrativi rate-limited (se SMTP/avvisi attivati); i provider non compatibili sono mostrati come non supportati.
5. **LDAP aziendale:** gruppi annidati con protezione dei cicli, soglia minima utenti e limite percentuale ai cambiamenti distruttivi, disattivazione utenti mancanti opzionale. Sincronizzazione schedulata beta.8 conservata.
6. **Tracciabilità e sicurezza:** migrazione additiva `009_enterprise_ops` dopo 008, audit delle configurazioni e assegnazioni; nessuna modifica alle PEC presenti, ai vecchi cursori UID o alla chiave Fernet. IT+EN e documentazione aggiornate.

**QA:** 93/93 test Python/SQLite su database isolato PASS; migration completa SQLite fino a `009_enterprise_ops` PASS; script i18n, brand e sintassi Python/Bash PASS. Non collaudati: `npm ci`, `tsc -b && vite build` (registro npm non raggiungibile e `package-lock.json` assente), Docker build, PostgreSQL live/restore, provider IMAP/SMTP/LDAP, browser mobile, carico 15.000 utenti e 100k PEC. La release **NON è installabile in produzione senza preflight e test veri**.

**Perimetro non compreso:** recovery password via email, auto-discovery IMAP, HA multi-worker, relaying Graph/Exchange, WebPush, invii massivi CSV/XLSX, RUOLI custom RBAC, verifica firma PEC e pubblicazione pubblica. Integrazione con diverse varianti provider e dedup storica sono ancora da verificare. [Guida tecnica IT](content/operazioni-aziendali-030b9.md) / [EN](content/en/enterprise-operations-030b9.md).

## English — changes and limitations

Beta.9 adds **opt-in read-only Sent/archive IMAP synchronization with independent UIDVALIDITY/cursors**, initial import snapshots and SHA-256 exact EML linking; **multi-user/group assignments** with server-side authorization, searchable principal picker and group-based automation; **independent platform SMTP** for opt-in notifications with encrypted credentials and durable at-most-one-attempt outbox; **IMAP QUOTA** administration dashboard, threshold alerts and unsupported-provider handling; and **LDAP nested groups and fail-closed reconciliation thresholds**. Additive revision: `009_enterprise_ops`. Original INBOX cursors, EML storage and Fernet key remain unchanged.

**QA:** 93 isolated backend/SQLite tests pass, as does SQLite Alembic 001–009; static Python/Bash, bilingual UI and brand checks pass. Full npm/TypeScript/Vite/Docker builds, real PostgreSQL restore, browser UI, live IMAP/SMTP/LDAP and load tests have **NOT** passed or been executed. This is **NOT stable, deployed or publicly published**. Backup and restore-test before any schema migration; never use `down -v`, prune or blind downgrade. Email password recovery, Exchange/Graph, WebPush, bulk personalized PEC, custom RBAC and signature verification remain future work.
