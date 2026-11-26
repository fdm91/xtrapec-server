# RC2 — Collaudo, aggiornamento e rollback / QA, upgrade and rollback

**Non distribuire / Do not deploy:** sorgenti candidati, gate pubblicazione non superato. Non sostituire il Compose personale con i template pubblici o storici.

## QA (IT/EN)

Trasferire lo ZIP sorgenti e confrontare SHA256 con il checksum consegnato; estrarre in una directory nuova e verificare `SOURCE_SHA256SUMS.txt`. Conservare l'immagine API beta.30 esatta `sha256:0f9d50e8d0e9b42cd1169d2ec78bad9295966d573786cdd978a8d2dee81566cb`. Eseguire da root dei sorgenti:

```bash
sha256sum -c SOURCE_SHA256SUMS.txt && QA_LOW_MEMORY=1 bash scripts/check_candidate_030rc2.sh
```

Run sequentially in a low-load window; monitor free RAM, swap and disk. Stop QA if live services are threatened. Do not change real networks, volumes, credentials or images used by the live stack. No actual PEC deliveries; synthetic database and EML only. Preserve `qa-rc2-*.zip` even on exit 3. Do not rebuild merely to repeat the same findings. All automated checks must be complete; raw security findings and final release eligibility are distinct. Do not approve a review draft automatically.

## Aggiornamento futuro / Future upgrade

Solo dopo approvazione e disponibilità pubblica: scegliere il percorso dichiarato nell'asset ufficiale `upgrade-manifest.json`, verificare ogni baseline/schema/major PG/digest/piattaforma. Conservare modalità integrated/external, rete e configurazione proxy XFF, nomi stack/volumi, chiavi e worker singolo. Congelare mutazioni/invii, verificare assenza operazioni in corso, creare backup DB+EML coerente e prova restore isolata, salvare configurazioni, segreti e trust esterni separatamente. Non sovrascrivere i dati reali durante il collaudo. Migrare il clone, verificare health, ACL, credenziali, cursori, hash EML, configurazioni e assenza replay; testare UI IT/EN e percorsi reali prima del cutover. In caso di checkpoint ripetere a ogni tappa. Non fare downgrade cieco: rollback con immagini esatte precedenti e dati compatibili, o ripristino coerente DB+EML verificato e riconciliazione degli invii. Mai `down -v`, prune o reset UID. Il DB remoto resta gestito dal DBA.

Only after approval and publication: validate each declared manifest edge, schema, platform and image digest; preserve deployment topology, stack names, mounts, keys and single worker. Quiesce writes and sends, obtain a consistent DB+EML backup and isolated restore, validate a clone, and proceed only after actual health/authorization/data/recovery checks. Each required intermediate checkpoint has its own verification and backup. Roll back only with compatible data or a verified consistent restore and send reconciliation. Never delete volumes or replay uncertain deliveries. No future version path is claimed tested.

## Release automation

Use `scripts/release.sh --check --evidence <original-QA-directory> [--assessment <review.json>]` only after actual QA. See `docs/SECURITY_REVIEW_0.3.0-rc.2.md`. Prepare approval separately with `--prepare-approval --approval <new-file>`. Do not edit original evidence. The publisher requires explicit manual, security and recovery approval, exact source, tested local images and verified official public registries. Publication is separate from build; no rebuild. No stable tag for RCs, no overwrite of public version tags, and reconcile partial registry failures before any retry. First publication only; no end-to-end registry test yet.


## QA REV1 — ripresa della build / build continuation (25/11/2026)

IT: il primo tentativo RC2 ha compilato PostgreSQL 17.12 e installato libxml2 2.13.9-r3, ma il controllo successivo usava `apk info -v libxml2` in un container senza rete e non otteneva la sola versione. La build API/Web non era ancora iniziata. Il runner ora legge l'inventario installato `apk info -v` senza argomenti, con un parser univoco; confronta la versione mediante `apk --no-network version -t` solo se diversa dal minimo. Il controllo resta bloccante, non si riabilita la rete al probe. Nessuna modifica a schema, codice applicativo, UI, ACL, immagini di base o Dockerfile. La revisione QA conserva gli originali e richiede nuovi checksum; non è RC3. Per il tentativo specifico già documentato, usare `QA_RC2_RESUME_FROM=/percorso/qa-rc2-Hh9PL3md.zip QA_LOW_MEMORY=1 bash scripts/check_candidate_030rc2.sh` dalla directory QA REV1, dopo `sha256sum -c SOURCE_SHA256SUMS.txt`. Il runner convalida tutti i byte dei membri dello ZIP originale, verifica riferimenti locali immutabili delle cinque basi, prefisso ID PG originale (il log contiene solo 12 cifre), ID completo corrente, ancestry/config e inventario identici; registra la provenienza e riutilizza PG senza ricompilarlo. Se manca una base locale o una verifica fallisce, fermarsi: nessun fallback o retag. API/Web vengono compilate e tutte le successive fasi RC2 restano obbligatorie. Per una build nuova omettere la variabile di ripresa. Non toccare lo stack o i dati reali. La presenza della versione corretta non sostituisce Trivy; gate pubblicazione BLOCKED.

EN: the initial RC2 run built PostgreSQL 17.12 and installed libxml2 2.13.9-r3; the following offline named-package query failed before API/Web compilation. QA REV1 parses the installed no-argument package listing, rejects missing/ambiguous entries, and uses the offline apk version comparator when needed. No app/schema/UI/Dockerfile change, no new release number. Optional `QA_RC2_RESUME_FROM` validates every original ZIP member, reuses the five immutable local base references and the prior PG candidate only when its logged ID prefix, current full ID, ancestry/config and inventory match. Original log contains only a short ID, not a full original ID; provenance is limited accordingly. Complete API/Web builds, all real QA and unchanged security checks follow. Omit the variable for a fresh build. No production intervention or publication. Return new evidence ZIP even on failure.
