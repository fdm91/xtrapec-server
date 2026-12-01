# Risoluzione problemi

## Prima di modificare qualcosa

Isola il sintomo: DNS/TLS, web, API, migrator, DB, worker, provider, permessi. Raccogli ora, versione, ID container, codice HTTP e log circoscritti senza segreti. Non riavviare tutto lo stack o NPM per un singolo errore. Se è un upgrade, non cambiare DB/chiave e non ritentare migrazioni fallite senza diagnosi.

| Sintomo | Primo controllo | Azione prudente |
|---|---|---|
| 502 proxy | DNS alias, rete, web/API healthy | Verifica upstream e log, non modificare tutti i vhost |
| 401/403 | Account, MFA, ruolo, casella, sessione | Verifica policy e ACL; niente bypass |
| 413/504 | Dimensione EML, timeout, spazio | Rivedi limiti per endpoint, non globalmente |
| Migrazione fallita | Log migrate, schema, DB TLS e spazio | Mantieni writer fermi; clone e rollback autorizzato |
| Sync ferma | Worker, IMAP, UIDVALIDITY, credenziali | Correggi provider/risorse; niente reset UID |
| PEC incerta | Log SMTP, ricevute e riconciliazione | Non reinviare senza esito verificato |
| Passkey non disponibile | Origin HTTPS, RP ID, browser/tempo | Usa recupero previsto, non indebolire MFA |
| Spazio esaurito | EML/DB/WAL/backup, filesystem | Sospendi attività e aumenta capacità; non prune |

Per nuova installazione CLI usa `docker compose ... ps -a` e `logs --tail 100 SERVIZIO` con nome progetto effettivo. In Portainer apri il container interessato e Logs; non esportare Inspect completo che può mostrare segreti. Dopo il fix verifica il solo servizio e poi la funzionalità utente, registra l'esito.


| Sintomo | Controllo non distruttivo | Azione |
|---|---|---|
| API unhealthy / migrazione fallita | `docker compose ps -a`, log migrator/API, schema, raggiungibilità DB | Non avviare worker, non cancellare volumi; risolvere causa, verificare clone |
| Database password errata | Confrontare presenza/config effettiva senza mostrare valori, test TCP autenticato | Il volume inizializzato mantiene password precedente; riallineare ruolo con DBA, non reinizializzare |
| IMAP fermo | Stato casella, TLS, quota, UIDVALIDITY, errore e dimensione PEC | Verificare provider, non saltare UID o messaggio oversize; controllare memoria |
| SMTP incerto / ricevuta assente | Coda, ricevute originali, log e destinatario | Riconciliare con gestore; no retry automatico |
| Passkey non funziona | HTTPS origin/RP ID, certificato, orario e browser | Usare fattore forte alternativo iscritto, non bypass MFA |
| LDAP non funziona | DNS/TCP/TLS/bind, BaseDN, filtri e mapping | Verifica con account di prova, non disattivare verifica certificati |
| PEC non visibile | Modalità, permessi effettivi, assegnazioni, preferenze e filtri | Correggere configurazione autorizzata, non elevare indiscriminatamente |
| Backup fallito | spazio, marker NAS, chiavi, worker, hash e stato | Correggere destinazione; prova restore isolata |
| Errore cifratura/EML | chiave originale, schema, readiness, integrità volume | Fermare operazioni, clone e verifica; no ricifratura cieca |
| Notifica assente | preferenze globali/figlie, sessione, browser, provider mail e worker | Testare canale di prova; non esporre contenuti PEC |

Raccogliere versione, schema, salute, timestamp e log minimizzati senza password, token, OTP, EML, dati personali o chiavi. Segnalare bug con riproduzione sintetica; distinguere produzione, laboratorio e demo.

## Triage da amministratore: dati prima dei tentativi

Su Docker Compose usa il nome reale del progetto, `docker compose ps -a` e log limitati del servizio pertinente; su Portainer filtra per stack e controlla health/ExitCode. Non acquisire `docker inspect` completo se può contenere segreti. Confronta endpoint web locale/HTTPS, schema del DB, ultimo heartbeat, code e spazio. Una diagnosi deve essere per livello: browser, reverse proxy, web/API, DB, worker, provider. Non riavviare tutti i container per un errore di login o un upstream non risolvibile.

| Evidenza | Prossima verifica |
|---|---|
| Proxy 502, web healthy | Alias/porta e rete dal proxy, risoluzione DNS, log vhost |
| API unhealthy / migrate exit != 0 | Log migrazione, DB target, credenziali/CA in locale, schema e mapping volumi |
| Sync offline | Ultimo check, errori consecutivi, DNS/TLS/IMAP e account provider |
| Worker stale e coda pending | Heartbeat, stato job, carico/RAM/spazio, coordinatore previsto |
| PEC leggibile ma download fallisce | ACL download, file EML, hash/chiave e volume, limite richiesta |
| SMTP unknown | Freeze del nuovo tentativo, ricerca EML/receipt/provider; nessuna reiniezione pending |
| Backup ready non ripristinabile | Chiave, formato, hash, schema e target isolato; non cancellare la copia |

Correggi la causa più circoscritta e verifica il risultato su un caso test. Se il problema coinvolge dati o esiti di invio, privilegia preservazione e riconciliazione. Registra versione, orario, errore, comando effettuato e risultato, senza valori sensibili. Per problemi lato utente usa [assistenza](operator-support.md).

## Regole storiche e rifiuti

| Sintomo | Controllo |
|---|---|
| Anteprima a zero risultati | Deve completarsi senza conferma; verificare stato worker se resta in corso. |
| Report assente | Job non confermato, non terminale, legacy senza esiti, scaduto o accesso non autorizzato. |
| Rifiuto non disponibile | Verificare unica assegnazione, diritto lettura, modalità, stato Da gestire e lease; una risposta conclusa da sola non blocca. |
| Badge assente dopo rifiuto | Verificare grant gestione, riassegnazione, stato operativo, retention e storia determinabile. |

Non alterare direttamente assegnazioni, job o audit in PostgreSQL; usare le azioni autorizzate e consultare [report](rule-executions.md) e [rifiuto](assignment-rejection.md).

Con il nuovo Web verificare alias e porta interna 8080 e modalità dei file; un 502 non giustifica l'avvio root. Se PGDATA non è accessibile, fermare il piano e verificare UID/GID sul clone, non fare chown a caldo.

## Passkey Android

L'associazione nativa è facoltativa e vuota per default. Prima di abilitarla o disabilitarla verificare i fattori alternativi consentiti, il certificato APK effettivo e DAL HTTPS. Non cambiare RP ID, non cancellare passkey e non disabilitare TLS/MFA per risolvere un errore. Vedere [Mobile](mobile.md) per parametri, verifica e rollback.

### Avvio e cifratura archivio PEC — schema 037

La versione 0.8.3 richiede lo schema PostgreSQL `037_mobile_push` per l'avvio. Il controllo dell'archivio riconosce questa revisione, mantenendo la verifica autenticata del marker e il rifiuto di archivi non verificati, schema obsoleto o sconosciuto. La conversione offline `python -m app.cli.encrypt_pec_archive` riconosce anche la revisione 037, oltre alle revisioni cifrate precedenti esplicitamente supportate. Non modificare manualmente `alembic_version`, non creare o cancellare il marker e non aggirare i controlli. Se serve la conversione, prima verificare un backup coerente, fermare tutti i writer, eseguire il dry-run e solo dopo la procedura documentata con conferma del backup. Verificare migrazione, avvio, healthcheck, integrità e rollback su clone prima della produzione.
