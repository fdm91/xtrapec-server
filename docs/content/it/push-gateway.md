# Gateway push centrale 0.1.0 — candidato

**Solo manutentore XtraPEC; non installare presso i clienti.** Il servizio ha sorgenti in `push-gateway/` nel repository server. Non esiste ancora un deployment pubblico verificato. Il backend 0.8.3 contiene esclusivamente l'URL ufficiale e il client del contratto 2; non contiene chiavi Firebase. Il gateway non è necessario per usare il portale, l'archivio PEC o la posta.

## Confine di fiducia e prerequisiti

Usare un progetto Firebase **dedicato al test**, separato da quello di produzione. Registrare l'app `it.xtrapec.android.test`; per produzione usare un progetto e un volume separati e `it.xtrapec.android`, con il certificato effettivo di firma Play. Configurare App Check con Play Integrity per produzione. L'eventuale provider debug è riservato al progetto/host di laboratorio isolato; non ammetterlo in produzione. Abilitare le API FCM HTTP v1 e App Check. Creare un service account dedicato al gateway con solo Firebase Cloud Messaging API Admin e Firebase App Check Token Verifier (oppure ruoli personalizzati equivalenti, verificati). Evitare Owner/Editor e accessi a dati PEC. Conservare il JSON privato esclusivamente sul server del manutentore. Non inserirlo in GitHub, Docker Hub, Drive, log o messaggi. Se in futuro si usa una piattaforma che supporta identità senza chiavi, preferirla dopo una verifica di compatibilità.

