# Rete, firewall e pubblicazione HTTPS

## Matrice delle connessioni

| Origine | Destinazione | Porta/protocollo | Regola |
|---|---|---|---|
| Client | Reverse proxy | TCP 443, 80 solo redirect/ACME | TLS valido, accesso privato iniziale |
| Nginx host | Web | 127.0.0.1:8088 HTTP | Solo host, CLI |
| NPM | Web | alias:8080 HTTP | Solo rete ingress Docker dedicata |
| Web | API | api:8000 HTTP | Rete applicativa, nessuna porta host |
| API/migrate/worker | PostgreSQL | 5432 TCP o porta configurata | Rete applicativa o allowlist esterna + verify-full |
| Worker/API test | Provider IMAP | tipico 993 TLS / 143 STARTTLS | Egress verso provider autorizzato |
| Worker/API test | Provider SMTP PEC | tipico 465 TLS / 587 STARTTLS | Egress verso provider autorizzato |
| Worker/API | LDAPS/STARTTLS | 636/389 TCP secondo config | Solo directory autorizzata |
| Worker | SMTP sistema/Graph/Push | SMTP configurata o HTTPS 443 | Solo servizi configurati |
| Worker | Syslog / backup | 6514 TLS, SFTP 22, HTTPS 443, mount host | Solo destinazioni approvate |

Le porte tipiche non sono una configurazione universale. DNS/NTP, ACME e registry dipendono dall'infrastruttura. La rete applicativa dei template permette egress; non renderla `internal` alla cieca se worker deve raggiungere provider. Limita egress con firewall host/di rete dopo test, evitando blocchi su IP dinamici non documentati.

## Procedura prima di pubblicare

1. Riserva DNS stabile; verifica A e AAAA con resolver autoritativo/cliente. Se non esiste percorso IPv6, non pubblicare AAAA. Verifica porta 443 e ACME secondo metodo scelto. Non cambiare record di servizi esistenti.
2. Per Nginx host, usa il seguente esempio in un nuovo virtual host, sostituendo percorsi e dominio. Prima prepara certificato valido con il meccanismo ACME già approvato; testa `nginx -t` prima del reload. Non sovrascrivere configurazione esistente. NPM: usa la tabella del [reverse proxy](proxy.md), non incollare un intero blocco `server` in Advanced.

```nginx
server {
    listen 80;
    server_name pec.example.invalid;
    return 301 https://$host$request_uri;
}
server {
    listen 443 ssl;
    server_name pec.example.invalid;
    ssl_certificate /etc/letsencrypt/live/pec.example.invalid/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/pec.example.invalid/privkey.pem;
    client_max_body_size 145m;
    location / {
        proxy_pass http://127.0.0.1:8088;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto https;
        proxy_read_timeout 120s;
    }
}
```

Questo esempio copre traffico ordinario; non abilita implicitamente import/backup di 100 GiB. Verifica route e buffering per grandi archivi e adotta limiti dedicati solo dopo autorizzazione e collaudo. Non esporre `api` o DB per risolvere 502. L'Nginx interno sovrascrive X-Real-IP e accoda XFF: in una catena a due proxy preferire XFF con tutti i proxy reali fidati e header iniziale sovrascritto, dopo test; altrimenti resta peer. Consulta [IP client](proxy-trust.md).

## Verifica

```bash
curl -I https://pec.example.invalid/
curl -fsS https://pec.example.invalid/api/health
docker ps --format 'table {{.Names}}	{{.Ports}}'
```

Da un client autorizzato verifica certificato, cookie Secure, redirect, 401/403 non autorizzati, upload rappresentativo, download EML, passkey, ACL e accesso al vhost esistente prima/dopo. `curl -k` non è un test TLS valido. Prima di HSTS verifica rinnovo certificato; non attivare preload/subdomains senza piano.

## Matrice di collaudo rete e isolamento

Da un client autorizzato verifica risoluzione A/AAAA, certificato e hostname HTTPS; verifica anche che l'accesso anonimo sia negato nell'ambiente privato. Dal proxy verifica solo l'upstream web. Dal nodo applicativo verifica che API possa raggiungere PostgreSQL e worker possa raggiungere i provider configurati. Usa i nomi DNS del provider e le porte contrattuali; non aprire l'intera rete di gestione per comodità. Il traffico LDAP e SMTP di sistema è distinto da IMAP/SMTP PEC. Un proxy su host differente richiede percorso privato e regole ACL esplicite; non estendere una bridge Docker fra host indipendenti.

Con `docker ps --format 'table {{.Names}}	{{.Ports}}'` verifica assenza di pubblicazioni DB/API non previste. Ispeziona solo le reti coinvolte per alias e subnet, non stampare le environment. Se NPM ha altri vhost, prima di modificare la rete verifica tutti gli upstream e `nginx -t`: un hostname statico non risolvibile può bloccare l'intero proxy. Conserva la configurazione originale, applica la modifica minima e verifica tutti i servizi preesistenti. Il rollback deve riguardare la sola nuova connessione o vhost, non altri stack.
