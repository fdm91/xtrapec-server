# Beta.29 — solo collaudo / QA only

Non aggiornare Portainer o i volumi reali. Non usare il tag QA PostgreSQL nel DB attivo. / Do not update Portainer or live volumes, and do not use the QA PostgreSQL tag in the running database.

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.29
free -h
df -h .
sha256sum -c SOURCE_SHA256SUMS.txt && QA_LOW_MEMORY=1 bash scripts/check_candidate_030b29.sh
```

Restituire / return `qa-beta29-*.zip`. Non ripetere il benchmark completo sulla VPS. `QA_GOSU_REBUILD=0` se necessario salta soltanto il tentativo opzionale; `QA_PG_SMOKE=0` lascia un gate aperto. Non usare compose up, down -v, prune, migrazioni o restore su produzione. Nessun rollback necessario per questo collaudo isolato. Per futuro deploy autorizzato preservare volumi/chiavi e seguire le guide DR IT/EN in `docs/content`, preflight e restore su clone; il cambio di versione non autorizza aggiornamento dello stack.
