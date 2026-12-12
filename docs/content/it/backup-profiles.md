# Profili di destinazione backup

Percorso: Amministrazione → Backup e ripristino → Nuovo profilo remoto. Prerequisiti: chiave recupero separata, BACKUP_ENABLED, storage temporaneo, ACL e credenziali dedicate. Configurazione remota non equivale a piano. Non salvare token in file pubblico.

| Destinazione | Campi e esempio | Verifiche |
|---|---|---|
| Locale | piano config-only, retention 1–7 giorni | volume privato, catalogo/hash |
| Download | piano manuale, non schedulabile | scarica e verifica SHA, TTL 24h |
| Mount NFS/SMB | mount host → /backup/remote, marker ID e percorso relativo | mount effettivo, marker, lettura/scrittura, no fallback |
| S3 | alias, provider AWS/Other, region, endpoint HTTPS (Other obbligatorio), access_key_id, secret_access_key; bucket/prefisso piano | privilegi minimi prefisso, TLS, readback, quota |
| SFTP | alias, host, port, user, password o key_file, known_hosts_file, path | file montati relativi, host key verificata out-of-band, nessuna shell |
| SharePoint | alias, client_id/client_secret se richiesti, token JSON con refresh, drive_id, root_folder_id | autorizzazione Microsoft limitata a raccolta/cartella; percorso relativo piano |
| Google Drive | alias, client_id/client_secret se richiesti, token JSON con refresh, root_folder_id, team_drive facoltativo | app OAuth, cartella, quote e rinnovo token |

## Procedura per ogni target

1. Crea account/ACL con permesso di scrittura, lettura di verifica e cancellazione limitata agli oggetti del piano (se retention). Non consentire accesso a root o raccolte estranee. Configura TLS/known_hosts; se OAuth, usa flusso consenso ufficiale rclone su macchina autorizzata e importa token JSON con access_token + refresh_token. Il portale non è wizard OAuth. Alias 1–64 caratteri alfanumerici, `_` o `-`. Non aggiungere opzioni rclone arbitrarie.
2. Salva profilo. Configura piano: nome, categorie, destinazione, alias, path relativo, retention (locale max7; remoto giorni o senza scadenza), schedulazione, ora HH:MM e timezone IANA. Per mount verificare `.xtrapec-backup-target` e ID. Non cambiare profilo in uso per simulare altra destinazione: crea un nuovo profilo.
3. Usa test destinazione (scrive, rilegge, rimuove oggetto di prova). Esegui un backup di test, attendi ready, verifica hash e readback. Esegui recovery su clone isolato con chiavi originali. Catalogo ready non prova possibilità di restore. Registra durata e spazio; controlla RPO/RTO.
4. Abilita schedulazione solo dopo prova. Errori di retention o credenziali non autorizzano cancellazioni manuali indiscriminate. La rotazione token/secret richiede nuovo target o procedura documentata; verifica accessibilità di copie storiche. Proteggi almeno una copia indipendente e chiavi fuori host.

## Confrontare destinazioni prima di scegliere

Locale/download sono utili per copie limitate e verifiche, non proteggono da perdita del server se non trasferiti. Mount remoto richiede controllo del vero filesystem e marker, senza fallback su directory locale quando il mount cade. S3 richiede bucket/prefisso e policy oggetti limitata, endpoint HTTPS e regione; testare lettura/scrittura e cancellazione del solo oggetto di prova. SFTP richiede verifica host key, credenziali dedicate e path ristretto. SharePoint/Drive richiedono app OAuth, token con rinnovo e ID della raccolta/cartella approvata; il portale non è un wizard di consenso. Non usare credenziali personali con accesso all'intero tenant. Per tutti i target, testare oggetto, backup reale di prova, download/readback SHA e restore. Un profilo condiviso da più piani non va modificato senza verificare impatto e accessibilità delle copie storiche. Mantieni chiave fuori target e prova recovery anche con il server originale non disponibile.
