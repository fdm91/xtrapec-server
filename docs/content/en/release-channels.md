# Versions, tags and channels

## Interpret tags

| GitHub tag | Exact Docker tag | Alias | Destination |
|---|---|---|---|
| vX.Y.Z-alpha.N | X.Y.Z-alpha.N | alpha | initial tests |
| vX.Y.Z-beta.N | X.Y.Z-beta.N | beta | functional testing |
| vX.Y.Z-rc.N | X.Y.Z-rc.N | rc | final candidate/staging |
| vX.Y.Z | X.Y.Z | stable, latest | approved stable release |

These are planned distribution channels, not evidence images already exist. Exact version is immutable; alpha/beta/rc never production. `latest` and `stable` will point to latest approved stable. Production Compose must use exact **digests** from verified published manifest, not mutable aliases. Local QA builds are not GitHub releases.

The first public release, 1.0.0, is planned to use exactly three Docker Hub repositories: `fdm91/xtrapec-api` (API, migrator and worker), `fdm91/xtrapec-web` (web interface) and `fdm91/xtrapec-postgres` (integrated PostgreSQL). No fourth repository or monolithic image is planned. Each component's exact tag must remain immutable and match the approved digest. For each component, `stable` and `latest` must resolve to the same manifest as the verified stable release and may be updated only after the release is published and verified. Tag availability has not yet been established. For external PostgreSQL, follow the approved Compose variant; do not arbitrarily replace the integrated database image. This distribution decision does not change historical versions or authorize publication.

## Install an approved version

1. Open matching GitHub release (project repository when published) and exact manual. Verify platform compatibility and migration path. Download manifest and checksum; validate signature/attestation if distributed.
2. Copy API, web and PostgreSQL references from architecture-specific manifest. Format example, not real digest: `fdm91/xtrapec-api@sha256:<manifest-digest>`. Local Docker image ID is not a remote manifest digest.
3. Acquire only approved images: `docker pull EXACT_REFERENCE` individually; compare `docker image inspect EXACT_REFERENCE --format '{{json .RepoDigests}}'`. If registry is not public or tag missing, stop. Private candidates use loaded QA images with verified identity. No indiscriminate pulls.
4. Set `XTRAPEC_API_IMAGE`, `XTRAPEC_WEB_IMAGE` and integrated DB `XTRAPEC_POSTGRES_IMAGE`. Preserve DB major, volumes and keys on upgrade; follow [upgrade](upgrade.md). Tag alone is not rollback.

## In-app update checking

This version supports only `UPDATE_CHANNEL=latest` or `stable`. Empty `UPDATE_IMAGE_NAMESPACE` means unconfigured; `UPDATE_AUTO_CHECK` controls background checks (new template false). Once official repositories operate, use verified namespace and stable for production. Checker reads Docker Hub metadata and matches both API/web repositories for architecture; it does not install updates. `inconsistent` or `unavailable` does not mean an update can be installed: do not force pull or switch channel, compare manifest and release notes. Prerelease aliases are not options of the current checker. Select docs for actually installed version, not latest channel.

## Example version choice and upgrade

Production should keep an immutable approved version reference, not a floating alias. An administrator evaluating an RC creates a separate staging stack with test DB/volumes and keys. Verify matching API/web release manifest, schema, notes and documentation. Never mix stable API with beta web. If checker reports a newer release, compare tag and notes, acquire approved artifacts and plan backup, test restore and migration; it is not a deployment order. Current checker supports only `latest`/`stable` channels. Alpha/beta/rc aliases describe distribution contract, not new GUI options. There are no approved public image references for candidates in this guide: do not try invented pulls.

## REV2 identifier

The app version is 0.8.2. REV2 distinguishes the second unpublished candidate package, not a Docker alias or selectable channel. Do not publish `0.8.2-rev2` or promote `stable/latest` without the approved release process. Check the app footer and compare manifest and digests.

## Release publication (maintainer)

Release 1.0.0 has been published with the three planned images and stable/latest aliases. For subsequent releases, after CI, QA, security review and preparation of exact artifacts, the maintainer runs `bash scripts/release.sh /path/to/manifest.json` from the qualified checkout. The command uses local GitHub, Git, Skopeo and Docker Compose tools; it validates the manifest, preserves immutable tags and digests, resumes interrupted publication after reconciliation and promotes aliases only after public verification. It performs no deployment, requires no dedicated approval workflow and does not change the in-app update checker. A move to official PostgreSQL requires a separately qualified candidate; 1.0.0 remains unchanged.

For pull request CI, `refs/heads/stable` identifies the integration branch and `refs/tags/stable` the published release's Git alias. They can point to different commits: the change contract compares the explicit base branch, not the tag. Mandatory documentation and IT/EN review checks remain unchanged.
