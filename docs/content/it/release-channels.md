# Versioni, tag e canali

## Come interpretare il tag

| Tag GitHub | Tag Docker esatto | Alias | Destinazione |
|---|---|---|---|
| vX.Y.Z-alpha.N | X.Y.Z-alpha.N | alpha | test iniziali |
| vX.Y.Z-beta.N | X.Y.Z-beta.N | beta | collaudo funzionale |
| vX.Y.Z-rc.N | X.Y.Z-rc.N | rc | candidata finale/staging |
| vX.Y.Z | X.Y.Z | stable, latest | release stabile approvata |

Questi sono i canali previsti per la distribuzione, non la prova che esistano già immagini. Versione esatta immutabile; alpha/beta/rc mai in produzione. `latest` e `stable` indicheranno l'ultima stable approvata. Il Compose produttivo deve usare **digest** esatti dal manifest pubblicato e verificato, non alias mobili. Le build QA locali non sono release GitHub.

Per la prima release pubblica 1.0.0 sono previsti esattamente tre repository Docker Hub: `fdm91/xtrapec-api` (API, migrator e worker), `fdm91/xtrapec-web` (interfaccia web) e `fdm91/xtrapec-postgres` (PostgreSQL integrato). Non è previsto un quarto repository o un'immagine monolitica. Il tag esatto di ciascun componente deve rimanere immutabile e corrispondere al digest approvato. Gli alias `stable` e `latest` devono puntare, per ogni componente, allo stesso manifest della release stabile verificata e possono essere aggiornati soltanto dopo la pubblicazione e la verifica della release. La disponibilità dei tag non è ancora attestata. Per PostgreSQL esterno seguire la variante del Compose approvato; non sostituire arbitrariamente l'immagine del database integrato. Questa decisione di distribuzione non modifica le versioni storiche né costituisce un'autorizzazione al rilascio.

## Installare una versione approvata

1. Apri release GitHub della versione scelta (repository indicato dal progetto solo quando pubblicato) e il manuale esatto. Verifica compatibilità piattaforma e percorso migrazione. Scarica manifest e checksum; verifica eventuale firma/attestazione se distribuita.
2. Copia riferimenti API, web e PostgreSQL dal manifest della tua architettura. Esempio di forma, non un digest reale: `fdm91/xtrapec-api@sha256:<digest-manifest>`. Non scambiare ID locale Docker con manifest digest remoto.
3. Acquisisci solo immagini autorizzate: `docker pull RIFERIMENTO_ESATTO` una per volta; confronta `docker image inspect RIFERIMENTO_ESATTO --format '{{json .RepoDigests}}'`. Se il registro non è pubblico o il tag non esiste, fermati. Per candidate private usa immagini QA già caricate e identità verificate. Non eseguire pull indiscriminato.
4. Imposta `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE` e, se DB integrato, `XTRAPEC_POSTGRES_IMAGE`. In upgrade mantieni DB major, volumi e chiavi; segui [upgrade](upgrade.md). Il tag da solo non è rollback.

## Controllo aggiornamenti nell'app

In questa versione `UPDATE_CHANNEL` supporta solo `latest` o `stable`. `UPDATE_IMAGE_NAMESPACE` vuoto = non configurato; `UPDATE_AUTO_CHECK` controlla verifica in background (template nuovo false). Quando il repository ufficiale sarà operativo, usa il namespace verificato, `stable` per produzione. Il checker consulta metadata Docker Hub, confronta i due repository API/web per la stessa architettura, non installa aggiornamenti. `inconsistent` o `unavailable` non significa che un update sia installabile: non forzare pull o cambiare canale, confronta manifest e release notes. Gli alias prerelease non sono opzioni del checker corrente. Consultare il selettore docs per la versione realmente installata, non per il canale più recente.

## Esempio di scelta versione e aggiornamento

Un'installazione di produzione deve mantenere un riferimento immutabile alla versione approvata, non un alias mobile. Un amministratore che valuta una RC crea uno stack di staging separato con database/volumi e chiavi di prova. Verifica manifest di API e web della stessa release, schema, note e documentazione. Non mescolare una API stable con web beta. Se il checker segnala una versione più recente, confronta il tag e la release notes, acquisisci gli artefatti approvati e pianifica backup, restore di prova e migrazione; non è un ordine di deploy. Nella versione attuale i canali selezionabili dal checker sono solo `latest`/`stable`. Gli alias alpha/beta/rc descrivono il contratto di distribuzione e non sono nuove opzioni GUI. Non esistono riferimenti pubblici approvati per le candidate di questa guida: non tentare pull inventati.

## Identificativo REV2

La versione applicativa è 0.8.2. REV2 distingue il secondo pacchetto candidato prima della pubblicazione, non è un alias Docker né un canale selezionabile. Non pubblicare `0.8.2-rev2` o promuovere `stable/latest` senza procedura di rilascio approvata. Consultare la versione esatta nel footer dell’app e confrontare manifest e digest.

## Pubblicazione delle release (manutentore)

La release 1.0.0 è stata pubblicata con le tre immagini previste e gli alias stable/latest. Per le release successive, dopo CI, QA, verifica sicurezza e preparazione degli artefatti esatti, il manutentore usa `bash scripts/release.sh /percorso/manifest.json` dal checkout qualificato. Il comando usa gli strumenti GitHub, Git, Skopeo e Docker Compose locali; verifica il manifest, conserva tag e digest immutabili, riprende le pubblicazioni interrotte dopo riconciliazione e promuove gli alias solo dopo le verifiche pubbliche. Non effettua deploy, non richiede un workflow di approvazione dedicato e non modifica il controllo aggiornamenti dell'app. L'eventuale passaggio a PostgreSQL ufficiale richiede una candidata separatamente qualificata; la 1.0.0 resta invariata.

Per i controlli CI delle pull request, `refs/heads/stable` identifica il branch di integrazione e `refs/tags/stable` l'alias Git della release pubblicata. Possono puntare a commit differenti: il controllo delle modifiche confronta il branch base esplicito, non il tag. Le verifiche obbligatorie di documentazione e revisione IT/EN rimangono invariate.
