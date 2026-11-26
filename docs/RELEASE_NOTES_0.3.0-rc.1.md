# XtraPEC 0.3.0-rc.1 — Release candidate / Candidata

**Non pubblicata / Not published.** Feature freeze; schema `024_storage_monitor` invariato. Collaudo beta.30 concordato 11/11, 267 test backend precedenti e PostgreSQL TLS reale PASS. Queste evidenze non equivalgono alla QA RC1. La pubblicazione richiede nuova scansione, review, collaudo e approvazione esplicita.

## Italiano

- Verifica automatica Docker Hub in background, canali latest/stable, controllo manuale e stato cache; collegamenti alla release e guida, avviso nel footer amministrativo.
- Manifest di compatibilità con percorsi diretti o intermedi espliciti e digest per piattaforma; rifiuto percorsi non supportati. Nessun aggiornamento autonomo dei container.
- Runner unico low-memory con PostgreSQL ufficiale esatto (non derivato solo per QA), upgrade reale sintetico dalla beta.30, ripetizione migrazione, smoke integrato e TLS esterno corretto, SBOM/Trivy e diagnostica gosu correlata ai riferimenti Go ufficiali.
- Pubblicazione separata dalla build, primo RC Linux amd64, gate HIGH/CRITICAL invariato, GitHub prerelease e Docker Hub versione + latest solo dopo approvazione, stable intatto. Deploy documentazione locale atomico opzionale su root dedicata predisposta. Nessun deploy automatico su Portainer.

## English

- Background Docker Hub update checks, latest/stable channels, manual check and cached states; release/upgrade links and passive administrator footer notice.
- Explicit direct or intermediate compatibility paths with platform-specific digests; unsupported paths are rejected. No automatic container upgrades.
- One low-memory QA runner with the exact official PostgreSQL image, real synthetic beta.30 upgrade and repeat, integrated smoke and corrected external TLS test, SBOM/Trivy plus Go/gosu diagnostic evidence.
- Separate build and first RC publication, Linux amd64 only, unchanged HIGH/CRITICAL gate, GitHub prerelease and Docker Hub version + latest after approval; stable unchanged. Optional atomic docs deployment to a pre-provisioned local root. No Portainer deployment.

Guide: `docs/content/aggiornamenti-rc1.md`, `docs/content/en/upgrades-rc1.md`, `GUIDA_UPGRADE_XtraPEC_v0.3.0-rc.1.md`. Security findings remain open until exact-image evidence is received. Actual public repository/registry and external provider acceptance remain pending.
