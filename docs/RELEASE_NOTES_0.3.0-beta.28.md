# XtraPEC 0.3.0-beta.28 — candidata di sicurezza / Security candidate

Nessuna nuova funzionalità o migrazione. Aggiornamenti mirati di dipendenze e basi Docker, riferimento ufficiale GitHub corretto, lockfile npm preservato nelle dipendenze risolte. La beta.27 ha superato il full PostgreSQL; il gate vulnerabilità rimane bloccato. Questa candidata non è autorizzata al deploy. Vedere security review (historical evidence retained privately).

English: security remediation candidate only. No schema or feature changes. Build, regression and vulnerability scans must pass before promotion; no production deployment.

## Revisione QA a memoria ridotta / Low-memory QA revision

Il limite rigido di 6 GiB del runner è stato rimosso su richiesta dell’autore (VPS IONOS da 2 GB). Sotto tale soglia viene attivato automaticamente il profilo a memoria ridotta, senza saltare test: build 1024 MiB, regressione e scanner 768 MiB, CPU limitata. I limiti sono configurabili tramite `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS`; `QA_LOW_MEMORY=1` forza il profilo. I limiti della build dipendono dal builder Docker; monitorare RAM, swap e spazio disco, eseguire in una finestra tranquilla e interrompere in caso di pressione sulle risorse. Non eseguire contemporaneamente altre attività pesanti o il full PostgreSQL. Nessun deploy, nessun mount produttivo. Un OOM, un errore di build/test o una scansione incompleta restano bloccanti; nessuna deroga HIGH/CRITICAL.

The 6 GiB hard runner gate was removed at the maintainer’s request (2 GB VPS). Low-memory mode is automatic below that threshold (build 1024 MiB, regression/scanner 768 MiB, limited CPU); override with `QA_LOW_MEMORY=1` and the `QA_BUILD_MEMORY`, `QA_RUN_MEMORY`, `QA_SCAN_MEMORY`, `QA_CPUS` environment variables. Build limits depend on the Docker builder. Monitor RAM, swap and disk space, run in a quiet window, and stop if resource pressure threatens existing services. No concurrent heavy workload or full PostgreSQL run. No deploy or production volume mounts. OOM, build/test errors and incomplete scans remain blocking; HIGH/CRITICAL gate unchanged.

## QA pre-RC1 / Pre-RC1 QA — 2026-11-25

QA REV2: 240 PASS, 2 SKIP, 3 warning(s). Tutti i runner residui terminati con 0; gate HIGH/CRITICAL ancora BLOCKED. Nessuna modifica di versione/schema e nessuna distribuzione. / All residual runners returned zero; HIGH/CRITICAL gate still BLOCKED. No version/schema changes or distribution. See QA pre-RC1 (historical evidence retained privately).
