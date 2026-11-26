> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

> **RC4 (sviluppo):** vedere [correzioni e collaudo 0.4.0-rc.4](collaudo-correzioni-040rc4.md) per assegnazioni operative, dialog, risposte storiche e ricerca impostazioni. Schema 027 invariato; distribuzione non approvata. Le indicazioni precedenti sono storiche.

> **Stato corrente 0.4.0-rc.1:** [sorgenti di sviluppo, collaborazione e PST](collaborazione-040rc1.md). Non distribuire. Pubblicazione RC2 sospesa; indicazioni precedenti storiche. Demo sintetica prima della stable.

> **Stato corrente — 0.3.0-rc.2 candidata, non stable:** beta.30 collaudata 11/11; nuova QA, sicurezza e approvazione RC1 ancora obbligatorie. Vedere [aggiornamenti e compatibilità](aggiornamenti-rc1.md). Le indicazioni di versioni precedenti sono storiche.

## Beta.25 — Notifiche e log policy

GET `/api/v1/notifications?offset=0&limit=25` restituisce `items,total,unread`, limit 1–100. DELETE `/api/v1/notifications/{id}` (404 se non propria/visibile), DELETE `/api/v1/notifications` (count), POST `/api/v1/notifications/read-all` (count). ACL prima di paginazione; rimozione logica in-app, CSRF, non cancella code. GET/PUT `/api/v1/log-policy`, POST `/api/v1/log-policy/test`: admin, CSRF per mutazioni; `retention_days` 0 o 184..36500, `enabled`, `host`, `port`, `transport` tls/tcp. Cambio collector con backlog 409. Test solo trasporto. `/operations/health` aggiunge `log_delivery`, mantiene campo `database` API legacy senza tile UI.

> **0.3.0-beta.24 — Development preview.** PATCH /mailboxes/{id} con solo active per azione dedicata; audit prima/dopo. GET/PUT /platform-extras non espongono né accettano donation_url (422 se presente). POST /platform-extras/reputation-test admin con reputation_enabled, reputation_allow, reputation_block e sender: risultato decision/match senza mutazioni. Verifica ricevute ricalcola hash EML; nessuna elevazione ACL.

---

> **0.3.0-beta.23 — Development preview.** Beta.23: rimosso endpoint presa visione; storico preservato. GET/PUT `/client-ip/settings`, POST `/client-ip/test`, GET/PUT `/platform-extras` admin, GET `/bulk-campaigns/availability`, POST `/browser-push/dismiss-prompt`, PATCH `/access-groups/{id}`, GET `/access-groups/{id}/members`, paginated summary. Disabilitazione casella applicata alle API; verifica ricevuta include historical/evidence_time, proof attested time non data esatta di firma.

---

> **Beta.22 (development preview)** — Sicurezza per tutti, sessioni e avvisi login, nomi pagina unificati, aiuto hover e spaziature condivise. Schema 020. Collaudo completo e RC1 ancora pendenti. Le sezioni precedenti descrivono lo storico.

GET /api/v1/auth/login-options (pubblico, no-store) restituisce remember_enabled e remember_default. POST /auth/login accetta remember_me booleano; il server conserva la scelta nella challenge MFA e rivalida la policy. GET/PUT /auth/session-policy (solo admin) gestiscono duration_minutes intero 1–43200, remember_enabled, remember_default (richiede enabled). GET /auth/sessions?offset=0&limit=20 (max 100) restituisce items/total e metadati delle sole sessioni proprie non scadute, nessun segreto. DELETE /auth/sessions/{id} revoca solo una propria altra sessione, 404 per ID estraneo, 409 per corrente; POST /auth/sessions/revoke-others revoca tutte le altre e challenge login. Mutazioni autenticate con CSRF, /logout per corrente. Audit auth.session_policy_changed/auth.session_revoked/auth.sessions_revoked.

---

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

> Beta.21 (development preview): [Amministrazione, monitoraggio e affidabilità](amministrazione-030b21.md). Design System v2.5, LDAP secondario opzionale con failover TCP, monitoraggio automatico a snapshot, audit campionato e checkpoint esterno, riconciliazione senza reinvio e nuove condizioni PEC. Schema 019 additivo. Restano collaudi reali, trust storico, worker unico e gate RC1.


