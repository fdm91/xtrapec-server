> **RC6 (sviluppo):** [Regole, ricerca, notifiche e recupero account](recupero-account-040rc6.md). Schema 029, recupero con verifica protetta, pubblicazione non approvata. Le precedenti indicazioni sono storiche ove incompatibili.

## Beta.25

X e Elimina tutte rimuovono dal pannello solo le notifiche proprie autorizzate, pagine 25 e conteggi completi. Non annullano email o Web Push già accodati. Fallimenti backup sono requisito futuro con notifica globale admin/email.

> **Aggiornamento beta.19:** [tema, integrazioni, campagne e limiti di collaudo](integrazioni-030b19.md). Le descrizioni di beta precedenti restano storiche se confliggenti.

### Beta.12: utenti, quote e preferenze (24/11/2026)

- In **Utenti e gruppi > Elenco utenti**, aprire **Azioni** su una riga per **Modifica**, **Permessi**, **Disattiva** o **Riattiva**. **Permessi** apre un modal con le autorizzazioni per singola casella. Le identità LDAP rimangono amministrate dalla directory. L'owner non si può disattivare.
- L'autenticazione forte mostrata nel modal è quella **effettiva**: l'utente normale è facoltativo senza policy, l'amministratore ha sempre un fattore forte e le policy possono imporre TOTP, passkey o entrambi a utenti/gruppi.
- In **Amministrazione > Quote e spazio caselle PEC**, **Verifica quote IMAP** richiede al worker l'aggiornamento del provider (stati in attesa/verifica/supportato/non supportato/errore). Le card casella mostrano l'ultimo snapshot, non una quota stimata. Il pulsante non opera se il worker non viene eseguito.
- La configurazione **SMTP e notifiche** contiene solo impostazioni operative essenziali. Ogni utente decide in **Preferenze** quali email ricevere (nuove PEC, assegnazioni, errori, soglie quota), poi abilita/disabilita email nuove PEC e assegnazioni per ciascuna PEC autorizzata; le impostazioni globali di invio del sistema prevalgono.
- Quando una PEC è ad accesso controllato, le email dei messaggi arrivano solo ai veri assegnatari con accesso. **Segna tutte come lette** in Notifiche modifica solo quelle visibili e autorizzate. Gli originali EML non cambiano.
- **Stato:** beta.12 preparata e verificata localmente su SQLite, non testata su provider/VM PostgreSQL o nel browser; non deployata automaticamente.


---

> **Aggiornamento 0.3.0-beta.9 (24/11/2026):** moduli opzionali IMAP Sent/archivi, assegnazioni multiple a utenti/gruppi, SMTP amministrativo, quote e protezioni LDAP nei sorgenti. Consultare [Operazioni aziendali beta.9](operazioni-aziendali-030b9.md) per comportamento, API, sicurezza e limiti. **Sorgenti non distribuiti; test reali ancora necessari.**

# Notifiche applicative (v0.2.0)

Nell'header il centro notifiche mostra nuove PEC, assegnazioni e errori di sincronizzazione delle caselle a cui l'utente ha accesso.

- In modalità condivisa notifiche ai lettori autorizzati.
- In modalità controllata notifiche ai manager e agli eventuali assegnatari autorizzati.
- Un cambio di permessi blocca l'accesso alle vecchie notifiche non più autorizzate anche al momento della lettura.
- Dalle preferenze personali è possibile disabilitare notifiche per nuovi messaggi o errori.
- Centro notifiche aggiornato con polling applicativo ogni minuto, senza servizi terzi.

**Non ancora supportato:** browser Web Push e invio avvisi via SMTP/Exchange/Microsoft 365 Graph. Nessuna variabile SMTP/Graph aggiuntiva necessaria in questa release.
