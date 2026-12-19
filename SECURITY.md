> **0.4.0-rc.4:** unchanged schema and no new dependencies; historical EML without a reference digest may be used for replies only by already full-send authorized users, with explicit warning, and never by reply-only users. Existing hashes and ACLs remain mandatory. No security gate approval. / Le PEC storiche senza hash sono rispondibili soltanto con invio completo e avviso, mai in sola risposta; hash presenti e ACL restano obbligatori. [IT/EN acceptance](docs/RELEASE_NOTES_0.4.0-rc.4.md).

> The 1.1.0 branch is an unpublished candidate. Optional Android relay configuration remains disabled by default; recognition of PEC transport does not establish provider authenticity. The 1.0.0 security/support statements below apply to the currently published release.


# Security policy / Politica di sicurezza

## Reporting a vulnerability

xtraPEC handles sensitive certified email. The official public repository is [github.com/fdm91/xtrapec-server](https://github.com/fdm91/xtrapec-server). Use **Security > Advisories > Report a vulnerability** if the private reporting form is available. If it is unavailable, request a private reporting channel from the maintainer using a public issue containing only a generic request for contact, without disclosing any vulnerability or affected installation. Do not post exploit details, credentials, production logs, PEC messages or backups in a public issue.

Include the affected version or commit, deployment topology, affected component, sanitized reproduction with synthetic data, impact, and proposed mitigation if known. Never test against an installation without its owner's permission. Share only the minimum necessary information. The maintainer aims to acknowledge reports within 7 calendar days and coordinate disclosure and remediation according to severity and available resources; these are targets, not a commercial SLA. Do not publish a working exploit before a coordinated fix or agreed disclosure date. A public advisory will identify affected versions, mitigation, and a fixed version when available.

## Supported versions

| Channel | Security support |
| --- | --- |
| Latest stable (1.0.0) | Maintained release |
| Current RC | Candidate fixes; not a production support promise |
| Alpha/beta | Development previews; upgrade to the latest tested build; no production guarantee |
| Older unsupported releases | Upgrade; no guaranteed backports |

The first stable release, [1.0.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0), was published on 2026-12-15. The 1.1.0 development branch is not a supported stable release.

## Scope and deployment

In scope: API authentication/authorization, CSRF/session/MFA/passkey handling, mailbox isolation, MIME and attachments, workers, backups/restore, admin integrations, audit and logging, frontend build and distributed images. Findings involving dependencies should identify their affected package/version and deployment applicability. The project is not a certification of NIS2, ISO 27001 or legal PEC preservation. See the bilingual security and installation guides. Use HTTPS, restrict network access, keep one combined worker unless experimental modes are tested, preserve encryption keys separately, and validate restoration in an isolated clone. Never expose the Vite development server to the Internet.

## Italiano — segnalazione delle vulnerabilità

xtraPEC gestisce comunicazioni certificate sensibili. Il repository pubblico ufficiale è [github.com/fdm91/xtrapec-server](https://github.com/fdm91/xtrapec-server). Usa **Security > Advisories > Report a vulnerability** se il modulo privato è disponibile. In caso contrario, richiedi al manutentore un canale privato tramite una issue pubblica contenente esclusivamente una generica richiesta di contatto, senza dettagli della vulnerabilità o dell'installazione interessata.

Non pubblicare dettagli tecnici sensibili, password, token, log di produzione, PEC o backup. Indicare versione o commit, architettura, componente interessato, riproduzione con dati sintetici, impatto e possibile mitigazione. Non effettuare test su installazioni senza autorizzazione del titolare. L'obiettivo di presa in carico è entro sette giorni di calendario, senza SLA commerciale. Correzione e divulgazione saranno coordinate in base alla gravità e alle risorse disponibili.

Le versioni alpha, beta e RC sono anteprime, non garantiscono supporto in produzione. La stable mantenuta è la [1.0.0](https://github.com/fdm91/xtrapec-server/releases/tag/v1.0.0), pubblicata il 15/12/2026. Il ramo di sviluppo 1.1.0 non è una release stable supportata. Il perimetro include autenticazione, autorizzazioni, PEC/MIME, worker, backup, integrazioni, audit e supply chain. Applicare TLS, isolamento, aggiornamenti, protezione delle chiavi e ripristino isolato. XtraPEC non certifica l'organizzazione né sostituisce la conservazione digitale a norma.

## Beta.30 release gate

Candidate remains blocked pending actual image scans and manual approval. Historical review retained privately. Candidata bloccata fino a nuove scansioni e approvazione esplicita. No automatic exceptions or publication.

## RC2 security release gate / Gate sicurezza RC2

The raw scanner reports remain immutable. Only demonstrated, individually reviewed non-applicability bound to exact source, image and scan evidence can satisfy an otherwise blocking finding; applicable, uncertain, stale or incomplete evidence blocks publication. Known required fixes cannot be overridden, including the CMS/CRL issue when reported. A tool result is not an independent security opinion or guarantee. See the official release status; historical review retained privately. / Report originali intatti, valutazione di non applicabilità motivata per singolo finding e digest, nessun bypass per rischi applicabili o ignoti, evidenze scadute o mancanti. Verificare anche le correzioni upstream e la sicurezza effettiva del percorso PEC. Nessuna pubblicazione senza approvazione esplicita.

## 0.4.0-rc.3 / Impersonificazione amministrativa

IT: sola consultazione, nuova prova admin, ACL effettive, contesto vincolato, niente token target, audit reale e scadenza fail-closed. [Dettagli](docs/content/impersonificazione-040rc3.md). Nessuna nuova attestazione di sicurezza; gate bloccato.

EN: read-only inspection, fresh administrator factor, effective ACL, bound context, no target token, real actor audit and fail-closed expiry. [Details](docs/content/en/impersonation-040rc3.md). No new security attestation; release blocked.


RC5: la modalità privata non protegge dall’owner amministrativo o da chi controlla server e backup. I vincoli applicativi/API non sostituiscono hardening e test PG/SPA. / Private mode does not protect against the owner or server/backup administrators. The release security gate remains blocked.

## RC6 development recovery
See [IT](docs/content/recupero-account-040rc6.md) / [EN](docs/content/en/account-recovery-040rc6.md). Recovery codes are one-use, short-lived and encrypted in temporary delivery outbox; no MFA removal during password recovery, no admin email-only MFA reset, require current password/live LDAP for self-service MFA recovery. Public gate stays blocked pending PostgreSQL concurrency, actual delivery, HTTP/browser and independent security review.


## 0.8.1 rule execution / Esecuzione regole

Reports use current owner/curator ACL and terminal confirmed records only, no PEC contents or formulas, audited downloads and seven-day job expiry. Narrow own-assignment rejection does not grant workflow-wide write access. / Report limitati ad autore autorizzato e job terminali confermati, senza contenuti PEC o formule, download tracciati e scadenza sette giorni. Il rifiuto della propria assegnazione non conferisce permessi generali.


## 0.8.2

Il nuovo campo del rifiuto è riservato ai gestori della casella controllata; motivo da audit cifrato, nessun duplicato persistente, risposta API no-store. / New rejection field is limited to controlled-mailbox curators; reason from encrypted audit, no duplicate persistence, API no-store.


## 0.8.2 REV2

Una PEC ancora Da gestire può essere rifiutata anche se presenta il badge Risposta. Il rifiuto non annulla né modifica le risposte già inviate, la data della risposta o i messaggi archiviati. Restano esclusi invii/risposte in corso, PEC gestite o spam, ricevute tecniche, inviate, caselle non controllate, assegnazioni indipendenti multiple e utenti non autorizzati.

A still-unmanaged PEC can be rejected even when it has the Reply badge. Rejection never cancels or alters previously sent replies, their timestamp or archived messages. Active reply/send leases, managed or spam messages, technical receipts, outbound messages, non-controlled mailboxes, multiple independent assignments and unauthorized users remain excluded.

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.


## 0.8.3 Android push / notifiche Android
IT: nessuna chiave Firebase di invio nel container pubblico o nei build args, grant limitato a singolo device/sessione, cifrato e revocabile; solo gateway del manutentore conserva credenziali FCM. Verifica ACL/MFA al claim e prima dell'I/O, nessun payload PEC, backup senza grant/code, nessuna pubblicazione finché gateway e app non superano i test di attestation/possesso, abuse e revoca. EN: no Firebase sender key in distributed images/build args; revocable encrypted single-device/session grant; maintainer-only gateway credentials. ACL/MFA recheck before I/O, no PEC payload, exclude grants/jobs from backups, no publication until real gateway/app attestation, possession, abuse and revocation tests pass.


## Push gateway 0.1.0 candidate

IT: Firebase App Check verificato e consumato, allowlist App ID esatto, challenge FCM monouso, grant per token/binding e rate limit persistenti; OAuth e chiave cifratura montati solo a runtime del servizio centrale. Nessun log di grant, nonce, token o provider body; attivazione reale bloccata fino a QA. EN: consumed App Check, exact app-ID allowlist, one-time FCM challenge, per-token/binding grant and durable rate limits; runtime-only operator secrets, no credential/provider-body logs; real activation blocked pending QA.

## Integrazione dipendenze 0.8.3 — candidata privata

Ripristinata la recipe completa rclone verificata sulla 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, lock del sorgente e controllo govulncheck) e Pydantic Settings 2.14.2 con hash della wheel. La compatibilità deve essere verificata sul commit esatto 0.8.3. Non cambia la migrazione 037 né il contratto push 2. Il laboratorio OpenSSL non equivale a pacchetti runtime approvati: rimangono il blocco esplicito della build candidata, la qualificazione delle librerie e la review del gateway. Nessun digest GHCR, release o deploy attestato. Usare esclusivamente un manifest verificato e le procedure di backup/restore prima di aggiornare.


## Dependency integration 0.8.3 — private candidate

Restore the full rclone recipe tested on 0.8.2 (Go 1.27.4, OpenTelemetry 1.47.0, source lock and govulncheck) and Pydantic Settings 2.14.2 with verified wheel hash. Compatibility must be checked on the exact 0.8.3 commit. Migration 037 and push contract 2 are unchanged. The OpenSSL source experiment is not an approved runtime package: the candidate-build hold, library qualification and gateway review remain mandatory. No GHCR digest, release or deployment is attested. Use only a verified manifest and the documented backup/restore procedures before upgrading.

### Remediation packaging gateway — candidata privata

La CI del ramo di integrazione 46191006039 ha superato backend, frontend, rclone e documentazione; il report raw del gateway Debian ha rilevato 53 HIGH e 13 UNKNOWN nelle dipendenze di sistema. Si sperimenta nuovamente la base Python 3.13 Alpine fissata per digest, senza cambiare Firebase Admin SDK, API, grant, quote o schema. La sola dipendenza google-crc32c 1.9.0, priva di wheel musllinux, viene compilata dal sdist ufficiale PyPI con SHA256 verificato in uno stage separato, collegato alla libreria Alpine crc32c 1.1.2-r3. Nessun fallback a sdist generico: il resto rimane wheel-only e con gli stessi vincoli. QA e runtime condividono le dipendenze; CI verifica checksum della wheel, CRC32C nativo con vettore noto, import SDK/gRPC, UID, assenza di toolchain e installer, versioni SSL/SQLite, regressioni Alpine e scansioni/SBOM raw. Non sono ancora verificati build Alpine effettiva, remediation delle librerie crittografiche, recapito Firebase reale, digest registro o pubblicazione. Le flag di readiness restano false. Fonti: https://pypi.org/project/google-crc32c/1.9.0/ e https://uk.alpinelinux.org/v3.24/community/x86_64/ .


### Gateway packaging remediation — private candidate

Integration CI 46191006039 passed backend, frontend, rclone and documentation; the raw Debian gateway report contained 53 HIGH and 13 UNKNOWN system dependency findings. Re-evaluate the exact digest-pinned Python 3.13 Alpine base without changing Firebase Admin SDK, APIs, grants, quotas or schema. Build only google-crc32c 1.9.0, which has no musllinux wheel, from its hash-pinned official PyPI sdist in a separate stage linked to Alpine crc32c 1.1.2-r3. No general source fallback: remaining installs are wheel-only with the existing constraints. QA and runtime share dependencies; CI records the wheel checksum, checks native CRC32C against a known vector, SDK/gRPC imports, UID, absence of toolchain/installers, SSL/SQLite versions, Alpine regressions and unfiltered scans/SBOM. Actual Alpine build, cryptographic library remediation, live Firebase delivery, registry digests and publication remain unverified. Readiness flags stay false. Sources: https://pypi.org/project/google-crc32c/1.9.0/ and https://uk.alpinelinux.org/v3.24/community/x86_64/ .

## Dipendenze native 0.8.3 — candidata privata

L'API Linux AMD64 passa a psycopg C 3.3.2, compilato esclusivamente dal sdist ufficiale con SHA256 verificato, setuptools 80.3.1 e wheel 0.46.3 in stage separato. libpq/libpq-dev Alpine 18.7-r0 sono fissati; runtime e QA condividono le dipendenze, PSYCOPG_IMPL=c e controllo versione build/runtime, nessuna wheel psycopg-binary o toolchain nel runtime. Il client libpq 18.7 non modifica il server PostgreSQL 17 o lo schema 037. Il laboratorio ha superato TLS verify-full, rifiuto CA/hostname errati, migrazione e regressioni; la CI integrata ripete questi controlli sulle immagini effettive e registra hash, linkage e scansioni raw. Per sviluppo locale servono compilatore e header libpq; gli utenti delle immagini approvate non devono installarli. Il gateway fissa la wheel musllinux gRPC 1.85.4 e l'hash del modulo cygrpc già verificati; i marker BoringSSL e TLS del laboratorio non attestano il commit sorgente della wheel. Nessuna modifica GUI, stringhe IT/EN, API, permessi, dati, configurazione o formato backup. Non modificare stack live; mantenere backup coerente e restore verificato, usare soltanto digest approvati. In caso di failure non promuovere la candidata. Remediation OpenSSL di sistema/cryptography, review advisories, QA/DR, test provider/FCM, documentazione HTTPS e approvazioni restano bloccanti. Nessuna nuova immagine qualificata o release attestata prima della CI esatta.


## Native dependencies 0.8.3 — private candidate

The Linux AMD64 API moves to psycopg C 3.3.2, built only from the official SHA256-verified sdist with setuptools 80.3.1 and wheel 0.46.3 in a separate stage. Alpine libpq/libpq-dev 18.7-r0 are pinned; QA and runtime share dependencies, PSYCOPG_IMPL=c and matching build/runtime versions, no psycopg-binary wheel or compiler in the runtime. Client libpq 18.7 does not change PostgreSQL server major 17 or schema 037. The lab passed verify-full TLS, wrong CA/hostname rejection, migration and regression tests; integrated CI repeats them on actual images and records hashes, linkage and raw scans. Local source development requires a compiler and libpq headers; users of approved images do not install them. The gateway pins the verified gRPC 1.85.4 musllinux wheel and cygrpc native hash; lab BoringSSL markers and TLS do not attest the wheel's source commit. No UI, IT/EN strings, API, permissions, data, configuration or backup format change. Do not change live stacks; retain coherent backup and verified restore, use only approved digests. On failure do not promote the candidate. System/cryptography OpenSSL remediation, advisory review, QA/DR, provider/FCM tests, HTTPS docs and approvals remain blocking. No newly qualified image or release is claimed before exact CI.

## Gate candidata 0.8.3: identità e copertura delle scansioni

Il gate privato richiede report raw e SBOM CycloneDX di API, Web, PostgreSQL e gateway centrale della stessa candidata. Verifica SHA256 dei byte della configurazione nell'archivio Docker, tag locale, piattaforma linux/amd64, revisione/versione OCI e DiffID contro report e SBOM; ricontrolla le identità dopo l'archiviazione. Non sono digest di registry né una verifica indipendente dei byte dei layer. Blocca HIGH, CRITICAL, UNKNOWN, finding senza severità valida, segreti, report mancanti/malformati, SBOM non corrispondenti e gli advisory obbligatori CMS/CRL e Go anche a severità inferiore. Il gateway ha target QA/runtime con layer comuni, 18 test sintetici, import/CRC32C/App Check e assenza credenziali; archivio separato e solo privato, mai asset cliente. Il gate non attesta recapito FCM, restore, QA completa, provenienza/firma registry o review indipendente. Nessun parametro, schema, GUI, stringa IT/EN o configurazione di installazione cambia. Il blocco esplicito OpenSSL resta attivo prima di ogni build candidata; i test del validatore non autorizzano il rilascio. Se manca un controllo, correggere e ripetere sul commit esatto senza escludere finding. Nessun deploy o rollback richiesto per questi soli strumenti CI.


## Candidate 0.8.3 gate: identity and scan coverage

The private gate requires raw reports and CycloneDX SBOMs for API, Web, PostgreSQL and the central gateway from the same candidate. It checks the SHA256 of configuration bytes in Docker archives, local tag, linux/amd64 platform, OCI revision/version and DiffIDs against scans and SBOMs, then rechecks identities after archiving. These are not registry digests or independent verification of layer bytes. HIGH, CRITICAL, UNKNOWN, invalid severity, secrets, missing/malformed reports, mismatched SBOMs and mandatory CMS/CRL and Go advisories even at lower severity block the gate. The gateway uses common QA/runtime layers, 18 synthetic tests, import/CRC32C/App Check and credential absence checks; its separate archive is private only, never a customer asset. This does not attest FCM delivery, restore, full QA, registry provenance/signatures or independent review. No installation setting, schema, UI or IT/EN string changes. The explicit OpenSSL hold remains before any candidate build; validator tests do not authorize release. Correct failures and repeat on the exact commit without excluding findings. No deployment or rollback is required for these CI-only tools.

## Passkey Android — integrazione privata 0.8.3

Recuperata selettivamente l'associazione DAL e WebAuthn nativa dal laboratorio precedente, senza il trasporto FCM legacy. Due parametri ambiente opzionali, default vuoti; nessuna migrazione o nuova dipendenza, nessuna modifica GUI. Origin Android derivata solo dal certificato di firma configurato, HTTPS/RP esatti e cookie Secure; verifica firma, UV, challenge, CSRF, MFA e contatore invariate. Discovery pubblica no-store e 404 senza associazione; Nginx inoltra il percorso esatto. Push contract 2 invariato. Aggiunti test HTTP con ES256 e attestation sintetiche, casi negativi e policy entrambi i fattori; esito da CI esatta. Collaudo fisico, proxy HTTPS, review e tutti i gate di release restano obbligatori. Per disattivare svuotare i due parametri dopo aver verificato fattori alternativi; nessuna cancellazione automatica delle passkey.

## Android passkeys — private 0.8.3 integration

Selectively integrate DAL and native WebAuthn from the previous lab without legacy FCM transport. Two optional environment settings, empty defaults; no migration, dependency or GUI change. Android origin derived only from configured signing certificate, exact HTTPS/RP and Secure cookies; signature, UV, challenge, CSRF, MFA and counter checks unchanged. Public no-store discovery and 404 without association; Nginx forwards exact path. Push contract 2 unchanged. Added HTTP tests with synthetic ES256 and attestations, negative cases and both-factor policy; exact CI result pending. Physical device, HTTPS proxy, review and all release gates remain mandatory. To disable, clear both settings after verifying alternative factors; no automatic passkey deletion.


### Lock nativo API — preparazione privata 0.8.3

La ricetta AMD64 API usa la base Python fissata e la chiusura esatta di 31 APK firmati Alpine e quattro file Python per la compilazione di psycopg C 3.3.2. Acquisizione per URL, dimensione e SHA256 esatti, oppure riuso degli stessi byte da un archivio verificato; nessun aggiornamento APK dinamico, risoluzione alternativa o fallback. Stage builder (56 pacchetti) e runtime (33 pacchetti) separati, firma vendor e inventari completi verificati offline, compilazione wheel senza rete, libpq 18.7 e controllo versione build/runtime, timezone e CA della base invariati. Il normale build sorgente conserva rclone; la sola CI privata mirata riusa il binario esatto già qualificato e ne ripete smoke, QA API/PG TLS e scansioni raw/SBOM. Non è una qualificazione OpenSSL definitiva: il blocco della candidata e tutti i gate restano attivi. Nessun campo UI, stringa IT/EN, API, schema, configurazione o permesso cambia. Se un input ufficiale non è più disponibile, fermare la build e recuperare gli stessi byte verificati, senza cambiare versione o hash. Non distribuire questa build di test; usare solo immagini approvate e backup/rollback verificati.


### API native input lock — private 0.8.3 preparation

The AMD64 API recipe uses the pinned Python base and exact closure of 31 signed Alpine APKs and four Python build inputs for psycopg C 3.3.2. Acquire only exact URLs, byte sizes and SHA256 hashes or reuse identical bytes from the verified archive; no dynamic APK upgrade, alternate version resolution or fallback. Separate builder (56 packages) and runtime (33 packages) stages verify vendor signatures and complete inventories offline, build the wheel with networking disabled, retain libpq 18.7 build/runtime checks and pinned base timezone/CA packages. Normal source builds retain rclone source compilation; the focused private CI reuses the exact qualified binary and repeats smoke, API/PG TLS QA, raw scans and SBOM. This is not final OpenSSL qualification: the candidate hold and all release gates remain active. No UI, IT/EN strings, API, schema, configuration or permissions change. If an official input disappears, stop and recover the same verified bytes, never replace versions or hashes silently. Do not distribute this test build; use approved images and verified backup/rollback only.

### Candidata privata 0.8.3 — integrazione nativa

Il percorso privato rootless integra gli input firmati OpenSSL 3.5.9-r9000, Cryptography 50.0.2 con OpenSSL 4.0.3 e gRPC 1.85.4 con backport BoringSSL, preservando il lock libpq 18.7-r0 e il binario rclone qualificato. Le ricette effettive sono generate dal sorgente esatto, non dalle immagini sperimentali; tutti gli hash, le prove native, TLS/CMS/CRL, QA, Compose, scan e SBOM sono obbligatori. La build effettiva non è ancora attestata. Il publisher resta bloccato; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` e `fdm91/xtrapec:X.X.X` sono il contratto richiesto per un alias API da qualificare, non immagini monolitiche o tag già pubblicati. Il Compose approvato conserva API/Web/PostgreSQL distinti e digest esatti. Documentazione completa: [docs.xtrapec.it](https://docs.xtrapec.it/).


### Private 0.8.3 candidate — native integration

The private rootless path integrates signed OpenSSL 3.5.9-r9000, Cryptography 50.0.2 with OpenSSL 4.0.3 and gRPC 1.85.4 with the BoringSSL backport, preserving locked libpq 18.7-r0 and the qualified rclone binary. Effective recipes are generated from the exact source, not experimental images; all input hashes, native/TLS/CMS/CRL tests, QA, Compose, raw scans and SBOMs are mandatory. The actual build has not yet been attested. Publisher remains blocked; `fdm91/xtrapec:latest`, `fdm91/xtrapec:stable` and `fdm91/xtrapec:X.X.X` are the requested API alias contract to qualify, not monolithic images or already published tags. Approved Compose retains separate API/Web/PostgreSQL images and exact digests. Complete documentation: [docs.xtrapec.it](https://docs.xtrapec.it/).

## Runtime security — 0.8.3

**Aggiornamento sicurezza 3 dicembre 2026 (candidata privata):** input ufficiali Alpine 3.24 firmati, OpenSSL 3.5.10-r0 e BusyBox 1.37.0-r32; Cryptography 51.0.0 con OpenSSL 4.1.1 e pyOpenSSL 26.5.1. Replay offline sui quattro runtime precedenti e probe di compatibilità Python superati. Il nuovo percorso privato congela SHA256, firme APK e payload nativi, riutilizza gRPC/BoringSSL, libpq e rclone qualificati; non riusa le vecchie librerie custom. Build completa, test CMS/CRL/legacy, PostgreSQL, scansione raw e QA della nuova candidata obbligatori; non ancora eseguiti. Nessun cambiamento delle funzionalità, schema 037, configurazione o dati. Nessuna pubblicazione o aggiornamento live. Le versioni custom citate nello storico sono quelle della precedente candidata bloccata dal refresh del 3 dicembre.

**Security update 3 December 2026 (private candidate):** signed official Alpine 3.24 inputs, OpenSSL 3.5.10-r0 and BusyBox 1.37.0-r32; Cryptography 51.0.0 with OpenSSL 4.1.1 and pyOpenSSL 26.5.1. Offline replay on the four previous runtimes and Python compatibility probes passed. The new private path freezes SHA256, APK signatures and native payloads, reuses qualified gRPC/BoringSSL, libpq and rclone; it does not reuse obsolete custom libraries. Full new candidate build, CMS/CRL/legacy, PostgreSQL tests, raw scans and QA remain mandatory and not yet run. No functional, schema 037, configuration or data changes. No publication or live update. Custom versions cited historically belong to the previous candidate blocked by the December 3 refresh.
