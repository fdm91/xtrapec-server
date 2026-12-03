# Third-party notices / Avvisi relativi ai componenti terzi

**PRE-RELEASE — incomplete / PRIMA DEL RILASCIO — incompleto.**

## English

XtraPEC original code is provided under the MIT license. Third-party code, libraries, tools, images and assets are not relicensed by the project. Their original terms govern their respective contents. The upstream texts currently prepared for the planned 0.8.3 release, with source references and Git blob identities, are in [LICENSES](LICENSES/README.md).

The proposed server distribution includes independent system tools and libraries and a separately executed rclone binary. Rclone is based on upstream 1.76.0, with a project-specific Go dependency-lock update; the standard Go library and every linked dependency retain their respective license obligations. The proposed gateway also contains a rebuilt gRPC/BoringSSL component with a targeted upstream security backport. The license of a top-level project does not cover every embedded library by itself.

Before redistribution, the exact released artifacts must have a verified inventory of component versions, original license and copyright notices, applicable exceptions and any required NOTICE files, including transitive and embedded native dependencies, inherited container layers and frontend bundles. Where required by GPL/LGPL/MPL or other terms, provide complete corresponding source, applicable patches and build/relink instructions, with durable source availability to recipients on the applicable terms and without additional restrictions. Preserve any mandatory source and reverse-engineering rights. Reference license texts alone do not satisfy these duties.

No public redistribution approval is asserted by this preliminary document. Any final source-availability instructions must identify the exact released components and verified accessible source bundles; no current source offer is made here.

## Italiano

Il codice originale XtraPEC è distribuito secondo la licenza MIT. Codice, librerie, programmi, immagini e asset di terzi non vengono rilicenziati dal progetto. Valgono le condizioni dei rispettivi titolari. In [LICENSES](LICENSES/README.md) sono conservati i testi upstream iniziali per la futura 0.8.3, con riferimenti alle versioni e ai blob Git.

La distribuzione server prevista comprende programmi e librerie di sistema indipendenti e un binario rclone eseguito separatamente. Rclone deriva dalla versione upstream 1.76.0 con aggiornamento dei lock Go specifico del progetto; la libreria standard Go e ogni dipendenza collegata mantengono i rispettivi obblighi di licenza. Il gateway candidato include inoltre gRPC/BoringSSL ricompilato con backport di sicurezza upstream circoscritto. La licenza del progetto principale non copre automaticamente ogni libreria incorporata.

Prima della redistribuzione occorre verificare per gli artefatti esatti inventario/versioni, licenze originali, attribuzioni, eccezioni e avvisi NOTICE richiesti, inclusi dipendenze transitive/native, layer container ereditati e bundle frontend. Quando richiesto da GPL/LGPL/MPL o altre condizioni, rendere disponibili i sorgenti corrispondenti completi, le patch e le istruzioni di compilazione/ricombinazione applicabili, garantendo accesso durevole ai destinatari secondo le condizioni previste e senza restrizioni aggiuntive. Preservare i diritti inderogabili previsti dalle licenze, incluso il reverse engineering nei casi applicabili. I soli testi di riferimento non assolvono tali obblighi.

Questa raccolta preliminare non attesta l'autorizzazione alla redistribuzione pubblica. Le istruzioni definitive per i sorgenti devono identificare i componenti effettivamente rilasciati e gli archivi accessibili verificati; questo documento non costituisce una promessa di disponibilità dei sorgenti.

## 0.8.3 collection / Raccolta 0.8.3

See [the versioned collection](LICENSES/0.8.3/README.md) for the actual collected texts and exact inventory. / Consultare la raccolta versionata per i testi effettivi e l'inventario.

### Raccolta per 0.8.3 (03/12/2026)

Acquisiti i testi root dei 238 moduli Go, le licenze dei sei pacchetti npm runtime e gli avvisi installati Python/Nginx. La raccolta versionata conserva 328 testi distinti e inventari con mapping a componenti/versioni. Il modulo LGPL-3.0 `cloudsoda/sddl` incorporato staticamente in rclone richiede sorgenti e istruzioni di ricompilazione/ricombinazione. La verifica di altri sorgenti corrispondenti e delle licenze native/di sistema resta da completare; raccolta non equivalente a conformità di redistribuzione. Nessuna modifica runtime.

### Collection for 0.8.3 (2026-12-03)

Collected root license texts of 238 Go modules, all six npm runtime package notices, and installed Python/Nginx notices. The versioned collection retains 328 distinct texts and component/version inventories. LGPL-3.0 `cloudsoda/sddl` statically linked into rclone requires corresponding source and rebuild/relink instructions. Other corresponding-source and native/system license obligations remain to be completed; collection is not redistribution approval. No runtime change.
