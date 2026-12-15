# xtraPEC 1.0.0 publication executor — development status

## English

This internal first-release engine complements `publisher.py`. It invokes an
adapter rather than merely predicting the next phase. The read-only entry point in `release.yaml` is proposed for protected review;
production execution remains unenrolled. No publication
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
adapter operativo anziche' limitarsi a prevedere la fase successiva. Il punto di ingresso in sola lettura in `release.yaml` e' proposto per
review protetta; l'esecuzione di produzione non e' ancora collegata. Questo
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


## Protected read-only enrollment / Collegamento protetto in sola lettura

EN: `release.yaml` provides only `qualify` (default) and `signed-preflight`.
The original maintainer, repository, exact protected stable checkout,
approval, tag-creation hold and post-merge CI checks still run first. The
protected job uses an Ubuntu 24.04 x64 hosted runner, read-only Actions,
Contents and Deployments permissions, a pinned checkout action, no persisted
Git credentials, and the existing concurrency group. Qualification checks the
actual Docker server, Compose, OpenSSL and Skopeo copy options and the concrete
GitHub read-only transport. It never uses private inputs. Signed preflight
accepts the manifest SHA256 and OCI manifest digest as data, not shell code.
Its separately enrolled environment secrets provide the input repository,
read-only GHCR and Docker Hub authfiles, independently pinned trust JSON and
maintainer public key. No credentials are enrolled by this change.

Input contract: a private GHCR data-only OCI image manifest, one regular
`bundle.zip` member in its single tar layer (compressed or uncompressed),
ordinary OCI image config, no extra manifest fields/descriptor URLs. The ZIP
contains the exact flat signed bundle accepted by the existing verifier. No
image is executed. Check the authenticated package identity and privacy and
classic GHCR `read:packages`-only scope, pin the manifest, check every blob and
safe archive member, then verify the Ed25519 signature, evidence and assets
against independent trust. Use isolated temporary storage outside Git, never
upload these bytes or credentials as public Actions artifacts. Then reread
the private staging package identity and exact source manifests, authenticated
Git tags/releases and all three destination inventories through the existing
transports. HTTP/format/permission failure or any occupied first-release
state blocks; absence is not inferred from a failed lookup. The maintainer
must separately establish Docker Hub credential scope and package access.

The offline `bundle_layout.py` helper verifies the existing signed bundle
and creates a new digest-addressed OCI layout with a gzip layer. It does
not execute an image, sign data, upload an artifact or hold credentials.
The input package is a data transport, not a second release controller or
application rebuild. Successful preflight verifies bytes and the documented
readbacks only. It does NOT prove semantic gate acceptance, live public Docs,
exclusive writer, GitHub App/tag creation enrollment, durable journal, real
public smoke, or authorization to mutate. There is deliberately no `publish`
mode, write permission, rule change or writer secret. The permanent release
path must be separately reviewed and explicitly authorized.

IT: `release.yaml` prevede soltanto `qualify` (default) e `signed-preflight`.
Restano obbligatori identita', checkout protetto stable, approvazione,
blocco creazione tag e CI post-merge esatta. Il job hosted Ubuntu 24.04 x64
usa permessi Actions, Contents e Deployments di sola lettura, checkout
pinnato senza credenziali persistenti e il lock di concorrenza esistente.
La qualifica controlla Docker server, Compose, OpenSSL, opzioni Skopeo e
trasporto GitHub reale, senza input privati. Il preflight firmato riceve
SHA256 manifest e digest OCI come dati, mai come comandi shell. I secret
dell'environment, da configurare separatamente, forniscono repository input,
authfile GHCR/Docker Hub di sola lettura, trust JSON e chiave pubblica del
manutentore indipendenti dal bundle. Questa modifica non configura secret.

Contratto input: manifest OCI in GHCR privato contenente un solo layer tar
(compresso o meno) con il solo file regolare `bundle.zip`, config OCI normale,
nessun campo aggiuntivo o URL esterno nei descriptor. Lo ZIP contiene il
bundle firmato flat esatto. Non eseguire l'immagine. Verificare identita',
privacy package e scope classico GHCR esclusivamente `read:packages`, pin del
manifest, hash dei blob e sicurezza dei membri, poi firma Ed25519, evidenze e
asset con trust indipendente. Usare storage temporaneo isolato esterno al Git,
mai caricare input privati/credenziali negli artifact pubblici. Rileggere poi
privacy dello staging, manifest sorgenti, inventario tag/release e tre
repository Docker Hub con i trasporti gia' integrati. Errori HTTP, permessi,
formato o prima release gia' occupata bloccano: nessuna assenza dedotta da
una richiesta fallita. Scope credenziali Docker Hub e accesso package da
confermare separatamente dal manutentore.

