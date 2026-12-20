# Local releases / Rilasci locali

The sole maintainer publishes from the trusted non-root build host. CI and
GitGuardian are mandatory; no environment approval, GitHub App, hosted writer,
private OCI journal, controller enrollment, or new signing round is needed.
The old hosted publisher is retained in Git history, not in the active code.
This tooling does not deploy or build images and does not change repository rules.

## Procedure / Procedura

1. Merge the qualified release source into protected `stable` through the usual
   PR and required checks. Freeze that exact commit, build and test the exact
   images, complete security review, licensing/source delivery, QA/DR, bilingual
   documentation and HTTPS verification. Record the actual evidence and its limits.
2. In a private directory **outside** Git, prepare `manifest.json`, the evidence
   files and `assets/` with the original release files and `SHA256SUMS.txt`.
   The manifest is a checksum inventory of already verified inputs, not an
   automatic certification of the evidence. Never put secrets in it.
3. Use a clean checkout of this repository with `origin` at the canonical GitHub
   HTTPS URL, a local authenticated `gh` session, Git, Python 3.11+, Skopeo, curl,
   and a rootless Docker daemon with Compose. The qualified commit must be in the
   checkout. Run `bash scripts/release.sh /path/to/manifest.json --check` if a
   read-only local-input/CI check is useful. Then run the same command **without**
   `--check` to authorize publication. The command prompts for Docker Hub login;
   GHCR login is needed only for images not already present at the exact digest.
   Use existing minimum-scope registry credentials. Do not pass tokens on the
   command line or store them in the candidate directory.
4. The command retains or creates the exact annotated version tag, retains or
   creates the draft, uploads only absent assets, copies immutable OCI digests,
   runs an anonymous rootless synthetic smoke, publishes the draft and verifies
   every public asset and channel alias. Stable updates `stable` and `latest`;
   alpha/beta/rc update only their own channel. No overwrite of an exact version,
   no force push to branches, no production deployment. Git moving aliases use
   atomic push with exact leases. Registry alias writes are serialized locally;
   do not run a second publisher on another machine.
5. If interrupted, inspect the reported phase and remote state; rerun the same
   manifest after reconciliation. Existing matching objects are reused. The
   local smoke receipt can be reused for the unchanged manifest. A mismatching
   tag, image, asset, or unrecognized prior alias blocks; do not delete or change
   it to make the script pass. A new candidate requires a new version. Preserve
   the private `publish.log` and `public-smoke.json` with the acceptance dossier.
   Publication is complete only at `PASS_PUBLIC_RELEASE_<version>`.

IT: integrare prima il sorgente esatto in `stable` tramite PR e CI obbligatorie;
congelare build e digest, completare QA, Trivy e revisione dei finding, DR,
licenze/sorgenti e documentazione HTTPS IT/EN. Preparare una cartella privata
fuori dal checkout con manifest, evidenze originali e allegati. Avviare il solo
comando `bash scripts/release.sh /percorso/manifest.json` dalla sessione `gh`
personale del manutentore. `--check` verifica input e CI senza pubblicare; non
attesta lo smoke o la disponibilità dei registry. Nessuna App, nuova firma o
approvazione Actions. Si riutilizzano gli elementi remoti identici; in caso di
errore riconciliare e riprendere dallo stesso manifest, non ricostruire o
cancellare release/tag. Gli alias vengono promossi dopo lo smoke e la verifica
degli allegati pubblici. I log privati e la ricevuta dello smoke restano nel
dossier. Nessun deploy automatico o modifica alle protezioni.

## Manifest contract / Contratto manifest

Use JSON with these fields (actual values, never placeholders in a real run):

- `version`: SemVer without `v`, optional `-alpha.N`, `-beta.N`, `-rc.N`.
- `commit`: exact 40-character source commit; optional `ci_commit` is the protected
  stable merge commit if it has exactly the same Git tree and contains the source.
  `ci_run`: successful push run ID of `.github/workflows/ci.yaml` for stable. The merged PR's required
  GitGuardian check is verified independently.
