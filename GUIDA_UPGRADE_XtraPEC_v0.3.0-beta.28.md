# Collaudo candidato beta.28 / Candidate testing

Non aggiornare Portainer. Consultare `docs/SECURITY_REVIEW_0.3.0-beta.28.md` ed eseguire `bash scripts/check_candidate_030b28.sh` su host Docker, preferibilmente di laboratorio. Nessuna nuova migrazione. Conservare volumi e chiavi della beta.27.

Do not deploy; collect and review the candidate build and scan evidence first.

## Revisione QA a memoria ridotta / Low-memory QA revision

Il limite rigido di 6 GiB del runner è stato rimosso su richiesta dell’autore (VPS IONOS da 2 GB). Sotto tale soglia viene attivato automaticamente il profilo a memoria ridotta, senza saltare test: build 1024 MiB, regressione e scanner 768 MiB, CPU limitata. I limiti sono configurabili tramite `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS`; `QA_LOW_MEMORY=1` forza il profilo. I limiti della build dipendono dal builder Docker; monitorare RAM, swap e spazio disco, eseguire in una finestra tranquilla e interrompere in caso di pressione sulle risorse. Non eseguire contemporaneamente altre attività pesanti o il full PostgreSQL. Nessun deploy, nessun mount produttivo. Un OOM, un errore di build/test o una scansione incompleta restano bloccanti; nessuna deroga HIGH/CRITICAL.

The 6 GiB hard runner gate was removed at the maintainer’s request (2 GB VPS). Low-memory mode is automatic below that threshold (build 1024 MiB, regression/scanner 768 MiB, limited CPU); override with `QA_LOW_MEMORY=1` and the `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS` environment variables. Build limits depend on the Docker builder. Monitor RAM, swap and disk space, run in a quiet window, and stop if resource pressure threatens existing services. No concurrent heavy workload or full PostgreSQL run. No deploy or production volume mounts. OOM, build/test errors and incomplete scans remain blocking; HIGH/CRITICAL gate unchanged.