Il preparatore offline `bundle_layout.py` verifica il bundle gia' firmato
e crea un nuovo layout OCI con layer gzip identificato dal digest. Non
esegue immagini, firma dati, carica artifact o gestisce credenziali. Il
package input e' solo trasporto dati, non un secondo controller o una
nuova build applicativa. PASS verifica byte e readback nel perimetro indicato,
non l'accettazione semantica dei gate, Docs HTTPS live, writer esclusivo,
identita' GitHub App e regole creazione tag, journal durevole, smoke reale o
autorizzazione alla pubblicazione. Non esiste modalita' `publish`, permesso di
scrittura, cambio regole o secret writer. Il collegamento di produzione resta
subordinato a review e autorizzazione esplicita.

## Proposed protected writer enrollment / Collegamento writer protetto

The `publish` mode integrates the existing executor, signature verifier,
GitHub/registry transports and public runtime smoke. The other modes remain
read-only, and are deliberately limited to the original creation hold. This
change is subject to protected PR/CI review and real enrollment; it does not
activate credentials, authorize publication or qualify a live write path.

Only a manual first-attempt dispatch on the reviewed protected `stable` ref
and the approved `release-production` environment is accepted. The workflow
GITHUB_TOKEN remains read-only. The writer is a private GitHub App installed
only on the canonical repository, with Contents write, Metadata read and
Workflows write; no Administration permission. The ordinary short-lived
installation token is restricted to Contents write and Metadata read. A
separate token with Workflows write is minted only for each exact authorized
tag creation (historical workflow trees can require that permission) and
revoked immediately even on failure. Every token is checked for its exact
repository and requested permission set; the ordinary token is revoked at
closeout. Verify private
visibility in the App owner's settings during enrollment. The documented
GET /app response may omit `public`; the publisher rejects explicit non-false
values and, when absent, requires a 404 from an unauthenticated GET /apps/{slug}
with the slug returned by the authenticated endpoint. A 200, 403, other error
or ambiguous response blocks execution. This negative lookup is not a substitute
for the administrator's visibility setting. The JWT must also expose exactly
one installation, matching enrollment; the token is requested only for the
canonical repository and revoked on failed post-mint validation. The App is the sole
actor authorized for creation of `v1.0.0`, `stable` and `latest` tags. The
separate immutable-version and alias update/deletion holds and branch rules
remain active with no bypass. No other tag creation is allowed. The local
`writer_admin.py` defaults to a read-only plan; an explicit local enrollment
confirmation is required. It first creates the narrow exact creation rule,
then excludes only those refs from the global creation hold. A failure before
that second step still blocks creation of all tags. It never writes application
refs, configures secrets or publishes artifacts. The full administrator
readback is pinned separately in the environment and bound into the signed
manifest; live visible rule fields and modification timestamps are compared
throughout publication. Offset-aware modification timestamps from the admin
and read-only API views are compared as exact UTC instants (up to nine
fractional digits), not as strings. Invalid, offset-less, unsupported precision
or genuinely changed timestamps fail closed. No tolerance or rounding is used;
the signed enrollment bytes and every other protection check remain unchanged.
This does not eliminate trust in the repository owner.

Enrollment requires an existing **private** data-only GHCR input package,
separate from application staging; read-only input/staging credentials,
a distinct journal-only write-packages credential, separate read/write Docker
Hub credentials, the App private key and independently enrolled Ed25519 public
trust. The same input package retains a private OCI snapshot of every fsynced
journal record, under unique first-release tags. Each snapshot is copied back
by digest and its manifest/config/layer bytes verified **before** the next
public mutation. Populated destinations are never accepted. An existing
journal normally blocks execution. A freshly approved, controller-bound
signed preflight may include a `prior_tag_creation_failure` record only for
one completed failed first attempt with exactly four verified snapshots:
begin, verified preflight, intent for the exact tag, and blocked at that tag.
The publisher checks the previous run identity, original input digest, exact
snapshot inventory, OCI bytes and cumulative record sequence. It retains all
four snapshots and appends under the new run namespace; it never deletes or
replays an old journal or resumes any completed public mutation. A missing,
extra or altered snapshot, prior tag, release or image blocks the attempt.
Workflow concurrency plus exclusive writer attestation are required;
registry tag existence checks alone are not a distributed lock. A partial write
or journal/permission/readback failure stops, preserves evidence and requires
explicit reconciliation. Do not retry the first-release executor blindly.

