# Collaudo / QA — 0.4.0-rc.4

Non aggiornare ancora Portainer. Conservare RC3 e backup privato. Caricare lo ZIP sorgente e SHA256SUMS, verificarli, estrarre in nuova directory senza sovrascrivere RC3. / Do not upgrade Portainer yet; preserve RC3 and private backups. Verify ZIP checksum and extract into a separate directory.

```bash
cd /opt/xtrapec
sha256sum -c XtraPEC_v0.4.0-rc.4_SHA256SUMS.txt --ignore-missing
mkdir -p rc4
unzip -n XtraPEC_v0.4.0-rc.4_DEVELOPMENT_SOURCE.zip -d rc4
cd rc4/XtraPEC_v0.4.0-rc.4
sha256sum -c SOURCE_SHA256SUMS.txt
QA_LOW_MEMORY=1 bash scripts/check_development_040rc4.sh
```

Runner con basi locali pin della RC3, cache Docker ordinaria, tag QA univoci, build sequenziale API/Web (compresa TypeScript/Vite), regressione sintetica e schema SQLite 027. Le build possono usare rete per dipendenze e update ufficiali; non sono riproduzione byte-identica. Nessun pull esplicito, stop se una base pin manca. Non eseguire su host in pressione memoria, non fermare servizi senza autorizzazione, non eseguire prune o no-cache. Raccogliere `qa-040rc4-dev-*.zip`; exit 3 significa development PASS ma gate pubblico BLOCKED, exit 2 failure. Nessun Compose, accesso a dati reali, push o retag di immagini in uso. / Pinned local bases, normal cache, unique QA tags, sequential API/Web build, offline synthetic regression and SQLite schema 027. Build may access dependency repositories; no bit-for-bit reproducibility claimed. Missing pins stop the run. Monitor resources and avoid disrupting other services. Return evidence ZIP; exit 3 is development PASS only, exit 2 failure. No live stack changes or publication.

Una volta verificata la QA e autorizzato il deploy privato, preservare le impostazioni e reti dello stack esistente; schema invariato, nessuna nuova migrazione prevista. Backup coerente aggiornato prima di cambiare tag, smoke e controllo ID/schema. Non usare i template draft. In caso di errore fermare scritture e valutare rollback su esatte immagini RC3, verificando la compatibilità dei dati e gli invii in corso. / After QA and explicit private deployment approval, preserve existing topology, env and volumes, take fresh coherent backup, verify schema/health and exact IDs. No blind rollback after writes or uncertain sends. Public release requires independent remaining gates.
