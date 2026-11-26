> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

# API esterne e token per casella (v0.2.0)

Gli amministratori possono creare **token di integrazione** da **API e token**. Il segreto è mostrato una sola volta e in database viene salvato soltanto l'hash. Associare uno o più ID casella e i soli privilegi necessari: `read`, `download`, `send`. Ogni token ha scadenza e revoca.

Per sistemi terzi usare `Authorization: Bearer <TOKEN>` **soltanto** sotto `/api/v1/external/*` in HTTPS. I token non creano sessioni e non autenticano la normale GUI. Non includerli in URL, log, issue pubbliche o screenshot.

Endpoint principali:

| Metodo | Rotta | Scope |
|---|---|---|
| GET | `/api/v1/external/mailboxes` | `read` |
| GET | `/api/v1/external/messages?mailbox_id=...` | `read` |
| GET | `/api/v1/external/messages/{id}` | `read` |
| GET | `/api/v1/external/messages/{id}/eml` | `download` |
| GET | `/api/v1/external/messages/{id}/attachments/{n}` | `download` |
| POST | `/api/v1/external/send` | `send` |

La dashboard consente revoca immediata. Scope di download e invio sono separati da sola lettura. I log di audit collegano l'operazione al token e alla casella, senza segreto.

Per esempi JSON e schema esatto della API leggere `/api/docs` del proprio server; le rotte sono presenti nella 0.2.0 ma non sono state collaudate su provider PEC reale.
