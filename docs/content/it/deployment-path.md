# Scelta infrastruttura e prima installazione

Destinatario: sistemista con accesso amministrativo al Docker Engine e autorizzazione a creare un nuovo stack. Non applicare i template di nuova installazione sopra uno stack esistente.

## Seleziona l'infrastruttura

I quattro percorsi coprono tre configurazioni tipiche: server singolo con proxy sull'host, Docker Standalone con Nginx Proxy Manager, database PostgreSQL dedicato esterno. La selezione mostra esclusivamente file e istruzioni della versione corrente; non genera segreti e non modifica il server.

[**A — CLI, DB integrato, proxy sull'host**](installation.md) · [**B — Portainer/NPM, DB integrato**](portainer.md) · [**C — CLI, DB esterno**](external-db.md) · [**D — Portainer/NPM, DB esterno**](portainer.md)

## A. Linux singolo, Docker Compose e Nginx sull'host

1. Verifica [requisiti](requirements.md), Docker Compose v2, DNS, orario e spazio volume. Riserva una directory e un progetto nuovi. Prepara il file [compose.integrated.yaml](../downloads/compose.integrated.yaml) e [env.cli.integrated.txt](../downloads/env.cli.integrated.txt). La porta host è limitata a 127.0.0.1:8088.
2. Prepara immagini esatte e segreti secondo [variabili](configuration.md) e [tag](release-channels.md). Mantieni `.env` mode 0600. Non procedere se un'immagine manca o non coincide col manifest.
3. Segui la [procedura CLI](installation.md): validazione, avvio DB/migrator/API/web senza worker; proxy host verso 127.0.0.1:8088. Configura HTTPS, MFA e prima casella. Avvia worker dopo smoke. Questa topologia non funziona indicando 127.0.0.1 a NPM in un altro container.

## B. Docker Standalone e Portainer con NPM

1. Verifica endpoint Portainer = Docker Standalone, stesso Engine di NPM. Riserva rete bridge dedicata al solo ingresso web e alias univoco; verifica collisioni, membership e default route prima di collegare NPM. Non riusare reti di DB/API.
2. In Portainer → Stacks → Add stack, nome nuovo; Web editor o Upload. Usa [YAML preflight integrato](../downloads/portainer.integrated.preflight.yaml). Aggiungi env in Advanced mode, mantieni mapping di volumi e nome stack. Non attivare re-pull forzato.
3. Controlla migrator exit 0, DB/API healthy, assenza worker; crea nuovo vhost NPM verso alias web:8080, TLS, ACL privata. Esegui wizard e configurazione. Sostituisci solo con [YAML sync integrato](../downloads/portainer.integrated.sync.yaml) dopo confronto; non cambiare altri valori. Segui [Portainer](portainer.md).

## C e D. PostgreSQL esterno gestito dal DBA

1. Prepara PostgreSQL 17 dedicato, ruolo non elevato con proprietà schema, TLS verify-full e allowlist firewall. Non usare database condiviso o replica read-only. Segui [database esterno](external-db.md), crea file password e CA sul Docker host leggibili dal runtime.
2. Compila le variabili `EXTERNAL_POSTGRES_*`, elimina `POSTGRES_PASSWORD` dal file per evitare confusione; non usare `DATABASE_URL`. Nessun servizio db nel Compose esterno. Mantieni mount EML e backup locali. CLI usa [compose.external.yaml](../downloads/compose.external.yaml) e proxy host; Portainer usa [preflight](../downloads/portainer.external.preflight.yaml) e [sync](../downloads/portainer.external.sync.yaml) con rete ingresso dedicata. Non sovrapporre i Compose.
3. Verifica connessione dal percorso rete reale, ruolo, schema, TLS, migrazione e health; conserva backup PostgreSQL coordinato con EML. Prima di abilitare worker verifica raggiungibilità e autorizzazioni su casella di prova.

## Selezione modalità applicativa (indipendente dal database)

Personal/Privato: owner locale, ciascun utente associato a una casella libera, niente directory/gruppi/campagne aziendali. Enterprise/Aziendale: utenti locali/LDAP, grant, gruppi, accesso controllato e workflow. La scelta iniziale è permanente nel database. Non esporre una modalità attraverso il nome dello stack: è decisa nel wizard. Eseguire [primo accesso](first-access.md), [sequenza admin](admin-sequence.md) e [collaudo](production-checklist.md) prima del traffico reale.

## Decidere prima di creare lo stack

- Host unico nuovo, accesso SSH e proxy sullo stesso host: scegli Compose con DB integrato. Mantieni la porta web su loopback; il proxy pubblico non deve inoltrare direttamente a PostgreSQL/API.
- Docker Standalone già amministrato da Portainer, NPM sullo stesso Engine: scegli YAML Portainer. Predisponi una rete ingress dedicata e un alias univoco; collega solo web e proxy a tale rete. Verifica che il proxy mantenga route e upstream preesistenti prima di qualsiasi ricreazione.
- PostgreSQL gestito da un DBA: scegli variante esterna, definisci host TLS con nome corrispondente al certificato, database e ruolo dedicati, file password/CA leggibili dai container previsti e regole di rete. Nessun servizio DB integrato deve essere avviato in parallelo.

Annota progetto, dominio, percorso file, nome volumi, immagini approvate, chiave da custodire, DB mode e ruolo owner. I template descrivono una **nuova installazione**, non un upgrade. Se esiste già uno stack, confronta i suoi volumi/configurazione con [aggiornamento](upgrade.md); non importare il template sopra quello esistente.
