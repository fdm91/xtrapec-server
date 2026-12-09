# 1.0.0 — prima stable in preparazione

**Stato: candidata privata, non pubblicata.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Il codice funzionale deriva dalla candidata 0.8.3; la 1.0.0 richiede nuova qualificazione legata al commit e alle immagini esatte.

QA della release: allineato il test di regressione della versione OpenAPI e health alla 1.0.0. Restano obbligatori i controlli sulla versione esatta della candidata in configurazione applicativa, OpenAPI e health. Nessuna modifica a runtime, schema, dipendenze o GUI; qualificazione completa ancora pendente.

## Funzionalità e compatibilità

- Modalità Personal con gestione semplificata ed Enterprise con utenti, gruppi, assegnazioni e ACL per casella.
- Motivi Aurora, Bubbles, Eclipse e Nessun motivo; temi chiaro, scuro e sistema; interfaccia IT/EN.
- Archivio PEC originale, sincronizzazione IMAP, invio SMTP, ricevute, ricerca, bozze, allegati e audit.
- MFA e passkey, notifiche email localizzate, Web Push e gateway Android contract 2. Le anteprime Android richiedono l'integrazione del client; alcune passkey Bitwarden su Android richiedono verifica di interoperabilità.
- Retention e ripristino sul provider disattivati per impostazione predefinita. Non attivarli senza verifica provider, vault indipendente e ripristino completo verificato. Nessuna cancellazione automatica delle PEC locali.

## Installazione e aggiornamento

La prima release pubblica non ha ancora percorsi di aggiornamento pubblici certificati. Usare soltanto Compose, manifest e checksum della versione approvata; non utilizzare immagini private o tag mobili per il deploy. Conservare DB, archivio EML, configurazione e chiavi coerenti; verificare il ripristino in un ambiente isolato. Con PostgreSQL esterno è richiesto TLS verify-full. Non eseguire il downgrade del solo container dopo una migrazione.

## Limiti e gate

Qualificazione 1.0.0, collaudo Enterprise, benchmark, DR, verifica di sicurezza e licenze, pacchetto sorgenti, documentazione HTTPS e digest di registry ancora da completare. Nessuna promessa di disponibilità della release o conformità normativa. Storico azioni e audit di risposte/inoltri previsti dopo 1.0.0.

---

# 1.0.0 — first stable in preparation

**Status: private candidate, unpublished.** Linux AMD64, PostgreSQL 17, schema `038_provider_retention`. Functional source derives from the 0.8.3 candidate; 1.0.0 requires new qualification bound to its exact commit and images.

Release QA: align the OpenAPI and health version regression with 1.0.0. The assertions still require the exact candidate version across application settings, OpenAPI and health. No runtime, schema, dependency or UI change; full qualification remains pending.

## Features and compatibility

- Simplified Personal mode and Enterprise users, groups, assignments and mailbox ACLs.
- Aurora, Bubbles, Eclipse and no motif; light, dark and system themes; Italian and English UI.
- Original PEC archive, IMAP synchronization, SMTP sending, receipts, search, drafts, attachments and audit.
- MFA and passkeys, localized email notifications, Web Push and Android contract-2 gateway. Android previews require client integration; interoperability with some Bitwarden Android passkeys remains under review.
- Provider retention and restoration are disabled by default. Do not enable them without provider acceptance, an independent recovery vault and a verified complete restore. No automatic deletion of local PEC.

## Installation and upgrades

No public upgrade path is certified for the first public release yet. Use only the approved version's Compose files, manifest and checksums; never use private images or floating deployment tags. Keep coherent database, EML archive, configuration and keys; verify restoration in isolation. External PostgreSQL requires verify-full TLS. Do not downgrade just the container after a migration.

## Limitations and gates

1.0.0 qualification, Enterprise acceptance, benchmark, DR, security and license review, corresponding-source delivery, live HTTPS documentation and registry digests remain outstanding. No claim of release availability or regulatory compliance. Action history and reply/forward audit improvements are scheduled after 1.0.0.