**Aggiornamento 0.3.0-beta.20 (development preview):** [Affidabilità, prestazioni e impostazioni](affidabilita-030b20.md). Impostazioni piatte e LDAP diretto; indici PostgreSQL e ricerca per parole, cursori API, monitoraggio e HMAC audit, lock worker, MIME originale e ricorrelazione ricevute. Trust CA/CRL opzionale al tempo corrente, non convalida storica o legale. Benchmark SQLite sintetico; collaudo reale, lockfile/build, backup/restore e security assessment bloccano RC1. Le sezioni precedenti descrivono lo storico.


> **Beta.16 — aggiornamento corrente:** Nuovi endpoint mailbox-roles, grant role_id/download/workflow, revoca cache e scope esterno manage. read_filter PEC restituisce 422: usare state. [Guida completa](identita-ruoli-030b16.md).

### Endpoint IMAP cartelle/archivio — beta.13

## Endpoint beta.14 — colori, filtri e riconciliazione

`PATCH /workflow/mailboxes/{box_id}/labels/{label_id}` richiede `color: "#RRGGBB"` e diritti curator su tutte le caselle condivise. `POST /mailboxes/{box_id}/folders/{folder_id}/labels/reconcile` riconcilia etichette automatiche (risposta `renamed`, `linked`, `collision`). `GET /messages` supporta `label_id`, `label_state=with|without`, `sender`, `recipient`, `subject`, `source=xtrapec|provider`, sempre con ACL prima della paginazione. `GET /drafts` supporta `mailbox_id`, `q`, `attachments=with|without`; `GET /bulk-campaigns` supporta `q`, `status`, `mailbox_id` con autorizzazione `bulk_send`. Nessuna modifica schema in beta.14.

La discovery `POST /mailboxes/imap/discover` e `GET /mailboxes/{id}/discover` richiede privilegi amministrativi. L'archivio IMAP separato è configurabile con `GET/PUT/PATCH /mailboxes/{id}/archive`, `GET /mailboxes/{id}/archive/discover`, `POST /mailboxes/{id}/archive/folders` (senza SMTP). È applicato il limite di un archivio per casella. Schema `MailboxIn.folder_mappings` per la prima configurazione.

### API 0.3.0-beta.12 — quote e preferenze notifica

- `POST /api/v1/mailboxes/quota/refresh` — admin e CSRF, crea richieste IMAP persistenti, non chiama il provider nel thread HTTP; ritorna `scheduled/total/status`.
- `GET /api/v1/mailboxes/quota/summary` — admin, snapshot/status per ciascuna casella. `GET /api/v1/mailboxes/quota/visible` — lista quota per sole caselle autorizzate all'utente.
- `GET /api/v1/notifications/email-preferences` — valori effettivi personali, canali piattaforma e override per casella consentita. `PUT /api/v1/notifications/email-preferences` — quattro flag personali separati. `PUT /api/v1/notifications/email-preferences/mailboxes/{box_id}` — flag `new_mail`/`assigned` per singola casella autorizzata. La revoca della lettura invalida subito l'idoneità alla notifica email.
- `POST /api/v1/notifications/read-all` — marca lette soltanto le notifiche attualmente visibili secondo ACL.
- `GET /api/v1/auth/policies/users/{user_id}/effective` — solo admin, policy combinata `optional/any/totp/passkey/both`, regole globali/utente/gruppo e floor amministratore.
- Campi nuovi: `EmailOutbox.user_id/mailbox_id/message_id`, `Notification.in_app_visible`, `MailboxQuotaSnapshot.refresh_requested_at/refresh_status/error_type`. Migrazione additiva `012_email_preferences_quota_jobs`.


---

> **Beta.11:** permesso `can_bulk_send` separato in grant utente/gruppo, obbligatorio per `/bulk-campaigns` insieme al permesso `send`; `/contacts/resolve` (POST, massimo 250 email, solo contatti del richiedente); `/mailboxes/quota/visible` (GET, snapshot delle sole caselle autorizzate).

