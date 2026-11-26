> **0.3.0-beta.24 — Development preview.** Antispam: anteprima admin del mittente con liste bozza, allow prevale, nessun servizio esterno. SMTP OAuth2 Exchange verifica token Bearer e TLS senza fallback; notifiche sistema, non PEC. Configurare app/service principal/mittente e collaudare reale. Campagne: claim EML univoco, CAS e recupero esiti incerti senza invio.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: Exchange Online SMTP OAuth2 app-only (SMTP.SendAsApp, service principal, mittente autorizzato, TLS 587), Graph/relay invariati. Web Push promemoria con opt-out persistente per account, preferenze per riattivare. Casella disabilitata non accessibile con token. Invii massivi disabilitati nascondono voce anche admin; automatic reconciliation senza replay.

---

# Beta.19 — Tema completo, integrazioni e campagne

Development preview: implementazioni nei sorgenti; prima dell'uso effettuare build e collaudo su clone. Nessuna pubblicazione o deploy automatico.

## Personalizzazione e amministrazione

In Amministrazione > Personalizzazione, selezionare XtraPEC, Oceano, Foresta, Prugna, Ardesia oppure Personalizzato. I due colori primario e accento determinano sfondo, superfici, menu, header, testo, bordi e controlli; i colori semantici di errore/successo restano distinti. L'anteprima a destra (sotto su schermi stretti) mostra dati sintetici, portale o login, chiaro/scuro/sistema, senza cambiare le impostazioni salvate. Il login usa il tema amministrativo; il portale mantiene il modo chiaro/scuro/sistema dell'operatore. Il footer usa il colore secondario del tema. Amministrazione e Preferenze si aprono con sezioni richiudibili, inizialmente chiuse. Il viewport touch richiede scala fissa e non offre più opzioni di zoom; browser e OS possono ignorare tale richiesta. Lo zoom desktop rimane disponibile.

## Invii massivi PEC

Importare fino a 2.000 destinatari distinti da CSV/XLSX/testo. Compilare oggetto e corpo con placeholder `{{colonna}}`. Aggiungere un allegato comune lasciando vuoto il destinatario oppure indicare l'indirizzo PEC esatto di un destinatario importato per un allegato individuale. Limiti: 100 file associati alla campagna, 20 MB complessivi, massimo 5 allegati in ogni singolo invio. Il server convalida l'intera associazione, senza inferirla dai nomi file; gli allegati sono persistiti nel database e inclusi nel backup. L'anteprima non invia nulla. Salvare la bozza, scegliere eventualmente data/ora locale e confermare l'avvio; l'API riceve una data ISO 8601 con timezone e salva in UTC. La campagna non parte prima della data. Pausa/annullamento bloccano i nuovi tentativi, non revocano una PEC già inviata/in corso. Un solo worker, una PEC distinta per destinatario, solo allegati comuni e quelli esplicitamente destinati a quel destinatario, permessi verificati, nessun replay automatico in caso di esito incerto. Consultare esiti e ricevute; riconciliazione automatica avanzata degli esiti ambigui ancora pendente.

## Rubrica aziendale

La rubrica personale resta privata. L'amministratore può gestire la rubrica aziendale e abilitarne la lettura globale agli utenti autenticati; disabilitata per default. Tutti i campi del contatto condiviso (anche telefono/note) diventano visibili agli utenti abilitati: non inserire informazioni riservate. La rubrica condivisa è sola lettura per i non admin. Nei suggerimenti dei destinatari, in caso di stesso indirizzo prevale la voce personale.

## Notifiche email: SMTP, Exchange e Microsoft Graph

In Amministrazione aprire la configurazione delle email di sistema. La scelta SMTP conserva il comportamento precedente; Exchange usa relay SMTP TLS/STARTTLS autorizzato sul server Exchange (non EWS e non autenticazione Basic di Exchange Online). Per Microsoft 365 scegliere Graph: tenant ID e client ID Entra, client secret e casella mittente. Configurare un'applicazione dedicata con permesso di invio applicativo strettamente limitato alla sola casella mittente, verificare con l'amministratore Microsoft 365 il modello di autorizzazione Exchange Application RBAC e l'assenza di concessioni tenant-wide non necessarie. Il secret è cifrato, mai restituito. Il servizio usa client credentials HTTPS e `POST /v1.0/users/{sender}/sendMail`; HTTP 202 indica accettazione della richiesta, non consegna. Eseguire Test invio a un indirizzo di prova. Non cambia SMTP delle caselle PEC, non abilita invii PEC tramite Graph. Riferimenti Microsoft: https://learn.microsoft.com/graph/api/user-sendmail e https://learn.microsoft.com/exchange/permissions-exo/application-rbac. Tenant/provider reali non ancora collaudati.

## Web Push

L'admin abilita Web Push con un contatto email; viene generata e cifrata la chiave privata VAPID. L'operatore deve dare consenso dal browser in Preferenze > Notifiche e registrare il dispositivo. Servono HTTPS, service worker attivo e browser/OS compatibili. Le iscrizioni sono legate alla sessione; dopo scadenza/logout può essere necessario riattivare. Massimo cinque dispositivi per utente, disattivazione centrale revoca le iscrizioni. Endpoint HTTPS esattamente FCM, Mozilla e Apple; redirect vietati. Solo notifiche di nuova PEC, generiche: nessun mittente, oggetto, casella o ID. La coda separata ricontrolla sessione, policy MFA, ACL e assegnazione prima di inviare; scadenza job 5 minuti e TTL provider 60 s, esito incerto senza retry. Il service worker non memorizza messaggi o invii offline. Notifiche reali Chrome/Firefox/Safari e iOS/Android da verificare.

## API (autenticazione di sessione, CSRF per scritture)

- `GET /api/v1/contacts?scope=personal|shared|all` (`all` è autocomplete limitato, non paginato); `GET/PUT /api/v1/contacts/shared-settings`, `POST /api/v1/contacts/shared`, `PATCH/DELETE /api/v1/contacts/shared/{id}`: scritture riservate all'admin, salvo rubrica personale.
- `POST /api/v1/bulk-campaigns/preview` e `POST /api/v1/bulk-campaigns`: `attachments` con `filename`, `content_type`, `content_base64`, `recipient_email` nullable; `POST /api/v1/bulk-campaigns/{id}/start` con `confirmed: true` e `scheduled_at` opzionale, timezone obbligatorio. Permesso bulk per la casella, non nuovi token esterni.
- `GET/PUT /api/v1/system-mail/settings`: `provider`, `graph_tenant`, `graph_client`, `graph_secret` (solo input), compatibile con impostazioni SMTP. `/test` amministrativo.
- `/api/v1/browser-push/settings` GET/PUT admin; `/status` GET, `/subscribe` e `/unsubscribe` POST per sessione autenticata; VAPID pubblico e stato, non chiavi private.

## Upgrade e limiti

Migrazione additiva `017_integrations_campaigns`; conservare volumi, immagini precedenti e chiave Fernet. Nuova dipendenza `pywebpush`. Conservare backup coerente DB+EML e provare restore. Build Docker, PostgreSQL clone, SPA e provider reali obbligatori prima di un deploy. Restano aperti trust/revoca/tempo firma PEC, allegati originali in inoltro e MIME byte-exact, riconciliazione storica/ambigua, antispam, robustezza e distribuzione pubblica. Vedere [roadmap](roadmap.md).
