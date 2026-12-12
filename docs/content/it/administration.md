# Amministrazione

## Flusso di configurazione consigliato

1. Verifica modalità, versione, schema e stato dei servizi. Non configurare utenti o caselle su un database di test copiato senza anonimizzazione.
2. Definisci sicurezza globale, autenticazione forte e durata sessioni; prepara un secondo metodo di recupero amministrativo.
3. Crea caselle, testa IMAP/SMTP e seleziona lo stato storico. Configura gruppi e ruoli per casella prima di assegnare messaggi.
4. Imposta directory, notifiche, quote, firme, branding e regole solo se necessarie. I parametri infrastrutturali restano nel Compose.
5. Avvia sincronizzazione su una casella di test, prova i profili non amministrativi, controlla audit e backup.

## Dove trovare le impostazioni

| Area | Operazioni |
|---|---|
| Caselle PEC | Credenziali, test, stato, cartelle, archivio |
| Utenti e gruppi | Identità locali e directory, grant, ruoli PEC |
| Amministrazione | LDAP, SMTP di sistema, sessioni, sicurezza, campagne, backup, monitoraggio, audit |
| Etichette e regole | Automazioni per casella e smistamento |
| Preferenze | Impostazioni personali, lingua, tema, notifiche, firme consentite |

Salva le impostazioni nella rispettiva sezione; non assumere che un test salvi o che un salvataggio testi il provider. Dopo modifiche sensibili verifica audit e sessione con account di prova. Vedi [caselle](mailboxes.md), [identità](identity.md), [autenticazione](auth.md) e [monitoraggio](monitoring.md).


## Modalità e onboarding
Aziendale: utenti locali o LDAP, gruppi, ruoli, permessi per casella, workflow condiviso o controllato. Privato: solo identità locali, owner globale e account operatori associati ciascuno a una singola casella libera; LDAP, gruppi, ruoli personalizzati, smistamento, impersona, token e campagne non disponibili. L'owner può amministrare tutte le caselle: non è isolamento dall'amministratore o dal server. La scelta è permanente, non cancellare i volumi per modificarla.

## Caselle PEC
1. Aprire **Caselle PEC**, aggiungere una casella e impostare nome, indirizzo, server/porta IMAP e SMTP, TLS e credenziali specifici del provider. Usare certificati validi. Non presumere che tutti i gestori abbiano identiche porte o password applicative.
2. Configurare cartella primaria e cartelle aggiuntive/Sent, eventuale archivio separato, policy di import storico: tutte gestite, fino a una data inclusa, oppure nessuna. Controllare quota e prima sincronizzazione prima di abilitare più caselle. Il confine storico usa UIDVALIDITY/UIDNEXT e INTERNALDATE; non equivale alla data mostrata nel testo del messaggio.
3. In aziendale scegliere accesso totale (concesso a tutti gli autorizzati) o controllato (assegnazioni secondo ACL), impostare autorizzazioni individuali e di gruppo. Dare solo i permessi necessari; verificare con account di prova.
4. Modificare o rinominare senza cancellare lo storico. Sospendere sync per manutenzione; nascondere nella propria panoramica è una preferenza, non revoca diritti né stop IMAP. Disattivazione e cancellazione definitiva sono distinte: prima di cancellare verificare dipendenze, conservazione, backup e obblighi. Non usare SQL per eliminare archivi.

## Impostazioni amministrative
Controllare personalizzazione/tema e logo, permessi composizione, policy MFA, password e sessioni, notifiche, syslog, audit, integrazioni, aggiornamenti e backup. Salvare esplicitamente in fondo alle sezioni. Verificare le impostazioni effettive con utenti non admin. Non confondere l'abilitazione di una feature con il suo collaudo su provider reali.

## Monitoraggio
Esaminare salute servizi, quota, errori sync, heartbeat, spazio storage e ultima operazione backup. Gli indicatori di presenza si basano su sessione/heartbeat, non sono monitoraggio in tempo reale. Errori e quote sono visibili solo secondo autorizzazioni. Il report prima sync copre la cartella primaria, non dimostra il completamento di ogni archivio. Consultare [troubleshooting](troubleshooting.md).

## Riferimenti operativi

[Configurazione iniziale amministratore](admin-sequence.md) · [Indice campi e controlli amministrativi](parameter-index.md)

## Gestire modifiche senza interrompere il servizio

Classifica prima la modifica. Una preferenza personale (tema, lingua) non richiede redeploy. Un'impostazione persistente (LDAP, notifiche, ruoli) richiede salvataggio, rilettura e prova con account separato; non cambiare contemporaneamente più policy di autenticazione. Un cambio infrastrutturale (DB, volume, chiave, immagine) richiede finestra, preflight, backup e piano di rollback. Non usare la GUI per nascondere una casella che deve essere disattivata: nascondimento non revoca accessi; sospendere sync conserva lo storico. L'eliminazione definitiva è un'azione distinta e deve essere preceduta da verifica di conservazione, backup e autorizzazione.

Prima di modificare casella controllata, esporta privatamente un riepilogo delle assegnazioni e grant pertinenti (senza corpi PEC). Definisci account ammessi e negati e verifica entrambe le condizioni dopo salvataggio. Se la modifica coinvolge LDAP, verifica BaseDN, membership e login senza disabilitare mancanti durante il primo test. Se coinvolge backup, prova restore prima di abilitare schedulazione. Per system mail e notifiche, verifica canale ed evento senza produrre invii reali ripetuti. In caso di errore verifica [monitoraggio](monitoring.md) e [troubleshooting](troubleshooting.md); non effettuare reset massivi o cancellazioni per eliminare una singola anomalia.
