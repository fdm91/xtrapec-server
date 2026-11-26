# XtraPEC 0.3.0-beta.4 — Gruppi, LDAP e ACL per casella (23/11/2026)

**Stato: beta di sviluppo, NON stable e NON pubblicata su Docker Hub/GitHub.** Upgrade PostgreSQL reale, prova LDAP/Active Directory e WebAuthn su HTTPS da collaudare sul server dell'operatore.

## Implementato
- Nuovi utenti locali senza selettore ruolo in creazione e senza concessioni PEC predefinite (*deny-by-default*). Il ruolo globale `operator` è soltanto un identificativo interno senza accessi impliciti.
- Matrice di permessi per utente e casella: lettura, invio e gestione indipendenti; autorizzazioni ereditate da gruppi locali o gruppi sincronizzati LDAP. Il backend controlla questi permessi anche per liste messaggi, download, notifiche, audit e regole automatiche.
- Amministratore bootstrap protetto tramite campo immutabile `is_owner`; migrazione identifica il primo amministratore della vecchia installazione e blocca disattivazione e declassamento via API. Ultimo amministratore attivo protetto come prima.
- Creazione e gestione gruppi locali, appartenenze, grant gruppo/casella, sincronizzazione manuale utenti e gruppi di sicurezza LDAP/LDAPS, BaseDN e filtri separati, mappatura attributi, credenziali bind cifrate con Fernet. Nessuna password di dominio viene memorizzata. LDAPS o StartTLS con validazione CA obbligatoria.
- Login utenti importati LDAP mediante bind contro la directory; nessun fallback automatico a credenziali locali. I conflitti con identità locali vengono ignorati senza acquisizione dell'account, con conteggio degli esclusi.
- Passkey: controllo esplicito della configurazione server WebAuthn e dell'origine HTTPS corrente. Per l'uso su IP/HTTP remoto è necessario HTTPS con RP ID corrispondente; nessun bypass insicuro introdotto.
- Editor regole: ammessa una sola condizione, gruppi AND/OR da una condizione e rimozione dei figli non necessari. Toast temporanei auto-dismiss a 10 secondi. Schermata MFA con padding centrato e responsive.
- Migrazione Alembic additiva `006_ldap_group_acl`, senza modifica degli EML, dei UID IMAP o delle tabelle messaggi.
- Traduzioni IT+EN e documentazione aggiornate; controlli QA previsti.

## Limitazioni e blocchi di promozione
- La sincronizzazione LDAP è **manuale**, non schedulata in questa beta. Sono supportati i member DN dei gruppi, ma ancora da estendere a scenari annidati, matching SID, paginazione organizzativa e casi AD multi-domain.
- La password bind richiede una CA server attendibile e un account di servizio a privilegi minimi. Test con AD reale mancanti; non consentire LDAP anonimo o TLS senza validazione.
- Passkey disponibile soltanto da origin compatibile WebAuthn (HTTPS, oppure `localhost` per test) e dopo impostazione delle variabili `APP_WEBAUTHN_ORIGIN` e `APP_WEBAUTHN_RP_ID`; prova E2E con autenticatore reale non eseguita.
- Test backend Python su SQLite con LDAP simulato; **npm/Vite e Docker build della beta.4 non eseguite qui**. Non promuovere a stable o pubblicare prima di test sul server, backup e restore.
- Restano pendenti: sincronizzazione cartella IMAP Sent, workflow segna gestita con nota obbligatoria, ricevute senza stato, credenziali IMAP/SMTP condivise, altre UX, notifiche esterne, invii massivi e full LDAP scheduling.

## Deploy sicuro su installazione esistente
1. Conservare lo stack **`xtrapec`** e le password/Fernet attuali. Verificare con `docker inspect` che il volume DB e quello EML siano davvero `megapec_postgres_data` e `megapec_mail_data` prima di scegliere il Compose *preflight* incluso. Non usare volumi vuoti `xtrapec_*` se lo storico è nei legacy.
2. Arrestare soltanto il worker XtraPEC; sospendere invii, creare dump DB e backup EML coerenti con `scripts/preupgrade_backup_0.3.0-beta.4.sh` e verificare un ripristino isolato. Conservare la chiave Fernet.
3. Compilare localmente da `/opt/xtrapec/XtraPEC_v0.3.0-beta.4` con `bash scripts/build_local_0.3.0-beta.4.sh` e verificare `tsc -b`, Vite e installazione dipendenze `ldap3` e `webauthn`.
4. Aggiornare lo **stesso** stack tramite `config/compose.portainer-0.3.0-beta.4-preflight.yaml`; completare Alembic 006 prima di API, controllare login MFA, caselle e privilegi; poi riattivare l'unico worker con `-sync.yaml`.
5. Non eseguire `down -v`, prune, reset del cursore IMAP o downgrade Alembic automatici.


### FIX1 - Compilazione frontend LDAP (23/11/2026)

Corretto il tipo dello stato React `ldap.transport` in `IdentityAdmin.tsx`: ora accetta `ldaps` e `starttls` senza restringersi al solo valore iniziale. Nessuna modifica ai valori persistiti, API, traduzioni visibili, database o volumi Docker. Il bundle frontend richiede verifica `tsc -b && vite build` sull’host.



### FIX1 - LDAP frontend build (23 Nov 2026)

Corrected the React state typing of `ldap.transport` in `IdentityAdmin.tsx`, allowing both `ldaps` and `starttls` instead of only the initial literal. No changes to stored values, API, UI translations, database or Docker volumes. Full `tsc -b && vite build` must be verified on the host.
