# Utenti, gruppi, LDAP e passkey — beta.4

## Identità e permessi
Un nuovo account locale non riceve autorizzazioni implicite. L'amministratore crea l'utente e successivamente imposta i permessi dalla pagina **Utenti e ruoli**, selezionando una casella o un gruppo. Le autorizzazioni di lettura/invio/gestione si combinano tra grant utente e gruppo. Gli amministratori globali continuano ad avere accesso completo. Il primo amministratore (owner) non può essere declassato o disattivato con le operazioni ordinarie.

## Directory LDAP/LDAPS
Dalla pagina Utenti e ruoli configurare host, porta, `LDAPS` (default 636) oppure `StartTLS` (default 389), bind DN/password, BaseDN utenti e gruppi, filtri e mapping attributi (`sAMAccountName`, `givenName`, `sn`, `mail`, `cn`, `member`). Utilizzare un account di servizio in sola lettura e una CA attendibile nel trust store dell'immagine container. **Nessuna password utente di dominio è memorizzata.** Gli account sincronizzati si autenticano con bind LDAP. La sincronizzazione è manuale nella beta.4; la sincronizzazione schedulata è ancora pendente. Un conflitto username/email con un account locale viene saltato, senza trasformarlo in account LDAP.

## Passkey
Registrazione e login WebAuthn funzionano soltanto con RP ID e origin correttamente configurati e con un'origine sicura. Configurare nel Compose Portainer `APP_WEBAUTHN_RP_ID=<hostname>` e `APP_WEBAUTHN_ORIGIN=https://<hostname>`; pubblicare il servizio attraverso reverse proxy HTTPS affidabile e impostare `COOKIE_SECURE=true`. Accedere dallo stesso URL HTTPS usato nella configurazione, non dall'indirizzo Tailscale/IP in HTTP. La UI segnala se il browser è su origine differente. Non è possibile verificare realmente una passkey senza un browser HTTPS e un autenticatore; test E2E pendenti.

## Integrità e rollback
Non eliminare volumi, mantenere Fernet. Prima dell'upgrade fermare solo il worker e creare backup coerente DB+EML. La migrazione `006_ldap_group_acl` è additiva e non tocca messaggi e UID. Il rollback di schema non è automatico: se indispensabile ripristinare la coppia DB+EML insieme. Lingue IT/EN obbligatorie su ogni modifica.


### FIX1 - Compilazione frontend LDAP (23/11/2026)

Corretto il tipo dello stato React `ldap.transport` in `IdentityAdmin.tsx`: ora accetta `ldaps` e `starttls` senza restringersi al solo valore iniziale. Nessuna modifica ai valori persistiti, API, traduzioni visibili, database o volumi Docker. Il bundle frontend richiede verifica `tsc -b && vite build` sull’host.
