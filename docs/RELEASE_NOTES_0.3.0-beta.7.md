# XtraPEC 0.3.0-beta.7 — Azioni dirette, azioni massive ed esportazione EML / Direct actions, bulk actions and EML export

**24 novembre 2026 — sorgenti preparati. NON deployato, NON pubblicato su GitHub/Docker Hub.**

## Italiano

### Modifiche

1. **Azioni di una PEC:** il menu contestuale di riga esegue direttamente `Segna non gestita` e `Segna spam` con una sola richiesta API. Non seleziona più in modo implicito la PEC né trasferisce l'operazione nella barra superiore. `Segna gestita` richiede ancora *nota obbligatoria* in un dialog dedicato, come previsto dal workflow e verificato dal backend, senza una seconda conferma generica. `Assegna etichetta` e `Rimuovi etichetta` aprono solo il picker dell'etichetta e applicano l'operazione direttamente. `Rispondi` e `Inoltra` ora aprono direttamente la composizione, caricato il contenuto originale autorizzato. Download EML, storico e ricerca conversazione mantengono percorsi diretti.
2. **Selezione multipla:** barra contestuale mostrata solo con PEC selezionate, con pulsante **Azioni massive** (>1) o **Azioni PEC** (=1), identico modello di menu dell'azione singola. Nessun campo `Azione` né `Applica alla selezione` in una toolbar separata. Le azioni sono disponibili solo se TUTTI i messaggi sono modificabili; ricevute tecniche, posta inviata o lettori read-only non hanno comandi di scrittura. Per la selezione restano disponibili gli EML autorizzati.
3. **Nuova funzione:** download degli EML selezionati in ZIP (`POST /api/v1/messages/export/eml.zip`), fino a 50 messaggi e 100 MiB non compressi per richiesta. Preflight ACL di ciascun messaggio prima della generazione; nessun archivio parziale se una PEC non è autorizzata o manca sul disco. ZIP temporaneo su disco e cancellazione a risposta terminata. Controllo CSRF, audit individuale `message.download_eml` (`bulk=true`) e aggregato `message.download_eml_zip`. EML originali preservati, nessun flag IMAP modificato.
4. Refactoring delle azioni verso menu e dialoghi CSS condivisi, stop al doppio clic concorrente, UI IT/EN, API e documentazione aggiornate.

### Test e limitazioni

- Verificati test backend isolati su SQLite, controllo IT/EN, design system, parser TSX, brand e componenti statici. **La build TypeScript/Vite completa, il `package-lock.json`, le immagini Docker, test browser, test provider reali, restore PostgreSQL e la verifica di sicurezza indipendente restano da completare prima di un deploy o release stable.**
- Il download ZIP è volutamente limitato per non saturare memoria, storage o sessioni HTTP. Un evento audit indica l'archivio preparato dal server, non può provare che il client abbia completato il salvataggio.
- Questa beta non implementa ancora IMAP Sent/archivi multipli, quota/alert, SMTP di sistema, invii massivi personalizzati, WebPush, LDAP schedulato e ruoli custom.

### Compatibilità e rollback

Schema PostgreSQL **immutato**: ultimo Alembic `007_shared_labels`. Non modificare ID, EML, UID IMAP, chiave Fernet, container o volumi esistenti per aggiornare la GUI. Build con `scripts/build_local_0.3.0-beta.7.sh` su Ubuntu, verifica backup DB+EML e restore isolato, update solo dello stack Portainer `xtrapec` con Compose preflight senza worker, smoke test, poi worker unico. Volumi legacy esterni solo dopo verifica dei mount (`megapec_postgres_data`, `megapec_mail_data`). Vietati `down -v`, prune e downgrade automatici.

## English

**Development beta, NOT deployed or published.** Per-message menu entries now perform the selected action instead of preparing the former selection toolbar. Reopen and spam execute immediately; marking as managed still requires the mandatory operator note in a single dedicated dialog. Add/remove label uses a focused picker; reply and forward open composition directly. A contextual **Bulk actions** menu replaces the old action dropdown/form when multiple messages are selected, sharing the same semantics and server-side permission checks. All readable messages, including read-only and technical receipts, can be selected for EML download; mutations remain restricted. New CSRF-protected ZIP export can include up to 50 authorized original EML files, at most 100 MiB total uncompressed, validated atomically before archiving, temporary files removed after delivery, with per-file and aggregate audit. The database migration level stays 007; browser, real PostgreSQL/provider testing, locked frontend build and deployment remain pending.
