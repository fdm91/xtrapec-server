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

### Aggiornamento raccolta sorgenti e avvisi (04/12/2026)

Per la candidata privata server 0.8.3 sono stati predisposti quattro archivi locali di sorgenti, relativi a 82 revisioni Alpine runtime/ereditate, 238 moduli Go collegati, ulteriori input Go di build e sorgenti Python/nativi selezionati. Superata la ricompilazione isolata di rclone con libreria LGPL-3.0 modificata. Un supplemento versionato conserva 504 testi originali (728 riferimenti) byte per byte; il testo MIT upstream esatto di http_ece 1.2.1 è incluso separatamente, gli avvisi et_xmlfile/openpyxl nel supplemento. Nessuna modifica runtime o release pubblica. Gli archivi e gli avvisi devono essere riconciliati con gli artefatti esatti della prima stable 1.0.0 e resi effettivamente accessibili ai destinatari ove richiesto; revisione degli avvisi nativi/embedded e consegna finale ancora aperte.

### Source and notice collection update (2026-12-04)

The 0.8.3 private server candidate now has four locally staged source archives covering 82 exact Alpine runtime/inherited recipe revisions, 238 linked Go modules, retained additional Go build inputs and selected Python/native sources. The isolated rclone rebuild with a modified LGPL-3.0 library passed. A versioned supplemental collection preserves 504 original notice files (728 references) byte-for-byte; the exact upstream http_ece 1.2.1 MIT text is included separately, and et_xmlfile/openpyxl notices are in the supplement. No runtime change or public release. The source archives and notices must be reconciled against the exact first stable 1.0.0 artifacts and actually made available to recipients where required; native/embedded notice review and release delivery remain open.

## 1.0.0 — reconciliation pending / riconciliazione pendente

The previous versioned collection and corresponding-source archives are inputs to, not approval of, 1.0.0. Reconcile all final image SBOMs and inherited layers against exact sources and notices, including the SQLite 3.54.1-r0 security refresh and embedded native libraries. Verify reproducible source/relink delivery and actual access before redistribution. No new dependencies are introduced by version alignment.

La raccolta e gli archivi sorgenti precedenti sono input, non approvazione della 1.0.0. Riconciliare SBOM e layer ereditati con sorgenti/avvisi esatti, incluso l'aggiornamento SQLite 3.54.1-r0 e le librerie native incorporate. Verificare consegna e accessibilità di sorgenti e istruzioni di ricompilazione/ricombinazione prima della redistribuzione. L'allineamento versione non aggiunge dipendenze.

## 1.0.0 — rclone security-input delta / Delta di sicurezza rclone

Aggiornamento sicurezza rclone 1.0.0: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) usa Go 1.27.5, x/net 0.64.0 e x/crypto 0.60.0 per correggere CVE-2026-97044, 97047, 97048, 97049, 97050 e 97053. La qualifica privata del solo input ha verificato il delta esatto dei moduli, govulncheck sul sorgente e sul binario, Trivy e smoke isolato. Restano invariati i provider, il formato backup, le API, lo schema, la configurazione e le stringhe IT/EN. La build finale deve verificare il binario e la licenza installati, inventario Go, SBOM, scansioni complete e i percorsi backup/restore interessati. Conservare il precedente input e le evidenze; non distribuire candidate private. Licenze e sorgenti corrispondenti del nuovo input, inclusa la ricompilazione/ricombinazione ove richiesta, restano da riconciliare prima della pubblicazione.

rclone 1.0.0 security update: rclone 1.76.0 (`v1.76.0-xtrapec.lab3`) uses Go 1.27.5, x/net 0.64.0 and x/crypto 0.60.0 to address CVE-2026-97044, 97047, 97048, 97049, 97050 and 97053. Private input-only qualification verified the exact module delta, source and binary govulncheck, Trivy and isolated smoke. Providers, backup format, APIs, schema, configuration and Italian/English strings are unchanged. The final build must verify the installed binary and license, Go inventory, SBOM, full scans and affected backup/restore paths. Retain the prior input and evidence; do not distribute private candidates. Reconciliation of licenses and corresponding sources for the new input, including rebuild/relink where required, remains a publication gate.

La licenza originale di rclone è invariata. I testi di licenza, i sorgenti Go e i moduli aggiornati devono corrispondere alle versioni effettivamente collegate e il pacchetto di sorgenti deve essere accessibile ai destinatari come richiesto. Gli archivi storici non sono prova di conformità del nuovo binario.

The original rclone license is unchanged. License texts, Go sources and updated module sources must match the linked versions, and the corresponding-source package must be made accessible to recipients where required. Historical archives are not redistribution approval for the new binary.
