# XtraPEC 0.8.2 — aggiornamento / upgrade

Prima candidata pubblica: non esistono release pubbliche precedenti supportate. Per un’installazione esistente di sviluppo, preservare configurazione, chiavi, dati e backup, e verificare il percorso di migrazione prima di qualsiasi modifica. Vedere [aggiornamento](docs/content/it/upgrade.md) e [ripristino](docs/content/it/recovery.md). Nessuna pubblicazione o deploy autorizzato da questo documento.

First public candidate: no previous public release is supported. Existing private development installations require a verified migration path and preservation of data, configuration, keys and backups. See [upgrade](docs/content/en/upgrade.md) and [recovery](docs/content/en/recovery.md). This document does not authorize publication or deployment.

## Candidate container packaging / Packaging candidato

IT: API Python 3.13 Alpine, UID/GID 10001 invariati, installer assente nel runtime; Web Nginx non-root, porta interna 8080 (host 8088 invariata); PostgreSQL 17 come postgres, senza gosu. Usare solo profili Compose corrispondenti alle immagini. Verificare volumi, permessi, backup/restore e proxy su clone; nessun chown automatico da root o pubblicazione anticipata. Schema 036 invariato.

EN: Alpine Python 3.13 API, unchanged UID/GID 10001 and no runtime installer; unprivileged Nginx on internal 8080 (host default 8088 unchanged); PostgreSQL 17 runs as postgres without gosu. Use matching Compose and images, test volume permissions, recovery and proxy on an isolated clone. Schema 036 unchanged. No public or production approval.
