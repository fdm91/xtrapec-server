# Hardening e collaudo di sicurezza — beta.29

**Candidata QA. Non effettuare deploy.** Build, test e scansioni isolati; nessuna pubblicazione. Schema `023_backups` invariato.

## Installazione e hardening

- Mantenere PostgreSQL 17, volumi DB/EML/backup, rete proxy, identità UID 10001 e APP_ENCRYPTION_KEY esistenti. Non applicare automaticamente i Compose di esempio allo stack Portainer reale.
- API, worker e migrate: `cap_drop: [ALL]`, `security_opt: ["no-new-privileges:true"]`. Web mantiene modello Nginx upstream con no-new-privileges; PostgreSQL conserva entrypoint originale. Non usare privileged, host networking, socket Docker, bind dell'intero host o porte DB/API pubbliche. Root filesystem in sola lettura da valutare separatamente con spazio temporaneo adeguato ai grandi allegati e restore; non è imposto in beta29.
- API tramite `uvicorn app.main:application --host 0.0.0.0 --port 8000 --no-proxy-headers --no-access-log`. L'oggetto FastAPI `app` resta accessibile agli strumenti. Risposte private, errori e stream no-store/nosniff; non sostituisce TLS. Terminare HTTPS sul reverse proxy e mantenere COOKIE_SECURE=true, catena proxy esplicitamente attendibile, HSTS solo dopo verifica dell'HTTPS per il dominio.
- Log HTTP Nginx con soli metadati; gli errori e i log di terze parti possono comunque contenere dati sensibili. Non inviare segreti al SIEM. Conservare audit applicativo, log infrastrutturali protetti, NTP e retention stabilita dall'organizzazione. Non usare query SQL con dati interpolati; hide_parameters riduce, non elimina ogni possibile esposizione.
- Credenziali bootstrap solo per primo avvio; rimuoverle dopo la creazione del primo admin. Montare i segreti in sola lettura ove previsto. Backup cifrati, chiave di recupero e chiave applicativa separate, copie offline, filesystem cifrato a riposo e accesso ristretto.

## Collaudo isolato

Dalla directory sorgenti `XtraPEC_v0.3.0-beta.29`: `sha256sum -c SOURCE_SHA256SUMS.txt && QA_LOW_MEMORY=1 bash scripts/check_candidate_030b29.sh`. Runner sequenziale, nessun volume live o porta pubblicata. Profilo 2 GB: build 1024 MiB, suite/scanner 768 MiB, smoke PostgreSQL 384+512 MiB; limiti non sostituiscono il monitoraggio della RAM/swap. Non eseguire full load sulla VPS. `QA_GOSU_REBUILD=0` salta soltanto la ricompilazione opzionale del modulo gosu; `QA_PG_SMOKE=0` lascia smoke pending e blocca accettazione. Evidenze `qa-beta29-*.zip`, exit 3 se test/gate non superati, exit 2 se build/preflight bloccati. Anche exit 0 richiede valutazione manuale.

Le immagini PostgreSQL candidate hanno tag QA locale, non un tag da pubblicare o usare nel database in esercizio. Non sostituire gosu manualmente nei container esistenti. Nessuna esclusione globale per CVE senza fix.

## Continuità operativa e ripristino

1. Concordare finestra di manutenzione, RPO e RTO con il responsabile dei dati. Proposta per piccolo ufficio: RPO <=24 ore e RTO <=4 ore, obiettivi da verificare e non garanzie; per requisiti inferiori prevedere backup più frequenti/PITR e replica/storage idonei.
2. Registrare versione/digest immagini, volumi fisici, schema, configurazione, identità del database, chiavi custodite separatamente, piani backup, trust bundle e mount. Non inserire segreti in evidenze.
3. Sospendere scritture API e invii; fermare worker dopo aver gestito gli invii in corso. Acquisire snapshot coerente PostgreSQL + EML, backup nativo e logical archive autenticato, verificare hash e copia indipendente. Non ripristinare sopra produzione.
4. Ripristinare su clone isolato con identità/volume distinti, rete senza egress verso i provider, chiavi autorizzate. Validare schema, conteggi, cursori, ACL, sessioni/token, hash EML e allegati, audit, modalità senza invii; misurare tempo e volume dati. Lo smoke precedente prova solo un piccolo clone, non 500.000 PEC ripristinate.
5. Prima di cutover: definire freeze e punto di ritorno, riconciliare lo stato provider e gli invii incerti senza replay; conferma esplicita responsabile. In caso di fallimento fermare nuova istanza, ripristinare immagini/config e snapshot coerente secondo il punto approvato. Non fare downgrade automatici Alembic, down -v, prune, reset UID, cambio Fernet o reinvio di massa.
6. Ripristinare una sola replica combined, verificare health, ACL, sync e log; inviare una sola PEC di prova autorizzata solo dopo riconciliazione. Registrare esito, RPO/RTO misurati, incidenti e azioni correttive. Ripetere drill periodico anche su storage remoto reale.

## Supporto NIS2 e GDPR (non certificazione)

Riferimenti: [Direttiva UE 2022/2555 art. 21](https://eur-lex.europa.eu/legal-content/IT/TXT/?uri=CELEX%3A32022L2555), [Regolamento UE 2016/679 art. 32](https://eur-lex.europa.eu/eli/reg/2016/679/oj). In Italia verificare applicabilità D.Lgs. 138/2024, prescrizioni ACN aggiornate e obblighi specifici del titolare. XtraPEC fornisce controlli tecnici, non una certificazione. L'organizzazione resta responsabile di valutazione rischio, gestione incidenti, notifiche, formazione, fornitori, conservazione e procedure.

| Area | Controlli XtraPEC | Evidenza e attività organizzative pendenti |
|---|---|---|
| Accessi e MFA | ruoli/ACL, token limitati, MFA/passkey, revoca | collaudo ruoli/LDAP, revisione accessi periodica, onboarding/offboarding |
| Confidenzialità | cifratura segreti, TLS da configurare, no-store | cifratura volumi/backup, chiavi, DPA, minimizzazione e retention |
| Audit e incidenti | audit, checkpoint, syslog, monitoraggio | SIEM reale, log indipendenti, responsabilità e piano incident response |
| Continuità | backup e restore isolato, lock/anti-replay | drill completo, RPO/RTO, offsite, PITR se necessario, test periodici |
| Supply chain | lockfile, SBOM, scan, release gate | bonifica CVE, review puntuale, CI/CD e processo segnalazioni |
| Efficacia | suite sintetica e smoke PG | E2E reali, assessment indipendente, riesame periodico e formazione |

## Roadmap

Beta.30: PostgreSQL esterno, modale versione autenticata con verifica Docker Hub, monitoraggio spazio host >80%/>90%. RC1: build/test/security gate, collaudo manuale e approvazione, tag GitHub `v0.3.0-rc.1` pre-release e Docker Hub `0.3.0-rc.1` + `latest`, digest verificati; `stable` separato. Nessuna pubblicazione da beta29.
