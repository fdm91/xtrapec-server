# Indirizzo IP client e proxy attendibili

Percorso: Amministrazione → Indirizzo IP client. Solo admin. Impostazione iniziale `peer` usa il peer TCP visto dall'API. Dietro web/proxy può mostrare l'indirizzo del container, non client. Non falsificare IP o usare `0.0.0.0/0` come rete fidata.

| Sorgente | Quando usarla |
|---|---|
| peer | Nessuna fiducia header; default sicuro finché topologia non verificata |
| xff | Catena proxy nota, edge sovrascrive X-Forwarded-For e hop fidati verificati |
| x-real-ip | Solo se proxy direttamente fidato imposta valore reale e non accetta header client; web interno può sovrascriverlo |

1. Inventaria IP effettivi di NPM e web interno, reti Docker e eventuale LB. Il web interno è il peer immediato dell'API. Non includere client, altre reti o DB nella trust list. Preferire IP stabili o CIDR piccoli dedicati; se IP dinamici, verificare variazione dopo redeploy.
2. Configura edge affinché elimini XFF fornito dal client e inserisca IP di peer reale; il web interno accoda il proprio hop. Verifica `X-Real-IP`/`X-Forwarded-For` reali sulla catena. Inserisci solo indirizzi/CIDR attendibili, usa il test dalla GUI prima di salvare. Testa da un client e da una rete distinta, anche con header sintetico contraffatto in laboratorio; l'IP rilevato non deve diventare quello falsificato.
3. Salva solo dopo esito coerente. Verifica audit e sessione. Non interpretare un IP come identità verificata. Se risultati incerti, torna a peer e correggi proxy; non usare trust wildcard. Non modificare NPM in produzione senza controllo degli altri vhost.

## Parametri — Settings

Riferimento del contratto API, non necessariamente etichette GUI. I default indicati sono del modello richiesta; i valori salvati, la GUI e i validatori incrociati possono applicare altre condizioni. Non utilizzare direttamente API interne per aggirare conferme o permessi.

| Parametro | Tipo / valori | Default schema | Vincoli dichiarati | Significato |
|---|---|---|---|---|
| `source` | `Literal['peer', 'xff', 'x-real-ip']` | `'peer'` | — | Sorgente IP client: peer, xff o x-real-ip; impostare trust proxy prima. |
| `trusted_proxies` | `list[str]` | `factory: list` | `max_length=32` | CIDR/IP dei soli proxy realmente fidati; non usare rete Internet o client. |

## Test di spoofing su ambiente isolato

Identifica peer TCP effettivo dell'API e l'intera catena proxy. Configura solo indirizzi o CIDR strettamente necessari e verifica che il proxy sovrascriva gli header fidati; un client non deve poter scegliere arbitrariamente il proprio IP auditato. Da client controllato esegui una richiesta normale e una con header X-Forwarded-For/X-Real-IP artificiale, senza alterare credenziali, e verifica nel log autorizzato che l'indirizzo risultante sia quello previsto o il peer non fidato. Non testare su vhost estranei. Se la prova non passa, torna al comportamento peer e correggi catena; non impostare una rete universale come trusted per comodità. La trust policy non sostituisce ACL, autenticazione o firewall. Dopo modifica verifica login, rate limit applicabile e audit con sessione di test.
