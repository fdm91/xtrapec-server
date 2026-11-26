> **Stato corrente — beta.29 candidata (25/11/2026):** regressione backend e smoke PostgreSQL isolato beta.28 superati; i finding HIGH/CRITICAL residui bloccano la pubblicazione. Hardening beta.29 nei sorgenti, build e collaudo pendenti. Vedere [sicurezza](sicurezza.md) e [roadmap](roadmap.md). Le annotazioni precedenti sono storiche.
> PostgreSQL full passed for beta.27; image security gate remains blocked. Beta.28 is a candidate, not deployment approval.

# Requisiti di sistema e dimensionamento

XtraPEC è distribuito tramite Docker Compose. Le indicazioni si riferiscono a un host Linux dedicato, con PostgreSQL, API, web e un worker combinato. Risorse del reverse proxy, sistema operativo, eventuali altri stack e backup vanno considerate separatamente. Preferire SSD/NVMe, architettura amd64 o un'altra architettura effettivamente collaudata, Docker Engine con Compose v2, HTTPS e storage persistente per database, EML e backup. Evitare di compilare immagini o svolgere benchmark intensivi sulla macchina produttiva se le risorse non sono sufficienti.

## Profili iniziali

| Profilo | Caselle PEC | Messaggi totali archiviati | Utenti attivi contemporaneamente (ipotesi) | vCPU | RAM host | SSD disponibile iniziale* |
|---|---:|---:|---:|---:|---:|---:|
| Personale / prova | 1–2 | fino a 5.000 | 1–2 | 2 | 2–4 GiB | 25–40 GiB |
| Piccolo ufficio | 3–10 | fino a 50.000 | 2–10 | 4 | 4–8 GiB | 80–150 GiB |
| Azienda | 11–20 | fino a 100.000 | 10–25 | 4–8 | 8–16 GiB | 150–300 GiB |
| Archivio esteso | 21–50+ | fino a 500.000 o oltre | 25–50+ | 8–16+ | 16–32+ GiB | 500 GiB–1 TiB+ |

*Stime di partenza per un carico moderato, non limiti garantiti né risultati misurati. Considerare il profilo più impegnativo fra numero di caselle, archivio e utenti. Lo spazio va verificato con le dimensioni effettive, il tasso di crescita e i backup. Un'installazione più piccola può funzionare con risorse inferiori e una più intensiva può richiedere molto di più.*

**Evidenza disponibile (25/11/2026):** l'autore riferisce che un VPS IONOS da 2 vCPU e 2 GB di RAM gestisce bene una casella e 23 messaggi. Non è un benchmark strumentato né una validazione per 5.000 messaggi. Il test sintetico SQLite precedente su 500.000 metadati non dimostra il dimensionamento PostgreSQL. I profili superiori verranno aggiornati dopo il test PostgreSQL smoke/full e misure di CPU, RAM, I/O e tempi di risposta.

## Spazio disco e crescita

Stimare lo spazio EML a partire dalla dimensione media reale dei messaggi completi, allegati e ricevute inclusi. Esempio: 20 caselle con 5.000 messaggi ciascuna corrispondono a 100.000 messaggi; a 500 kB medi sono circa 50 GB di soli EML (unità decimali). Aggiungere database, indici, WAL, log, crescita prevista e spazio temporaneo necessario a backup, verifica e ripristino. Una copia indipendente remota non elimina lo spazio di staging locale richiesto durante la creazione/verifica. Misurare i volumi dopo la prima importazione; mantenere almeno il 25–30% di margine operativo, aumentando la riserva quando si eseguono backup o migrazioni. Non dimensionare il disco solo dal numero di PEC.

## Verifica in esercizio

Controllare utilizzo RAM e swap, CPU, latenza disco, crescita PostgreSQL/EML, durata dei cicli IMAP, età dell'ultimo controllo delle caselle, latenza p95 delle operazioni, coda invii/notifiche e spazio libero. Prima sincronizzazione, importazioni, allegati voluminosi, ricerche, audit e backup possono produrre picchi simultanei. Partire con un solo worker combinato; non abilitare worker concorrenti distribuiti senza collaudo specifico. Per benchmark e build su un host separato, usare risorse adeguate; non eseguire il test full sull'istanza da 2 GB in esercizio.

Le risorse indicate non costituiscono uno SLA. Repository previsto: https://github.com/fdm91github/xtrapec (non ancora pubblicato).

**Collaudo PostgreSQL full beta.27 (25/11/2026):** 500.000 metadati, 15.000 utenti sintetici e quattro lettori; p95 cursore 628 ms, offset 914 ms, full-text 6.821 ms. Superate migrazioni, isolamento ACL, clone campione e perdita connessione. Nessuna misura di consumo risorse né di traffico HTTP; non modificare le raccomandazioni hardware sulla sola base di questo test.
