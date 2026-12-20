# XtraPEC Server 1.2.0

## Italiano

La verifica degli aggiornamenti è periodica e attiva per impostazione iniziale. Il footer amministrativo mostra la versione installata e quella pubblica quando è disponibile un aggiornamento. Il dettaglio include la documentazione di upgrade e un promemoria per creare e verificare il backup.

La scansione antivirus locale opzionale usa ClamAV tramite socket Unix privato. Quando è attiva, protegge anteprime, download, upload e invii. La sincronizzazione rimane indipendente. Le anteprime HTML sono passive. Vedi la [guida amministrativa](docs/ADMIN_1.2.0.md).

Per una minaccia rilevata, **Mostra comunque** consente agli amministratori autorizzati di leggere il corpo in solo testo. Gli accessi sono registrati, mentre HTML, allegati ed EML restano in quarantena. Il README descrive il kit 1.2.0 e il percorso di aggiornamento dalla 1.1.0.

Il gateway Android resta configurabile per installazione. Il collaudo su dispositivo fisico è separato dal collaudo server.

## English

Periodic update checks are enabled by default. The administrative footer shows installed and published versions when an update is available. The details link to upgrade documentation and remind administrators to create and verify a backup.

Optional local antivirus scanning uses ClamAV through a private Unix socket. When enabled, it protects previews, downloads, uploads and outbound mail. Synchronization remains independent. HTML previews are passive. See the [administration guide](docs/ADMIN_1.2.0.md#english).

For a detected threat, **Show anyway** gives authorized administrators an audited plain-text view. HTML, attachments and EML remain quarantined. The README documents the 1.2.0 kit and the upgrade path from 1.1.0.

Android gateways remain installation-owned. Physical device acceptance is separate from server testing.
