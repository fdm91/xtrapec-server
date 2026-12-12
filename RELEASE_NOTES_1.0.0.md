# 1.0.0 — prima stable in preparazione

**Stato: candidata privata, non pubblicata.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Il codice funzionale deriva dalla candidata 0.8.3; la 1.0.0 richiede nuova qualificazione legata al commit e alle immagini esatte.

Correzione finale dell'interfaccia: versione 1.0.0 nel footer condiviso, in italiano e inglese, e collegamento Developed by FDM91 al profilo GitHub ufficiale. Nessuna modifica alle API, ai permessi, al database o alle dipendenze; qualificazione differenziale della nuova immagine web e identità del commit ancora obbligatorie.

QA della release: allineato il test di regressione della versione OpenAPI e health alla 1.0.0. Restano obbligatori i controlli sulla versione esatta della candidata in configurazione applicativa, OpenAPI e health. Nessuna modifica a runtime, schema, dipendenze o GUI; qualificazione completa ancora pendente.

Correzione interoperabilità IMAP: dopo il login sono ammesse al massimo otto risposte CAPABILITY complete, tutte byte per byte identiche; risposte discordanti o malformate bloccano l'operazione. Solo il flag transitorio `\Recent`, gestito dal server, è escluso dal confronto delle prove. UID, UIDVALIDITY, data, dimensione, byte EML, flag persistenti, quota, vault e ripristino completo recente restano vincolanti. Le prove diagnostiche su Aruba e PosteCert hanno completato cancellazione e ripristino del solo EML sintetico in cartelle nuove; non costituiscono accettazione del worker o della candidata modificata. Due nuove regressioni portano il gate backend atteso a 582 PASS e sei skip esclusivamente PostgreSQL da recuperare nel laboratorio TLS. Il verificatore offline accetta anche il suffisso temporale pytest in formato ore:minuti:secondi senza cambiare conteggi o requisiti. Nessuna modifica a schema, dipendenze, API o GUI; la retention resta disattivata per default e la pubblicazione bloccata.

Aggiornamento sicurezza rclone 1.0.0: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) usa Go 1.27.5, x/net 0.64.0 e x/crypto 0.60.0 per correggere CVE-2026-97044, 97047, 97048, 97049, 97050 e 97053. La qualifica privata del solo input ha verificato il delta esatto dei moduli, govulncheck sul sorgente e sul binario, Trivy e smoke isolato. Restano invariati i provider, il formato backup, le API, lo schema, la configurazione e le stringhe IT/EN. La build finale deve verificare il binario e la licenza installati, inventario Go, SBOM, scansioni complete e i percorsi backup/restore interessati. Conservare il precedente input e le evidenze; non distribuire candidate private. Licenze e sorgenti corrispondenti del nuovo input, inclusa la ricompilazione/ricombinazione ove richiesta, restano da riconciliare prima della pubblicazione.

## Funzionalità e compatibilità

- Modalità Personal con gestione semplificata ed Enterprise con utenti, gruppi, assegnazioni e ACL per casella.
- Motivi Aurora, Bubbles, Eclipse e Nessun motivo; temi chiaro, scuro e sistema; interfaccia IT/EN.
- Archivio PEC originale, sincronizzazione IMAP, invio SMTP, ricevute, ricerca, bozze, allegati e audit.
- MFA e passkey, notifiche email localizzate, Web Push e notifiche interne. Push native Android disabilitate nella 1.0.0; gateway opzionale self-hosted pianificato per la 1.1.0. Alcune passkey Bitwarden su Android richiedono verifica di interoperabilità.
- Retention e ripristino sul provider disattivati per impostazione predefinita. Non attivarli senza verifica provider, vault indipendente e ripristino completo verificato. Nessuna cancellazione automatica delle PEC locali.

## Installazione e aggiornamento

La prima release pubblica non ha ancora percorsi di aggiornamento pubblici certificati. Usare soltanto Compose, manifest e checksum della versione approvata; non utilizzare immagini private o tag mobili per il deploy. Conservare DB, archivio EML, configurazione e chiavi coerenti; verificare il ripristino in un ambiente isolato. Con PostgreSQL esterno è richiesto TLS verify-full. Non eseguire il downgrade del solo container dopo una migrazione.

## Limiti e gate

