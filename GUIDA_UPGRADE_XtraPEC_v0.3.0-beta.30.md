# Guida upgrade / upgrade guide — 0.3.0-beta.30

**STOP: candidata QA, non eseguire upgrade live. / QA candidate, do not upgrade live.**

1. Estrarre l'archivio in nuova directory e verificare `sha256sum -c SOURCE_SHA256SUMS.txt`. Run `QA_LOW_MEMORY=1 bash scripts/check_candidate_030b30.sh`; preserve the generated evidence ZIP. Monitor memory/swap/storage, stop if resource pressure threatens the running instance. No full benchmark on the 2 GiB VPS.
2. Dopo gate e autorizzazione: congelare mutazioni/invii, fermare worker; inventariare **stesso stack**, nomi/volumi/chiave/certificati e backup. Eseguire preupgrade backup e verifica restore nativo e logico isolato, non modificare l'originale. / After gates and approval, freeze writes and sending, stop worker, inventory same stack and all mounts/keys, verify native and logical isolated recovery before touching live data.
3. Collaudare migrazione 023→024 su clone, mantenendo ACL, UID, EML e chiave. Solo dopo esito positivo e approvazione, migrate una volta, API/web, verifiche, poi un solo worker. / Validate additive schema on clone, then migrate once and test API/web before enabling one worker only.
4. Il profilo PostgreSQL esterno è un'installazione/migrazione separata, non un semplice switch su produzione. Non eseguire compose down -v, prune, downgrade Alembic automatico o reset cursori; non riprodurre invii incerti. / External database is a separate planned installation/migration, not a live toggle. Never down -v, prune, auto-downgrade, reset cursors or replay uncertain deliveries.
5. Monitoraggio storage opzionale e update namespace vuoto finché Docker Hub non è pubblicato. I template sono esempi: preservare volumi reali. / Storage opt-in, registry namespace empty until publication. Keep actual volumes. See bilingual feature guide.
6. Rollback: prima valutare operazioni e invii intervenuti; restore coerente DB+EML su clone e cutover approvato. Non usare semplicemente immagini precedenti su schema nuovo senza prova di compatibilità. / Assess intervening sends, use verified coherent recovery and approved cutover, not blind image downgrade.

`docs/content/funzioni-030b30.md` | `docs/content/en/features-030b30.md`