- `images`: `api`, `web`, optionally `postgres`; each has `source` (existing
  `ghcr.io/fdm91/<package>@sha256:<digest>`), `digest` (exact OCI index/manifest),
  and `platform_digest` (exact linux/amd64 child, equal to digest for a single
  manifest). The private staging package must already be correctly configured.
- When the official PostgreSQL image replaces the custom image, omit `postgres`
  and provide `database` with `ref` (`docker.io/library/postgres@sha256:<digest>`),
  `digest`, `platform_digest`. It is only pulled and tested, never republished.
  The actual migration to this topology still requires product qualification.
- `schema`: expected Alembic revision. Smoke checks PG 17 and application version.
- `assets`: exact flat filename-to-SHA256 map (hex without prefix), including
  `RELEASE_NOTES.md`, `SHA256SUMS.txt`, `xtrapec-<version>-installation.zip`,
  notices and SBOM ZIPs; include all required corresponding-source archives.
  `SHA256SUMS.txt` covers every other asset, with standard sha256sum format.
  Include `upgrade-manifest.json` only after QA verifies the upgrade edges
  it declares. Use the qualified linux/amd64 image digests, Alembic revision
  and PostgreSQL major in the target release record. Publisher validation
  uses the Server's upgrade graph rules and compares the target with the
  release manifest. Checksum and public readback cover this asset as well.
  The installation ZIP must contain the actual `portainer.integrated.preflight.yaml`
  with exact published image references and no worker. No private manifest or
  evidence is uploaded. The isolated smoke uses synthetic secrets, separate
  project/volumes and internal networks, no published host ports or real data.
- `evidence`: six keys `qa`, `security`, `docs`, `licenses`, `dr`, `provenance`,
  each with `status: "PASS"`, `file` (flat basename relative to manifest), and
  `sha256` (hex). The maintainer verifies the actual evidence before running;
  the publisher checks identity, completeness and integrity, not the substantive
  content of a security review or legal decision. Existing valid evidence can
  be referenced without regeneration.
- `security_valid_until`: actual offset-aware validity time of the security
  review. If the candidate is not yet public and the evidence expires, refresh
  only that evidence, not the build. A previously published exact candidate may
  finish administrative closeout using its retained smoke receipt.

IT: i campi descrivono gli input reali già qualificati, non un nuovo processo
approvativo. `images` contiene i soli container distribuiti dal progetto;
`database` è il riferimento ufficiale quando applicabile. Le evidenze devono
essere già state valutate nel loro perimetro, con rischi residui e limiti.
Lo script non certifica un report solo perché esiste. Conservare una sola
candidata completa e le prove originali per rollback e riproducibilità.

The 1.0.0 release and its historical controller are immutable. Do not use this
new publisher to re-release 1.0.0; the new path will be exercised end-to-end
with the next genuinely qualified candidate. CI uses synthetic unit tests only.

## WSL

Esegui `bash scripts/publish-wsl.sh /percorso/manifest.json` dalla checkout canonica dopo collaudo e integrazione protetta. Il dossier identifica commit, digest, documenti ed evidenze approvate. Lo script ricava il run CI di stable se manca, dopo aver verificato che stable contiene il commit candidato e ha lo stesso albero Git. `--check` convalida gli input senza pubblicare. Se il dossier include la directory privata `oci/`, lo script può caricare gli archivi esatti nel registro privato dopo aver verificato CI e digest. La CLI richiede `gh api --slurp`. Il publisher richiede le autenticazioni dei registri al terminale. In caso di errore, verifica lo stato remoto e riprendi con lo stesso manifest.

From the canonical checkout after acceptance and protected integration, run `bash scripts/publish-wsl.sh /path/to/manifest.json`. The dossier identifies the commit, digests, documents and approved evidence. When the stable CI run is omitted, the script resolves it after verifying stable contains the candidate commit and its tree matches. Use `--check` for read-only validation. If the dossier includes a private `oci/` directory, the command can stage the exact images in the private registry after CI and digest checks. GitHub CLI must support `gh api --slurp`. Registry authentication is interactive. After a failure, reconcile remote state and resume with the same manifest.
