# Indice della documentazione

XtraPEC è una piattaforma self-hosted per consultare, organizzare, assegnare e inviare posta elettronica certificata. Il server sincronizza le caselle dei provider e conserva un archivio locale; non sostituisce il provider PEC né un servizio di conservazione digitale a norma.

## Scegli il tuo percorso

- **Sistemista:** parti da [requisiti](requirements.md), [Docker Compose](installation.md) o [Portainer](portainer.md), poi configura [HTTPS](proxy.md), [database](external-db.md) e [backup](backup.md).
- **Amministratore:** configura [caselle](mailboxes.md), [identità e permessi](identity.md), [MFA](auth.md), [LDAP](ldap.md), [regole](workflow.md) e [notifiche](notifications.md).
- **Operatore:** consulta [posta](inbox.md), [composizione](send.md), [ricevute](receipts.md), [assegnazioni](collaboration.md) e [campagne](campaigns.md).
- **Integratore:** leggi [architettura](architecture.md), [API](api.md), [endpoint](endpoints.md), [sicurezza](security.md) e [collaudo](acceptance.md).

## Edizioni e versioni

XtraPEC consente un'installazione privata o aziendale. La scelta iniziale va effettuata prima di configurare utenti e caselle. Non riconvertire un database esistente cambiando variabili o riavviando il wizard. Il portale ufficiale mantiene separati i manuali per versione; la versione di questa pagina è 0.8.2 (REV2), schema `036_rule_run_reports`.

Il portale contiene documentazione di versioni candidate: verifica lo stato mostrato nel banner e nelle [note di versione](release-notes.md). Nessuna immagine pubblicata è implicita in questa guida. Non usare dati reali o esposizione pubblica prima della relativa approvazione.

[Scelta infrastruttura](deployment-path.md) · [Sequenza amministratore](admin-sequence.md) · [Indice parametri](parameter-index.md) · [Canali e tag](release-channels.md)

## Manuali per attività

Se sei un nuovo operatore, inizia dal [tutorial completo](operator.md), poi [accesso](operator-access.md), [ricerca](inbox.md), [lettore](operator-reader.md), [composizione](send.md), [bozze](operator-drafts.md) e [ricevute](receipts.md). Chi organizza una casella aziendale deve leggere anche [collaborazione](collaboration.md) e [campagne](campaigns.md). Per chi amministra un nuovo server il percorso è [scelta infrastruttura](deployment-path.md), [requisiti](requirements.md), [configurazione iniziale](admin-sequence.md), [collaudo produzione](production-checklist.md) e [disaster recovery](recovery.md). In caso di problema consultare [assistenza operatore](operator-support.md) oppure [diagnostica amministrativa](troubleshooting.md). I percorsi si riferiscono esclusivamente alla versione selezionata.


[Preparazione della prima release](first-release-candidate.md) · [Portale ufficiale](https://docs.xtrapec.it/)