The manifest must reference the exact twelve approved public assets. In
addition to the existing signed evidence contract, `docs_approval` is the
exact private Docs release-manifest JSON; `docs_https` is the exact published
site SHA256 list. The runtime verifies all 166 HTTPS files and nine denied
paths before the first public write, again before release publication, and at
closeout. `protected_execution` is the byte-identical local administrator
snapshot separately enrolled as `XTRAPEC_ENROLLMENT_JSON`.
`exclusive_writer` is the exact JSON operator attestation validated by
`gate_semantics`; its assertion is not a provider API certification of the
Docker Hub access list. `technical_review` contains `source_commit`,
`reviewer`, `decision` (`APPROVE`), `gate_evidence` (all other gate names to
signed SHA256 values), and `accepted_scope` (explicit reviewed limitations for
security, measured DR, provider acceptance, source delivery, Web attribution
and exclusive writer). Existing raw evidence remains mandatory. Neither code
nor a successful byte check supplies the maintainer's missing decisions. The
separate read-only and writer credentials are never placed in the signed input
or public artifacts; only use protected environment secrets. The final live
preflight runs within the one approved `publish` execution; no app rebuild.

IT: la modalità `publish` collega il motore esistente al workflow manuale
protetto, con GITHUB_TOKEN di sola lettura e App privata limitata al solo
repository, Contents write/Metadata read/Workflows write. Il token ordinario
richiede solo Contents write/Metadata read; il privilegio Workflows write
serve esclusivamente a un token separato per ciascuna creazione tag autorizzata,
revocato subito anche in caso di errore. Verificare la visibilita privata
nelle impostazioni dell'App durante l'enrollment. GET /app puo omettere il
campo `public`: in tal caso si richiede un HTTP 404 da GET /apps/{slug}
non autenticata, con slug ottenuto dall'API autenticata; non si presume
privata l'App, e 200, 403 o altri esiti ambigui bloccano. Il JWT deve
mostrare una sola installazione, coincidente con l'enrollment; il token
limitato al solo repository viene revocato se falliscono i controlli dopo
la sua generazione. L'enrollment locale esplicito
consente all'App soltanto la creazione dei tre tag della prima release; le
regole di immutabilità, blocco aggiornamento/eliminazione e protezione branch
restano invariate. Prima si crea la regola esatta e solo dopo si restringe
l'hold generale. Nessuna modifica alle regole live da parte del workflow.
Il journal preventivo viene scritto su package GHCR privato di input e
riscaricato per digest con verifica byte prima di ogni scrittura pubblica.
Il journal precedente blocca di norma il rilascio. Una nuova approvazione
firmata e legata al nuovo controller puo includere `prior_tag_creation_failure`
per un solo tentativo fallito prima del primo tag: quattro snapshot esatti,
identita run, digest input, byte OCI e sequenza cumulativa verificati. Si
conserva il journal originale e si aggiungono soltanto i record del nuovo run.
Nessun recupero di scritture pubbliche completate, nessuna cancellazione o
replay; qualsiasi destinazione non vuota o evidenza diversa blocca.
Niente runner self-hosted collegato al repository pubblico, nessun secret in
CI ordinaria, nessun retry/overwrite/cancellazione impliciti. Confronto
amministrativo, approvazione manifest Ed25519, 12 asset esatti, verifica
HTTPS completa, sorgenti e destinazioni, smoke pubblico prima di Latest e
alias. Il revisore attesta esplicitamente le evidenze e il perimetro misurato;
la firma non inventa un test mancante. Il publisher resta non qualificato per
la scrittura reale fino a review, CI e enrollment effettivo. Non attivare i
secret o modificare le regole prima della qualifica pertinente. In caso di
stop conservare draft, tag, digest e journal e riconciliare prima di procedere.

References: https://docs.github.com/en/rest/git/refs#create-a-reference ;
https://docs.github.com/en/rest/apps/apps ;
https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/making-a-github-app-public-or-private ;
https://docs.github.com/en/rest/repos/rules ;
https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app ;
https://docs.github.com/en/actions/reference/security/secure-use .

## First push into empty Docker Hub repositories / Prima pubblicazione su repository Docker Hub vuoti

EN: The registry can answer `404 NAME_UNKNOWN` for a pre-created public Hub repository with no tags. Only this structured error, without pagination, permits a separate authenticated Hub control-plane check: exact owner/name and public visibility, HTTP 200 on the complete tag inventory with integer count zero, empty results and no next/previous page. Every other error blocks; a previously observed nonempty registry may not disappear. The read-only transport permits only the exact Hub token-issuance POST, not any repository or tag mutation. Credentials and bearer responses are never logged. This verifies read access and emptiness, not push permission. Existing exclusive writer, immutable tags, digest, journal and approval checks remain mandatory.

IT: Il registry puo rispondere `404 NAME_UNKNOWN` per un repository Hub pubblico gia creato ma senza tag. Solo questo errore strutturato, senza paginazione, consente il controllo autenticato separato sul control plane Hub: owner/nome esatti e visibilita pubblica, HTTP 200 sull'inventario tag completo con conteggio intero zero, risultati vuoti e nessuna pagina successiva/precedente. Ogni altro errore blocca; un inventario registry gia osservato non vuoto non puo scomparire. Il trasporto in sola lettura consente esclusivamente il POST esatto di emissione del token Hub, non modifiche a repository o tag. Credenziali e risposte bearer non vengono registrate. Si verificano lettura e assenza di tag, non il diritto di push. Restano obbligatori writer esclusivo, immutabilita dei tag, digest, journal e approvazione.