## API beta.10 — campagne e MFA

Campagne: `GET/PUT /api/v1/bulk-campaigns/settings`, `POST /api/v1/bulk-campaigns/preview`, `POST/GET /api/v1/bulk-campaigns`, `GET /api/v1/bulk-campaigns/{id}`, `POST /api/v1/bulk-campaigns/{id}/{start|pause|cancel}` e report CSV. Policy: `GET/PUT /api/v1/auth/policies`, `PUT /api/v1/auth/policies/users/{id}`, `PUT /api/v1/auth/policies/groups/{id}`. Protezioni CSRF, ruoli e grant verificate nelle API. [Campagne](invii-massivi-030b10.md) · [Policy](policy-autenticazione-030b10.md).

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# API di XtraPEC 0.3.0-beta.3

**API 0.3.0-beta.3:** `GET /api/v1/mailboxes/summary` restituisce conteggi per casella e stato errori autorizzato; `GET /api/v1/users`, `/contacts`, `/drafts`, `/integrations/tokens`, `/workflow/mailboxes/{id}/rules` accettano `paginated=true`, `offset` e `limit` (risposta `{total,items}`; default array conservato per compatibilità). Nuove rotte `auth/mfa/status|setup|confirm|login|disable` e `auth/passkeys/register|login` (options/verify), più cancellazione passkey. Nuove opzioni in `MailboxUpdate` e AST `RuleIn.expression`. [Guida](nuove-funzioni-030b2.md).


**API 0.3.0-beta.1:** `GET /api/v1/messages` accetta `include_receipts` (false in Inbox di default), `delivery_status` (solo outbound), `from_date`, `to_date`, `read_filter` e `q` anche su testo indicizzato. La lettura `GET /api/v1/messages/{id}` ritorna `is_pec_transport`, `original_subject`, `original_sender`, `original_recipients`, `original_cc` e `body_text` originale. Nessuna migrazione DB nuova. [Dettagli operativi](pec-originale-localizzazione-030.md).


Le API JSON della release sono sotto `/api/v1`. Swagger UI è disponibile alla rotta `/api/docs` e lo schema OpenAPI a `/api/openapi.json` quando il servizio è in esecuzione.

## Autenticazione

`POST /api/v1/auth/login` con username e password crea cookie `mp_session` (HttpOnly) e `mp_csrf` (leggibile dal browser). Le richieste `POST`, `PUT`, `PATCH`, `DELETE` effettuate in sessione devono inviare `X-CSRF-Token` con il contenuto del cookie `mp_csrf`. I due cookie sono protetti da SameSite Strict; in HTTPS devono avere `Secure`.

In 0.2.0 i token API per sistemi terzi sono disponibili nella sezione amministrativa **API e token** e hanno scope e caselle autorizzate. **Non** usare i cookie di sessione come token permanenti; vedere [Integrazioni API](integrazioni-020.md).

## Rotte principali

| Metodo | Path | Scopo |
|---|---|---|
| GET | `/api/health` | Verifica API e database |
| POST | `/api/v1/auth/login` | Login locale |
| GET | `/api/v1/auth/me` | Utente corrente |
| POST | `/api/v1/auth/logout` | Logout |
| PATCH | `/api/v1/auth/preferences` | Lingua e tema |
| POST | `/api/v1/auth/password` | Cambio password locale |
| GET/POST | `/api/v1/users` | Elenco e creazione utenti (admin) |
| PATCH | `/api/v1/users/{id}` | Modifica utente (admin) |
| GET/POST | `/api/v1/mailboxes` | Elenco visibile / creazione caselle (admin) |
| PATCH | `/api/v1/mailboxes/{id}` | Stato/intervallo/credenziali (admin) |
| GET/PUT | `/api/v1/mailboxes/{id}/grants` | Lettura e impostazione autorizzazioni |
| POST | `/api/v1/mailboxes/{id}/test` | Test IMAP/SMTP (admin) |
| POST | `/api/v1/mailboxes/{id}/sync` | Richiesta polling (gestore) |
| GET | `/api/v1/messages` | Lista, filtri, paginazione |
| GET | `/api/v1/messages/{id}` | Dettaglio e audit lettura |
| GET | `/api/v1/messages/{id}/eml` | Download EML con audit |
| GET | `/api/v1/messages/{id}/attachments/{index}` | Download allegato con audit |
| PATCH | `/api/v1/messages/{id}/assign` | Smistamento controlled |
| PATCH | `/api/v1/messages/{id}/state` | Gestita/Da gestire/Spam |
| POST | `/api/v1/messages/send` | Invio SMTP |
| GET | `/api/v1/audit` | Audit con filtri disponibili |

