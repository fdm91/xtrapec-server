# HTTPS e reverse proxy

## DNS, TLS e porte

Per un nuovo dominio, configura record A/AAAA verso il reverse proxy effettivo, verifica risoluzione da rete esterna e certificato valido per il nome. Non pubblicare direttamente `api:8000` o PostgreSQL `5432`. Il web include già il proxy `/api/` e le policy di frontend.

| Campo Nginx Proxy Manager | Valore |
|---|---|
| Domain Names | Il dominio XtraPEC effettivo |
| Scheme | http |
| Forward Hostname | Alias `XTRAPEC_WEB_ALIAS` (stesso Engine e rete) |
| Forward Port | 80 |
| Cache Assets | OFF durante collaudo |
| SSL | Certificato valido, Force SSL dopo verifica |
| Access List | Privata fino al collaudo |

Se il proxy è sullo stesso host ma fuori Docker, il Compose CLI espone `127.0.0.1:8088`. Non usare quell'indirizzo da NPM containerizzato: sarebbe il loopback di NPM. Usa i template [Portainer](portainer.md) per la rete condivisa.

## Limiti di upload e timeout

Il web incluso nel sorgente limita il body generale a 145m, branding a 2m, campagne a 32m e prevede timeout estesi e streaming per import/download backup. Il limite applicativo `MAX_MESSAGE_BYTES` è distinto. Il proxy esterno non deve ridurre accidentalmente i limiti necessari: verificare 413/504 e la dimensione reale dell'EML (allegati codificati inclusi). Non disabilitare tutti i limiti globalmente; riservare eventuali eccezioni agli endpoint autorizzati e con spazio verificato. Non aggiungere `unsafe-inline` o wildcard CORS per correggere problemi di accesso.

## Cookie, WebAuthn e IP reale

Mantieni `COOKIE_SECURE=true`, RP ID = dominio senza schema/porta e origin = URL HTTPS effettivo. Verifica login e passkey su browser reali. Configura i proxy attendibili dalla dashboard di sicurezza: solo IP/reti dei reverse proxy effettivi, non l'intera rete client. Controlla che l'header IP reale venga sovrascritto dal proxy fidato e che un client non possa falsificare l'origine. Non cambiare dominio dopo l'iscrizione passkey senza piano di recupero. HSTS solo dopo aver verificato TLS e gestione certificati; non attivare preload o subdomains senza una decisione esplicita.

```bash
curl -fsS https://pec.example.invalid/api/health
curl -I https://pec.example.invalid/
```

Sostituisci il dominio e usa il contesto autorizzato. Un 401/403 dalla Access List è previsto per accessi non autorizzati; non aggirare il controllo con `-k`.

## Riferimenti operativi

[Rete, firewall e pubblicazione HTTPS](network-production.md) · [Indirizzo IP client e proxy attendibili](proxy-trust.md)

## Collaudare proxy senza indebolire TLS

Prima verifica il web dalla posizione del reverse proxy; con NPM stesso Engine usa l'alias Docker previsto e la porta interna del web. L'upstream HTTP privato e l'origin HTTPS dell'utente sono livelli diversi: il browser deve sempre usare il dominio HTTPS configurato anche per WebAuthn. Verifica redirect HTTP→HTTPS, cookie Secure, accesso e fattori con il dominio definitivo. Se compare 502, controlla DNS Docker, porta, health web e log proxy; non pubblicare direttamente API come soluzione. Se 413, confronta limiti del reverse proxy e web/API con dimensione MIME/base64, non alzare valori globali indiscriminatamente. Per timeout durante invio, controlla stato del tentativo prima di ripetere. Se IP utente è sempre quello del proxy, segui [proxy trust](proxy-trust.md); non fidarti di header inviati dal browser. Non usare `curl -k` come prova di TLS riuscito; controlla certificato, catena e nome. Prima di ogni cambio NPM salva configurazione privata e valida tutti i vhost.