## Protected publication diagnostics / Diagnostica pubblicazione protetta

EN: The protected writer emits fixed CHECK/PASS/BLOCKED phase records. Failure
records contain only an enumerated category, trusted publisher module names and
source line numbers, and (where recognized) a numeric HTTP status. No raw
exception, response, credential, filesystem path or private evidence is logged.
The original exception still stops execution; there is no fallback or automatic
retry. The App installation token is revoked even if writer inventory fails
before execution. On any failure reconcile remote state and the private journal.

IT: Il publisher emette record CHECK/PASS/BLOCKED per fasi predefinite, con
categoria, moduli e numeri di riga del solo sorgente publisher e, se riconosciuto,
stato HTTP numerico. Nessuna eccezione grezza, risposta, credenziale, percorso
privato o evidenza nei log. Nessun gate rimosso, fallback o retry automatico.
Revoca del token App anche se fallisce l'inventario iniziale del writer; in caso
di arresto riconciliare stato remoto e journal privato.

## Narrow recovery of a verified tag / Recupero circoscritto del tag verificato

EN: The original empty-state path and first-tag-failure reconciliation remain unchanged. A new signed preflight may additionally contain `prior_draft_creation_failure` only with the earlier `prior_tag_creation_failure`. The second record pins the original manifest, controller, run, bundle, all six snapshots and the annotated tag object. Verify both failed protected attempts, both private input manifests, exactly four plus six cumulative OCI snapshots, their phase sequences and the full retained journal inventory. The signed plan then permits only the existing exact annotated tag with its original approval annotation, and still requires no release (including drafts), no aliases and no destination images. Each readback, including anonymous closeout, checks the exact tag object; never recreate it. A new journal records the retained tag as verified and starts writing at draft creation. No existing draft, asset, image or alias is adopted, no general replay is permitted, and all previously established approval, CI, security, Docs, exclusive writer, scope and smoke checks remain mandatory. A mismatch stops before the next write.

IT: Restano invariati il percorso iniziale vuoto e il recupero del primo tag fallito. Il nuovo preflight firmato puo includere `prior_draft_creation_failure` soltanto insieme a `prior_tag_creation_failure`. Il secondo record vincola manifest originale, controller, run, bundle, sei snapshot e oggetto tag annotato. Si verificano entrambi i run protetti falliti, entrambi i manifest input privati, esattamente quattro piu sei snapshot OCI cumulativi, sequenze di fase e inventario completo del journal. Il piano firmato ammette soltanto il tag annotato esatto gia esistente con annotazione dell'approvazione originale, senza release (neanche draft), alias o immagini di destinazione. Ogni readback, incluso quello anonimo conclusivo, verifica l'oggetto tag esatto; non lo ricrea. Il nuovo journal registra il tag conservato come verificato e riparte dalla creazione del draft. Non adotta draft, asset, immagini o alias gia presenti, non ammette replay generico e conserva tutti i gate di approvazione, CI, sicurezza, Docs, esclusivita, scope e smoke. Ogni divergenza blocca prima della scrittura successiva.

EN: GitHub's documented historical-target workflow permission also applies to Create a release and Update a release. The protected entry mints and revokes a separate, repository-restricted Workflows-write installation token for each of those two operations, as it already does for exact tag creation. Draft creation checks the existing exact tag and absence of release; finalization verifies the complete signed draft and exact tag before PATCH. Ordinary inventory and signed asset upload still use the restricted Contents-write token. No change to installed App permissions, branch/tag rules, workflow permissions, approved image digests or public asset bytes. These rules supersede the earlier tag-only scope and empty-state-only descriptions for this specific signed recovery. Live publication is not demonstrated by synthetic tests.

IT: Il permesso GitHub documentato per i target storici con workflow diversi si applica anche a Create a release e Update a release. L'entry protetto emette e revoca un token installazione distinto, circoscritto al repository con Workflows write, per ciascuna delle due operazioni come gia per la creazione tag esatta. La creazione draft verifica il tag esatto e l'assenza di release; la finalizzazione verifica draft completo firmato e tag esatto prima della PATCH. Inventari ordinari e upload asset firmati continuano a usare il token limitato Contents write. Nessuna modifica ai permessi App installata, regole branch/tag, permessi workflow, digest approvati o byte degli allegati pubblici. Queste regole sostituiscono le descrizioni precedenti limitate al solo tag e stato iniziale vuoto per questo specifico recupero firmato. I test sintetici non attestano una pubblicazione reale.

Reference / Riferimento: https://docs.github.com/en/rest/releases/releases
