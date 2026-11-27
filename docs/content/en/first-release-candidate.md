# Preparing the first release

This is a 0.8.2 (REV2) candidate, not a published version. The maintainer may manually run `candidate.yaml` in the private repository after CI passes for the exact commit. The AMD64 runner builds API, web and PostgreSQL 17 using resolved base digests, performs an isolated synthetic fresh-install smoke test, verifies health, version and schema and retains the exact images in a private archive together with evidence. It never pushes to registries, creates tags or releases, or deploys any existing installation. Image IDs in the archive are not remote manifest digests. Do not rebuild for promotion; private staging, digest verification, full QA, security, disaster recovery, approvals and live documentation gate remain mandatory. Retain the archive securely before its expiry. Candidate build success is not release approval. Do not expose private artifacts or logs. Official Compose and env assets will be attached to the approved release.

The first import preserves the REV2 license and behavior; only whitespace normalization, project documentation and CI tooling are separate changes.

The repository contains only the current candidate manuals and active tooling. The full Alembic migration chain and regression tests remain intact. Earlier internal development versions are archived separately and are not supported public releases.

## Explicit CI dispatch

From the private repository run `gh workflow run ci.yaml --ref develop -R fdm91github/xtrapec`. Check `gh run list -R fdm91github/xtrapec --workflow ci.yaml --branch develop`. CI must succeed on the exact commit before starting `candidate.yaml`. No automatic publication.

The frontend job sets `NODE_PATH` to `frontend/node_modules` after `npm ci`. A preflight checks the root-resolved TypeScript path and version against the lockfile; no global installation is required. If it fails, fix CI and rerun it on the new commit without skipping checks.

The PostgreSQL smoke test generates a masked ephemeral encryption key for its isolated CI database and validates it before Alembic. Migration 032 must reject missing or invalid keys; never use live installation keys or databases.

Footer layout tests verify rendered item coordinates, including wrapped lines, rather than Chromium-specific CSS serialization (`flex-end` or `flow-end`). A negative control detects deliberately incorrect alignment. Application layout and CSS are unchanged.

PWA installability is checked using full Chromium with a disposable non-incognito profile, removed on completion even after failure. The CDP check must succeed; no installability error is ignored. Service-worker, API, offline and reconnection tests remain mandatory.
