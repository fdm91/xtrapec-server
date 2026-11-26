# QA e upgrade / QA and upgrade — 0.3.0-rc.1

**Non aggiornare lo stack attivo adesso. / Do not upgrade the live stack yet.**

Dalla directory sorgente verificata:

```bash
sha256sum -c SOURCE_SHA256SUMS.txt
QA_LOW_MEMORY=1 bash scripts/check_candidate_030rc1.sh
```

La build host deve mantenere l'esatta immagine API beta.30 già collaudata (`sha256:0f9d50e8d0e9b42cd1169d2ec78bad9295966d573786cdd978a8d2dee81566cb`). Il runner verifica prima questa precondizione, poi crea nuove immagini RC1 e usa il PostgreSQL ufficiale risolto a digest. Non eseguire su un server con pressione di RAM/swap; monitorare risorse e interrompere se necessario. Archivio `qa-rc1-*.zip`, exit 3 per gate bloccato. Non ripetere il full benchmark. Non avviare Compose, non montare dati reali, non eliminare immagini precedenti. Il test upgrade semina dati sintetici nell'immagine beta.30, riutilizza DB/EML nel candidato, verifica due volte e conserva stato invio incerto senza avviare il worker. Fresh install, TLS, lock e piccolo restore separati. L'assenza dell'immagine precedente è bloccante.

The build host must retain the exact accepted beta.30 API image above. The sequential runner preflights it, builds RC1 and tests/scans the official PostgreSQL digest, using synthetic DB/EML only. Monitor memory/swap and stop if live services are affected. Return `qa-rc1-*.zip`; exit 3 indicates a blocked gate. Do not repeat the full benchmark or touch live Compose, volumes, credentials or old images. The upgrade test seeds with beta.30 and verifies RC1 twice without starting the worker. Fresh install, TLS, locks and small restore remain separate.

## Pubblicazione / Publication (not authorized yet)

After successful actual QA, manual acceptance, security and recovery review, and maintainer approval, use `scripts/release.sh --check --evidence /path/to/qa-rc1-...`. This is read-only and verifies exact source hashes, all phases, raw scanner results, image IDs and architecture. `--prepare-approval --evidence ... --approval /private/release-approval-rc1.json` creates a non-approved record (outside evidence directory). All review flags must be explicitly confirmed, and namespace recorded. Keep the private approval and journal out of Git. No token in files. First publication requires the official public GitHub repo with clean tracked sources on develop and pre-created public Docker Hub repositories; no overwrite, force or delete. An actual publish command is only for the later approval step:

```bash
bash scripts/release.sh --publish --evidence /path/to/qa-rc1-... \
  --approval /private/release-approval-rc1.json --namespace OFFICIAL_NAMESPACE \
  --confirm PUBLISH-v0.3.0-rc.1
```

The script does not build again. It checks remote manifest config digests against the tested local image IDs, including official PostgreSQL's platform digest, publishes the exact version, creates the GitHub prerelease/manifest/docs assets and moves both latest tags without stable. Registry/GitHub are not a distributed transaction: stop on partial failure, inspect the external journal and immutable remote state, never overwrite or force. This first-release script refuses any pre-existing version/latest/stable tag. Future release automation requires separate tested promotion/rollback of previously published channels; the compatibility planner is reusable. Only Linux amd64 is targeted now, ARM64 requires separate tests and scan. Real publication is untested.

Per il sito `docs.xtrapec.it`, il publisher crea lo ZIP del sito MkDocs strict. Opzionalmente `--docs-root /percorso/dedicato` usa un root locale esplicitamente predisposto: file `.xtrapec-docs-root` contenente `XtraPEC documentation root v1`, directory `releases`, webserver che serve il symlink `current`. Il deploy valida ZIP, crea directory versione senza overwrite e sostituisce atomicamente `current`, conservando il precedente. Nessun accesso SSH o modifica webserver automatica; il percorso reale non è stato fornito. Senza parametro il sito resta pending, l'asset docs è pubblicabile con la release. / Optional local atomic docs deployment requires a dedicated pre-provisioned root and verified web-server mapping; no guessed host path or SSH credentials. Without it website deployment remains pending. Use the prior version symlink for rollback in an approved window.

## Procedure per utenti / End-user procedures

See [IT](docs/content/aggiornamenti-rc1.md) and [EN](docs/content/en/upgrades-rc1.md): exact digest references, source schema, cumulative tested graph, checkpoint-by-checkpoint clone, backup/restore and rollback. No live upgrade until manual acceptance and explicit authorization. Maintain existing stack name, volumes, keys, XFF static networks and monitor mount in personal installations; do not use a legacy or fresh-install template to replace them.
