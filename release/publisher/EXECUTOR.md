# xtraPEC 1.0.0 publication executor — development status

## English

This internal first-release engine complements `publisher.py`. It invokes an
adapter rather than merely predicting the next phase. It is not enrolled in
`release.yaml`: the protected workflow remains read-only. No publication
credentials, rule changes, production dispatch, or real publication are part of
this development increment. The application version and frozen image source
remain unchanged.

The existing Ed25519 verifier authenticates the exact manifest and evidence
bytes. The live adapter must separately verify their semantics, live HTTPS
Docs, exact protected execution and approval, exclusive writer, destination
immutability, and source registry identity and contents. A signed PASS does
not itself establish those facts. The signed asset inventory must explicitly
contain `RELEASE_NOTES.md`; private gate evidence and promotion plans must not
be uploaded. Public release assets need disclosure and license review.

The engine requires a fresh, empty first-release state. It creates the exact
annotated Git tag at the frozen source, a draft with signed notes, and uploads
only signed assets; it rereads remote state after each operation. It copies the
three exact registry digests from private staging, then requires anonymous
fresh-pull and isolated public runtime smoke before publishing the draft as
Latest. It verifies anonymous release/assets and exact manifests before
creating the two Git and six OCI channel aliases; it reads back both alias
families. The Skopeo transport primitive preserves manifest digests, uses
separate restricted authfiles and never embeds a password in arguments or
logs. It does not establish writer authorization or remote readback itself.

Every attempted mutation has a durable private write-ahead record. A drift,
expired approval, ambiguous remote response, partial write or failed readback
stops the sequence. No overwrite, automatic retry, deletion, or implicit
resume is allowed. Existing exact tags are not reused by this first-run
engine, even if identical. Recovery requires authenticated reconciliation,
explicit fresh approval and a separately reviewed recovery procedure. Registry
writes are not an atomic distributed transaction: exclusive-writer enforcement
and durable evidence remain required.

Qualification to date: synthetic adapter and subprocess tests only. The
remaining work is the authenticated GitHub/registry adapter, actual smoke
harness integration, protected enrollment and restricted tag-creation identity,
separately approved and tested without enabling ordinary CI writes. Current
tag creation hold and all publication gates remain unchanged. No production
executor is qualified and no release is authorized.

## Italiano

Questo motore interno della prima release affianca `publisher.py`. Invoca un
adapter operativo anziche' limitarsi a prevedere la fase successiva. Non e'
collegato a `release.yaml`: il workflow protetto rimane in sola lettura. Questo
incremento non introduce credenziali, modifiche alle regole, dispatch di
produzione o pubblicazioni reali. Versione applicativa e sorgente congelato
delle immagini rimangono invariati.

Il verifier Ed25519 esistente autentica manifest e byte delle evidenze. L'adapter
reale deve verificare separatamente il significato delle prove, le Docs HTTPS,
il contesto e l'approvazione protetti, l'esclusivita' del writer, l'immutabilita'
delle destinazioni e l'identita' e contenuto del registry sorgente. Un PASS
firmato non dimostra da solo tali condizioni. L'inventario firmato degli asset
deve includere esplicitamente `RELEASE_NOTES.md`; non caricare evidenze private
o piani di promozione. Gli asset pubblici richiedono review di divulgazione e
licenze.

Il motore richiede uno stato iniziale vuoto della prima release. Crea il tag
Git annotato esatto sul sorgente congelato, il draft con note firmate e carica
solo gli asset firmati; rilegge lo stato remoto dopo ogni operazione. Copia i
tre digest esatti dallo staging privato, richiede fresh pull anonimo e smoke
runtime pubblico isolato prima di pubblicare il draft come Latest. Verifica
release/asset anonimi e manifest esatti prima dei due alias Git e dei sei alias
OCI; rilegge entrambe le famiglie di alias. Il trasporto Skopeo conserva i
digest, usa authfile distinti e protetti e non inserisce password in argomenti
o log. Da solo non dimostra autorizzazione del writer o readback remoto.

Ogni tentativo di scrittura ha una registrazione preventiva durevole e privata.
Drift, approvazione scaduta, risposta ambigua, scrittura parziale o readback
fallito arrestano la sequenza. Nessuna sovrascrittura, retry automatico,
cancellazione o ripresa implicita. Il motore iniziale non riutilizza tag esatti
gia' presenti, anche se identici. Il recupero richiede riconciliazione
autenticata, nuova approvazione esplicita e procedura revisionata separatamente.
Le scritture registry non sono una transazione distribuita atomica: restano
obbligatori writer esclusivo ed evidenze durevoli.

Qualifica attuale: soltanto test sintetici dell'adapter e del subprocess.
Restano adapter autenticato GitHub/registry, integrazione smoke reale,
collegamento protetto e identita' limitata per la creazione dei tag, da
approvare e collaudare separatamente senza abilitare scritture nella CI
ordinaria. Il blocco creazione tag e tutti i gate di pubblicazione restano
invariati. Nessun executor di produzione qualificato e nessuna autorizzazione
alla release.

## Transport and public smoke review / Review trasporto e smoke pubblico

EN: `transport.py` implements creation-only GitHub ref and release API calls,
streamed signed asset uploads, anonymous asset byte verification, authenticated
OCI tag enumeration and raw manifest validation. It uses HEAD readbacks of
immutable digests to avoid redundant pull requests. The private source is
resolved from the exact pinned runtime evidence, not from repository metadata
or a caller-selected registry. `public_smoke.py` reuses the already qualified
integrated-preflight sequence with anonymous digest pulls on a clean protected
hosted runner, the signed installation ZIP, frozen preflight inputs, exact
configuration and ordered DiffIDs. It still requires the exact runtime OCI
manifest descriptor from Docker; actual hosted engine compatibility is not
assumed. Neither module is an entry point or grants authorization. Enrollment
must implement the real protected guard (including admin-visible settings,
exclusive writer, current gate semantics, private input transport, durable
journal and explicit approval); the current tag-creation hold remains active.
No live writes, real registry calls, public smoke or workflow dispatch are
claimed by these synthetic transport and smoke tests.

IT: `transport.py` implementa chiamate API GitHub di sola creazione per tag e
release, upload degli asset firmati in streaming, verifica anonima dei byte,
inventario OCI autenticato e verifica dei manifest raw. Rilegge i digest via HEAD
per evitare pull ridondanti. Il registry sorgente privato deriva dalle evidenze
runtime esatte, non da una destinazione arbitraria. `public_smoke.py` riusa la
sequenza preflight integrata gia' qualificata, con pull anonimi per digest su
runner hosted protetto e vuoto, ZIP di installazione firmato, input congelati,
configurazione e DiffID ordinati esatti. Richiede ancora il descrittore OCI
runtime esatto di Docker; la compatibilita' del motore hosted va collaudata.
Nessun modulo costituisce un entry point o autorizza scritture. Il collegamento
al workflow richiede il guard protetto effettivo (impostazioni amministrative,
writer esclusivo, semantica dei gate, consegna privata degli input, journal
durevole e approvazione esplicita); il blocco creazione tag resta attivo. I test
sintetici non attestano scritture reali, registry pubblico, smoke o dispatch.

Protocol references / Riferimenti: https://docs.github.com/en/rest/git/tags ,
https://docs.github.com/en/rest/releases , https://docs.docker.com/reference/api/registry/latest/ ,
https://docs.docker.com/reference/api/registry/auth/ ,
https://docs.docker.com/docker-hub/usage/pulls/ .
