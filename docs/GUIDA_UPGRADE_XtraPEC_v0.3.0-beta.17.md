# Upgrade XtraPEC 0.3.0-beta.17 / Guida aggiornamento

Development beta. Non sostituire l'installazione prima della build e dei collaudi. Base beta.16; schema invariato `015_identity_roles_health`. Conservare lo stack `xtrapec`, i mount dei volumi legacy, credenziali e chiave Fernet. Verificare health e versione effettiva prima di iniziare: gli screenshot mobile mostrano beta.15, non provano il deploy beta.16.

```bash
cd /opt/xtrapec/XtraPEC_v0.3.0-beta.17
bash scripts/build_local_0.3.0-beta.17.sh
```

L'helper usa un lockfile di beta.16 o precedente solo se le dipendenze coincidono, altrimenti genera con Node 22. Il file risolto non è incluso: conservare il solo `frontend/package-lock.json` e archiviarlo nei sorgenti, senza segreti. La build non aggiorna lo stack. Con clone isolato verificare backup/restore DB+EML e tutte le migrazioni pendenti; nessuna nuova migrazione beta.17. Usare il Compose preflight senza worker e testare l'app compilata, ruoli, arrivo default Da gestire, filtri, selezioni, layout mobile e tutte le voci sidebar. Solo dopo esiti positivi abilitare un worker e verificare health.

PWA: usare HTTPS. Su Android Chrome: menu > Installa app / Aggiungi alla schermata Home; iOS Safari: Condividi > Aggiungi alla schermata Home. L'icona è quella originale XtraPEC, indipendente dal branding personalizzato. Richiede connessione; non salva PEC offline. In Preferenze si può consentire zoom su questo dispositivo, se necessario. Per rollback beta.17→beta.16 conservare le immagini precedenti; non toccare volumi, EML, UID, Fernet, né downgrade schema (se era attiva beta.15, il passaggio a 015 richiede restore coerente). Il service worker network-only non trattiene versioni di JS/CSS. Se si torna a una release senza service worker, rimuovere la registrazione dal browser in DevTools/Application/Service Workers o impostazioni sito, senza cancellare dati del server.

**EN:** build with the supplied script; resolved npm lockfile must be retained and committed. Verify actual deployed version (screenshots show beta.15), preserve stack and volumes, prove backup/restore and any pending migrations on an isolated clone; schema unchanged from beta.16. Test full compiled app and mobile/PWA installation over HTTPS before deployment. Android Chrome install/add to home; iOS Safari Share > Add to Home Screen. Network-only PWA; no offline PEC data or sends. Local zoom accessibility preference. Roll back images only when schema is identical; restore coherent DB+EML otherwise. Remove worker registration on returning to an older version without it. No deploy performed.