## Creare una casella: policy storico obbligatoria

Il JSON della creazione richiede anche una di queste impostazioni, oltre ai campi PEC:

```json
{"initial_sync_policy": "all", "initial_sync_cutoff_date": null}
```

oppure:

```json
{"initial_sync_policy": "until_date", "initial_sync_cutoff_date": "2026-11-20"}
```

oppure:

```json
{"initial_sync_policy": "none", "initial_sync_cutoff_date": null}
```

La data è obbligatoria soltanto in modalità `until_date`. Una chiamata senza policy o con combinazioni non valide riceve 422. La scelta è immutabile nella 0.2.0. La risposta della casella include `initial_sync_status`, `initial_snapshot_max_uid`, contatori di importazione e timestamp completamento.


## API aggiunte in 0.2.0

- `GET/POST/PATCH/DELETE /api/v1/contacts` e `{id}`: rubrica privata.
- `GET/POST/PUT/DELETE /api/v1/drafts` e `{id}`: bozze personali; POST/DELETE allegati; `POST /api/v1/drafts/{id}/send`.
- `GET/POST/DELETE /api/v1/workflow/mailboxes/{box_id}/labels` e `rules`: etichette, regole, modifiche.
- `GET/PUT/DELETE /api/v1/workflow/messages/{id}/labels/{label_id}`: gestione etichette per messaggio.
- `GET /api/v1/messages/{id}/receipts` e `/{receipt_id}/eml`: ricevute correlate non firmate/verificate.
- `GET /api/v1/messages/{id}/attachments.zip`: ZIP allegati.
- `GET/POST /api/v1/integrations/tokens`, `DELETE /api/v1/integrations/tokens/{id}`: token amministrativi.
- `/api/v1/external/*`: API bearer per caselle/scope autorizzati, vedere [Integrazioni API](integrazioni-020.md).
- `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `PATCH /api/v1/notifications/preferences`: centro notifiche.
- `GET /api/v1/audit/export.csv`: download filtrato e autorizzato (massimo 50.000 righe).

Richieste mutative GUI protette da sessione e CSRF; le richieste external richiedono token Bearer. L'OpenAPI effettiva è disponibile a `/api/docs`.


## Beta.4 — API identity

Nuove risorse admin `/api/v1/access-groups`, `/api/v1/access-groups/{id}/members/{user_id}`, `/api/v1/access-groups/{id}/mailboxes`, `/api/v1/ldap/settings` e `/api/v1/ldap/sync`. `UserIn` non accetta più il ruolo di una casella in fase di creazione. Ogni chiamata richiede cookie admin, CSRF per metodi di scrittura e MFA completata.

## API beta.5

`PATCH /api/v1/messages/{id}/state` requires `confirmed:true` and nonblank `note` for `state:managed`; `POST /api/v1/messages/batch/actions` validates a 2–250-message selection before writing; `GET /api/v1/messages/{id}/history` provides scoped events. Shared labels are scoped through mailbox associations.

## Beta.6 - ricerca conversazioni, audit e permessi

`GET /api/v1/messages/{id}/conversation` cerca per oggetto normalizzato tra inbound e outbound visibili. `POST /api/v1/messages/batch/actions` accetta 1-250 messaggi, mantenendo note/controlli RBAC. `GET /api/v1/audit/export.csv` supporta `user_id`, `message_id` e `mailbox_ids` ripetuti (massimo 100). `GET /api/v1/mailboxes/{id}/grants` e `/group-grants` supportano `paginated=true`, `q`, `limit`, `offset`; nuove operazioni di revoca e dettaglio grant. La risposta `GET /api/v1/messages/{id}` può contenere `body_html` già sanificato.

## Beta.7 — esportazione ZIP EML selezionati

`POST /api/v1/messages/export/eml.zip` richiede sessione autenticata, cookie CSRF e header `X-CSRF-Token`; JSON `{"message_ids":["<UUID>","<UUID>"]}` (1..50 ID univoci). Risponde `application/zip` dopo controllo preventivo dei permessi di lettura su **ogni** messaggio; `403` se uno non è accessibile, `404` se un EML manca, `413` se supera 100 MiB non compressi, `422` su payload non valido. Nessun archivio parziale. L'azione scrive `message.download_eml` per ogni file e `message.download_eml_zip` come evento aggregato. `Cache-Control: no-store`. Non altera gli EML originali.


## Beta.15 — Personalizzazione e Design Policy

`GET /api/v1/branding` restituisce `{revision: string|null}`; `GET /api/v1/branding/logo` restituisce PNG autenticato, 404 se assente. `PUT /api/v1/branding` accetta JSON `image_base64` (admin, CSRF); `DELETE /api/v1/branding` ripristina il logo (admin, CSRF). Max 1 MiB decodificato, 1600×600; rifiuta SVG, animazioni e formati non consentiti. Audit: `branding.logo_updated`, `branding.logo_reset`.


> **Beta.17 — Mobile/PWA:** layout a schede fino a 768 CSS px, disclosure filtri con distacco 16 px, PWA online-only su HTTPS, icona ufficiale, zoom touch bloccato di default con preferenza accessibilità. Nessuna modifica a API/ACL/schema. Vedere [guida mobile](mobile-pwa-030b17.md) e rapporto QA; build e collaudo reale pendenti.


- [API PEC avanzata e tema](pec-avanzata-030b18.md)

## Aggiornamento beta.26 — Backup selettivi

Backup e ripristino integrati in Amministrazione, 12 categorie, destinazioni locali/remote, schedulazione, retention e monitoraggio; disabilitati per default. Restore soltanto su clone isolato con MFA/passkey recente e controlli di compatibilità; nessun replay. Cifratura e chiave distinta, preservare chiave applicativa e copie esterne, mantenere backup nativi. Collaudo reale e DR ancora necessari. [Guida completa](backup-restore-030b26.md).


**Beta.29:** consultare [Hardening, collaudo e continuità operativa](sicurezza-hardening-030b29.md). Nessuna modifica del workflow PEC; nuova candidata non approvata al deploy.

## Aggiornamento beta.30

[Guida beta.30: PostgreSQL esterno, informazioni versione, monitoraggio disco host](funzioni-030b30.md). Candidata QA, non distribuire; schema additivo 024, sicurezza ancora bloccata.
`GET /api/v1/release` legge metadati e cache; `POST /api/v1/release/check` richiede sessione completa e CSRF. `GET /api/v1/operations/health` (admin) include `host_storage` con stato, checked_at, filesystems, unavailable_roles e database_mode. Nessuna modifica di configurazione via questi endpoint.


**0.4.0-rc.2 (sviluppo):** [composizione HTML, visibilità posta inviata, ricevute, API e upgrade](composizione-visibilita-040rc2.md). Nessun deploy o pubblicazione approvati.

Le API di [impersonificazione](impersonificazione-040rc3.md) richiedono sessione amministrativa, CSRF e prova forte nuova, con contesto esplicito e allowlist di consultazione.


> RC5 (sviluppo): scelta irreversibile alla prima installazione, accessi personali e migrazione 028, rubrica e filtro Tutti. Consultare [RC5](modalita-installazione-040rc5.md).


> 0.6.0: per nuove policy, cifratura, compatibilità API e migrazione obbligatoria consultare [Novità 0.6.0](novita-060.md).


## Aggiornamento 0.7.0

POST /auth/admin-actions/begin e /verify per azione/target, poi header X-XtraPEC-Admin-Proof nella mutazione. Proof massimo 90s, consumata nella transazione, sessione e CSRF invariati. CRUD firme della casella supporta restricted e audiences (scope, principal_id). Per i dettagli vedi [Novità 0.7.0](novita-070.md).


### 0.7.1: sessione ristretta e firme

`auth/me` e le risposte di autenticazione espongono `password_change_required`; se true, accesso applicativo 403, `POST /api/v1/auth/password` con CSRF e MFA completata; richiede `current_password` e `new_password` diversi. GET signature-selection restituisce default_id null per forced_id; PUT rifiuta modifiche con 403. Prova MFA amministrativa resta obbligatoria alla mutazione.


## Aggiornamento 0.8.0

Vedi [regole, LDAP, assegnazioni e compatibilità](novita-080.md) per le nuove funzionalità e i limiti di collaudo.

`POST /api/v1/ldap/test` (admin), `POST /api/v1/messages/{id}/reject-assignment` (`{"reason":"..."}`), `POST /api/v1/workflow/mailboxes/{box}/rules/{rule}/preview` (`{"include_processed":false}`), `GET /api/v1/workflow/mailboxes/{box}/rule-runs/latest`, `POST /api/v1/workflow/mailboxes/{box}/rule-runs/{id}/confirm` (`{"expected_count":123}`), `POST /api/v1/workflow/mailboxes/{box}/rule-runs/{id}/cancel`. Sessione UI/CSRF e ACL esistenti, scope casella e proprietario job; preview/confirm HTTP 202, conteggio/anteprima obsoleti 409, no accesso 403/404. `stop_processing` bool (default false) in regole, `can_reject_assignment` bool nella lista/dettaglio. Nessuna nuova capacità per token esterni.


## Aggiornamento 0.8.1


Le rotte esistenti `/api/v1/workflow/mailboxes/{box_id}/rules/{rule_id}/preview`, `/rule-runs/latest`, `/rule-runs/{run_id}/confirm` e `/cancel` (relative alla casella) mantengono il contratto precedente. Campi aggiuntivi: `total` (intero o null per legacy), `confirmed_at` (timestamp o null), `failed_count` (intero), `error_code` (codice o null), `report_available` (booleano). Nuovo GET `/api/v1/workflow/mailboxes/{box_id}/rule-runs/{run_id}/report.xlsx?lang=it|en` (default it): sessione e autorizzazioni del job; 409 se report non disponibile. `completed` con fallimenti indica completamento con errori; `failed` indica arresto del job. Nessun replay automatico. Schema `036_rule_run_reports` additivo da `035_rule_runs`: quattro colonne e tabella `rule_run_results`; nessuna riscrittura PEC. I backup applicativi accettano schema 035 compatibile e non esportano i job/report temporanei; nel ripristino vengono azzerati. Backup fisici coerenti includono i job. Concludere/annullare i job prima del freeze. Nessun downgrade automatico; rollback coerente dati/immagini/configurazione/chiavi, riconciliare scritture e invii successivi.



## Aggiornamento 0.8.2

`GET /api/v1/messages` e `GET /api/v1/messages/{message_id}` possono includere `assignment_rejection` (oggetto opzionale: `actor` stringa/null, `reason` stringa 1–1000 caratteri), solo se la PEC è visibile, non assegnata e il richiedente ha gestione effettiva della casella controllata in modalità aziendale. Il campo è assente altrimenti. Nessuna nuova route e nessun ampliamento ACL/token. Le motivazioni non sono duplicate in nuovi campi persistenti: si usa l'audit cifrato già esistente, ordinato per timestamp e ID, con un massimo di 32 eventi pertinenti per PEC della pagina; se non si può stabilire un rifiuto corrente, il badge resta assente. Vale la normale retention audit, pertanto un rifiuto eliminato dalla retention non è ricostruito. Le regole con azioni legacy sconosciute impediscono di mostrare un rifiuto potenzialmente superato. Query batch limitata agli ID della pagina già autorizzata, massimo 250 PEC; nessuna richiesta HTTP per riga. Nessun impatto sui backup/migrazioni, nessun reinvio.



### 0.8.2 REV2 — condizioni del rifiuto

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati. `can_reject_assignment` e il POST reject-assignment condividono le condizioni; HTTP 409 con lease attivo, 403 se non autorizzato. Nessuna modifica allo schema o ampliamento ACL.
