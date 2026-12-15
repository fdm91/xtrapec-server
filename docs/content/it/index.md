# Indice della documentazione

XtraPEC è una piattaforma self-hosted per consultare, organizzare, assegnare e inviare posta elettronica certificata. Il server sincronizza le caselle dei provider e conserva un archivio locale; non sostituisce il provider PEC né un servizio di conservazione digitale a norma.

## Licenze, responsabilità e indipendenza

XtraPEC è un progetto software indipendente per la gestione di caselle PEC. Non è un gestore PEC, un prestatore di servizi fiduciari qualificato o un servizio di conservazione digitale a norma. Non è affiliato, sponsorizzato, approvato, autorizzato o gestito da XPEC, Xtranet o altri titolari di marchi, denominazioni o prodotti omonimi o simili. I marchi e le denominazioni di terzi appartengono ai rispettivi titolari; eventuali riferimenti sono esclusivamente identificativi e non implicano approvazione, associazione o concessione di diritti sui marchi.

Il codice originale del progetto è offerto secondo la licenza MIT. I componenti di terzi restano soggetti alle rispettive licenze e avvisi. **IL SOFTWARE È FORNITO "COSÌ COM'È", SENZA GARANZIE DI ALCUN TIPO**, espresse o implicite, comprese commerciabilità, idoneità a uno scopo particolare e non violazione di diritti altrui. Nei limiti consentiti dalla legge applicabile, gli autori e i titolari dei diritti non rispondono di pretese, danni o altre responsabilità derivanti dal software, dal suo uso o da altre operazioni relative ad esso. Nessuna garanzia di disponibilità, integrità, sicurezza, consegna dei messaggi o conformità normativa è prestata. L'utilizzatore deve verificare l'idoneità dell'installazione, custodire i dati e i backup e rispettare gli obblighi applicabili e le condizioni del proprio gestore PEC. Restano impregiudicati i diritti e le responsabilità inderogabili per legge.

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

## Licenze dei componenti di terzi

Il codice originale resta sotto licenza MIT; la raccolta preliminare dei testi e degli avvisi dei componenti terzi è descritta nel [repository ufficiale](https://github.com/fdm91/xtrapec-server). Le condizioni di redistribuzione, incluse le eventuali fonti corrispondenti richieste, devono essere verificate per gli artefatti esatti prima del rilascio. Nessuna approvazione è implicita.

### Raccolta per 0.8.3 (03/12/2026)

Acquisiti i testi root dei 238 moduli Go, le licenze dei sei pacchetti npm runtime e gli avvisi installati Python/Nginx. La raccolta versionata conserva 328 testi distinti e inventari con mapping a componenti/versioni. Il modulo LGPL-3.0 `cloudsoda/sddl` incorporato staticamente in rclone richiede sorgenti e istruzioni di ricompilazione/ricombinazione. La verifica di altri sorgenti corrispondenti e delle licenze native/di sistema resta da completare; raccolta non equivalente a conformità di redistribuzione. Nessuna modifica runtime.