Qualificazione 1.0.0, collaudo Enterprise, benchmark, DR, verifica di sicurezza e licenze, pacchetto sorgenti, documentazione HTTPS e digest di registry ancora da completare. Nessuna promessa di disponibilità della release o conformità normativa. Storico azioni e audit di risposte/inoltri previsti dopo 1.0.0.

---

# 1.0.0 — first stable in preparation

**Status: private candidate, unpublished.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Functional source derives from the 0.8.3 candidate; 1.0.0 requires new qualification bound to its exact commit and images.

Final interface correction: version 1.0.0 in the shared footer in Italian and English, and a Developed by FDM91 link to the official GitHub profile. No change to APIs, permissions, database or dependencies; differential qualification of the new web image and exact commit identity remains mandatory.

Release QA: align the OpenAPI and health version regression with 1.0.0. The assertions still require the exact candidate version across application settings, OpenAPI and health. No runtime, schema, dependency or UI change; full qualification remains pending.

IMAP interoperability fix: after login accept at most eight complete CAPABILITY replies only when byte-for-byte identical; conflicting or malformed replies block the operation. Only the server-owned transient `\Recent` flag is excluded from proof comparison. UID, UIDVALIDITY, date, size, EML bytes, persistent flags, quota, vault and recent complete restore remain mandatory. Diagnostic Aruba and PosteCert tests deleted and restored only one synthetic EML in newly created folders; this is not worker or modified-candidate acceptance. Two new regressions raise the expected backend gate to 582 passes and six PostgreSQL-only skips recovered in the TLS lab. The offline verifier also accepts pytest's hours:minutes:seconds elapsed suffix without changing counts or requirements. No schema, dependency, API or UI change; retention remains disabled by default and publication blocked.

rclone 1.0.0 security update: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) uses Go 1.27.5, x/net 0.64.0 and x/crypto 0.60.0 to address CVE-2026-97044, 97047, 97048, 97049, 97050 and 97053. Private input-only qualification verified the exact module delta, source and binary govulncheck, Trivy and isolated smoke. Providers, backup format, APIs, schema, configuration and Italian/English strings are unchanged. The final build must verify the installed binary and license, Go inventory, SBOM, full scans and affected backup/restore paths. Retain the prior input and evidence; do not distribute private candidates. Reconciliation of licenses and corresponding sources for the new input, including rebuild/relink where required, remains a publication gate.

## Features and compatibility

- Simplified Personal mode and Enterprise users, groups, assignments and mailbox ACLs.
- Aurora, Bubbles, Eclipse and no motif; light, dark and system themes; Italian and English UI.
- Original PEC archive, IMAP synchronization, SMTP sending, receipts, search, drafts, attachments and audit.
- MFA and passkeys, localized email notifications, browser Web Push and in-app notifications. Native Android push is disabled in 1.0.0; an optional self-hosted gateway is planned for 1.1.0. Interoperability with some Bitwarden Android passkeys remains under review.
- Provider retention and restoration are disabled by default. Do not enable them without provider acceptance, an independent recovery vault and a verified complete restore. No automatic deletion of local PEC.

## Installation and upgrades

No public upgrade path is certified for the first public release yet. Use only the approved version's Compose files, manifest and checksums; never use private images or floating deployment tags. Keep coherent database, EML archive, configuration and keys; verify restoration in isolation. External PostgreSQL requires verify-full TLS. Do not downgrade just the container after a migration.

## Limitations and gates

1.0.0 qualification, Enterprise acceptance, benchmark, DR, security and license review, corresponding-source delivery, live HTTPS documentation and registry digests remain outstanding. No claim of release availability or regulatory compliance. Action history and reply/forward audit improvements are scheduled after 1.0.0.

## Repository canonico / Canonical repository

IT: i link di release, il manifest di aggiornamento e le tappe di upgrade puntano al nuovo repository `fdm91/xtrapec-server`. Nessuna dipendenza dal redirect del repository storico privato. La modifica richiede nuova qualificazione del delta API, provenienza e asset documentali prima della pubblicazione; nessuna modifica a schema, dipendenze o comportamento del controllo aggiornamenti.

EN: release links, update manifest retrieval and upgrade steps use the new `fdm91/xtrapec-server` repository. No reliance on redirects from the historical private repository. Qualify the exact API delta, provenance and documentation assets before publication; no schema, dependency or update-check behavior change.