Documentazione ufficiale: [App Check custom backend](https://firebase.google.com/docs/app-check/custom-resource-backend), [Android limited-use tokens](https://firebase.google.com/docs/app-check/android/custom-resource), [Play Integrity](https://firebase.google.com/docs/app-check/android/play-integrity-provider), [FCM HTTP v1](https://firebase.google.com/docs/cloud-messaging/send/v1-api), [quote e prezzi](https://firebase.google.com/pricing). FCM è senza costo per messaggio; hosting, altri servizi, quote App Check/attestation e requisiti del progetto vanno verificati in console.

## Avvio in laboratorio, senza esposizione Internet

Richiede Docker Engine con Compose v2 e Linux AMD64 (altri target non ancora verificati). Usare il sorgente esatto approvato. In `push-gateway/`, copiare `.env.example` in `.env` con permessi 0600; compilare Project ID e App ID Firebase del progetto test, e impostare i due percorsi host dei secret. Non sostituire i placeholder con credenziali nei sorgenti. Creare una directory privata fuori dal contesto build, installare il file service account con UID/GID 10001 e modalità 0400. Generare **una sola volta** una chiave Fernet indipendente, 32 byte random codificati base64url; non rigenerarla su un volume esistente. Conservare le chiavi separatamente, con backup cifrato e accessi limitati. Esempio solo su nuova directory/volume di laboratorio:

```bash
umask 077
install -d -m 0700 /opt/xtrapec-push/secrets
# Installare il JSON privato ottenuto da Google, senza copiarlo nei sorgenti.
# Generare una nuova chiave SOLO se il file non esiste.
test ! -e /opt/xtrapec-push/secrets/registry.key &&
  openssl rand -base64 32 | tr '+/' '-_' > /opt/xtrapec-push/secrets/registry.key
chown 10001:10001 /opt/xtrapec-push/secrets/registry.key
chmod 0400 /opt/xtrapec-push/secrets/registry.key
docker compose config --quiet
docker compose build gateway
docker compose up -d gateway
curl -fsS http://127.0.0.1:8099/healthz
curl -fsS http://127.0.0.1:8099/v1/status
```

Tenere `PUSH_ACCEPT_TRAFFIC=false` e `PUSH_PUBLIC_READY=false` inizialmente. La health indica liveness, lo status indica readiness per il contratto. La configurazione incompleta impedisce l'avvio; credenziali OAuth non valide mantengono readiness false. Dopo verifica di permessi IAM, progetto e configurazione Firebase, consentire traffico solo nel laboratorio privato per il collaudo; `PUSH_PUBLIC_READY` va attivata soltanto dopo le verifiche di integrazione. Le due flag sono del manutentore, non degli amministratori delle istanze. Non usare il gateway di test come servizio di produzione.

Il Compose candidato pubblica soltanto 127.0.0.1:8099. Per Nginx Proxy Manager containerizzato predisporre rete Docker dedicata con upstream gateway:8099 e nessuna porta host esposta (override da validare); non reindirizzare al loopback del container proxy. Ingress HTTPS valido, host esatto, dimensione body 8 KiB, header limitati, limiti connessioni/rate e timeout anche al proxy; non registrare Authorization, X-Firebase-AppCheck, body o query. Non fidarsi di header IP forwarded: il limite per peer vede il proxy e va dimensionato come limite condiviso. Egress HTTPS verso Google (OAuth/App Check/FCM), DNS/TLS verificati; nessun Docker socket. Non esporre direttamente la porta 8099, non collegare il gateway a reti PostgreSQL o storage PEC. Nessun deploy automatico.

## Contratto HTTP v2 (app e backend)

Tutte le mutazioni sono JSON, `contract:2` intero, campi esatti; nessun testo PEC o origin dell'istanza. L'app genera un binding casuale 32 byte base64url senza padding (43 caratteri); grant, challenge ID e nonce sono generati dal gateway nello stesso formato. HTTPS obbligatorio esternamente. Gli errori JSON sono `{"contract":2,"code":"..."}`, senza eco dei dati. Le risposte sono no-store.

| Metodo e percorso | Autenticazione e contenuto | Successo |
|---|---|---|
| GET /healthz | Liveness | 200 status ok |
| GET /v1/status | Pubblico, nessun segreto | 200 contract, ready |
| POST /v1/enroll/start | Header X-Firebase-AppCheck token monouso nuovo; contract, token FCM, binding | 202 contract, challenge_id, expires_at |
| POST /v1/enroll/confirm | **Altro** token App Check monouso; contract, challenge_id, nonce, binding | 201 contract, grant, binding, expires_at |
| POST /v1/grants/verify | Authorization Bearer grant; contract, binding | 200 contract, valid, expires_at |
| POST /v1/deliver | Authorization Bearer grant; contract, binding | 202 contract, accepted |
| POST /v1/grants/revoke | Authorization Bearer grant; contract, binding | 200 contract, revoked |

Tutti gli expiry sono Unix secondi UTC. Il gateway invia la challenge data-only con type=xtrapec_enroll, binding, challenge_id, nonce (TTL 120 s); non la restituisce nel body HTTP. L'app deve accettarla solo per un enrollment iniziato localmente, verificare binding e challenge ID anche se arriva prima della risposta HTTP, e confermare con nuovo App Check limited-use token. Non mostrare la challenge come notifica. Il segnale ordinario contiene esattamente type=xtrapec e binding (TTL 60 s). L'app verifica binding corrente, consenso OS e opt-in prima di mostrare un avviso generico localizzato; nessuna lettura PEC senza sessione valida. Il grant è una capability per il solo dispositivo, durata massima sette giorni; non è una credenziale Google. Trasferire all'istanza via PUT /api/v1/mobile/devices/current solo contract, grant e binding. Non riutilizzare binding tra account/istanze; su logout, cambio istanza/token o revoca consenso invalidare localmente prima, revocare grant e registrazione lato backend quando raggiungibili. L'app deve conservare il grant in storage protetto, rinnovarlo con nuova prova e rispettare scadenza sessione. Le build contract 1 non sono compatibili.

Errori: 401 grant_required/app_not_verified/invalid_proof; 404 grant_unknown; 409 challenge_pending; 410 grant_revoked (revoca certa); 413 request_too_large; 415/422 invalid_request (422 anche challenge_unavailable definitivo); 429 rate_limited/coalesced, Retry-After 60; 503 provider_unavailable/attestation_unavailable/challenge_unavailable/delivery_unknown/registry_unavailable/unavailable. Nessun retry cieco di delivery o challenge. Non interpretare 202 come consegna al telefono. Un 404 generico non dimostra token FCM revocato; solo UNREGISTERED tipizzato dal provider revoca il grant. Il client può riassociare dopo scadenza o revoca con consenso e nuova prova.

## Limiti, sicurezza e ripristino

SQLite WAL con transazioni BEGIN IMMEDIATE; grant/nonce hash, token cifrati con Fernet, digest token/peer HMAC, pulizia periodica scadenze. Limiti iniziali: 10.000 grant attivi, 1.000 challenge pendenti, 3 challenge per token/15 min, 8 grant/token/giorno, 15 s tra tentativi consegna, 4/min e 240/giorno per token, 120/min e 20.000/giorno FCM globali comprese challenge. Il rate limit HTTP è 3.000/min e 200.000/giorno; enrollment 60/min e 5.000/giorno con 30/min per peer. Finestre fisse: possibili burst ai confini; proxy e cap concorrenza sono necessari. Una consegna già in volo può arrivare dopo la revoca, ma il binding locale invalidato impedisce la visualizzazione. Chi ottiene un grant può inviare solo il segnale generico al dispositivo associato, entro le quote; non può inviare ad altri dispositivi o contenuti arbitrari. Proteggere il grant come segreto.

Registro transitorio, non ripristinare grant, challenge o budget da copie stale. In recovery usare nuovo volume vuoto (senza cancellare quello precedente), nuova associazione app, revoca delle credenziali Google se compromesse. Il fingerprint impedisce riuso involontario volume con altra chiave/progetto/app; cambio chiave richiede un nuovo registro. Le scritture database sono cifrate a livello applicativo per token; non è cifratura completa del filesystem. Rate limit antiabuso, monitoraggio disco/CPU/errori e log aggregati senza dati personali. Non considerare App Check una garanzia assoluta contro un client compromesso. La release resta candidata finché dipendenze/immagine esatte, CVE/segreti, test App Check e FCM reali (incluso UNREGISTERED), registrazione/rinnovo/logout, concorrenza, Doze, rete instabile, rotazione credenziali e rollback non superano QA.


### Compatibilità build candidata

CI 46164177813: 18 test gateway superati; build Alpine bloccata dalla mancanza di wheel musllinux per google-crc32c, dipendenza transitiva del Firebase Admin SDK. Il solo gateway passa a Python 3.13.18/Debian trixie slim, base ufficiale fissata per digest, con vincoli transitivi ricavati dal resolver CI riuscito e installazione solo wheel. Le immagini del backend/worker/web/DB restano invariate. Build e scansione del nuovo commit ancora da verificare. Fonte base: https://hub.docker.com/_/python/tags?name=3.13-slim-trixie .

La CI 46164390897 ha evidenziato il vincolo incompatibile typing-inspection 0.4.2: Pydantic 2.14.4 richiede >=0.4.4. Corretto a 0.4.5, già vincolato dal backend. Nessun downgrade o disattivazione del controllo pip.

### Remediation packaging gateway — candidata privata

La CI del ramo di integrazione 46191006039 ha superato backend, frontend, rclone e documentazione; il report raw del gateway Debian ha rilevato 53 HIGH e 13 UNKNOWN nelle dipendenze di sistema. Si sperimenta nuovamente la base Python 3.13 Alpine fissata per digest, senza cambiare Firebase Admin SDK, API, grant, quote o schema. La sola dipendenza google-crc32c 1.9.0, priva di wheel musllinux, viene compilata dal sdist ufficiale PyPI con SHA256 verificato in uno stage separato, collegato alla libreria Alpine crc32c 1.1.2-r3. Nessun fallback a sdist generico: il resto rimane wheel-only e con gli stessi vincoli. QA e runtime condividono le dipendenze; CI verifica checksum della wheel, CRC32C nativo con vettore noto, import SDK/gRPC, UID, assenza di toolchain e installer, versioni SSL/SQLite, regressioni Alpine e scansioni/SBOM raw. Non sono ancora verificati build Alpine effettiva, remediation delle librerie crittografiche, recapito Firebase reale, digest registro o pubblicazione. Le flag di readiness restano false. Fonti: https://pypi.org/project/google-crc32c/1.9.0/ e https://uk.alpinelinux.org/v3.24/community/x86_64/ .

CI 46192003013: la wheel nativa google-crc32c 1.9.0 per CPython 3.13 AMD64 è stata costruita correttamente. Il successivo pip check si è interrotto per FileNotFoundError dopo la rimozione della directory di lavoro corrente. Tornare in /app prima di eliminare la wheelhouse; aggiunta regressione statica, nessuna modifica alle dipendenze o ai gate. Nuova build e scansioni ancora da verificare.
