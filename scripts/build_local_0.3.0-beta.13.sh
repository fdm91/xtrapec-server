#!/usr/bin/env bash
# XtraPEC pinned local images for the existing Portainer Docker Engine.
# Build only: no stack changes, no secrets, no prune, no push.
# CI runs the bilingual/docs/branding checks; Docker runs tsc and Vite in its build stage.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v docker >/dev/null || { echo 'Docker is required' >&2; exit 1; }
[[ -f backend/Dockerfile && -f frontend/Dockerfile ]] || { echo 'Run from XtraPEC source root' >&2; exit 1; }
[[ "$(python3 -c 'import json;print(json.load(open("frontend/package.json"))["version"])')" == '0.3.0-beta.13' ]] || { echo 'Incorrect version' >&2; exit 1; }
if [[ ! -s frontend/package-lock.json ]]; then
  echo 'frontend/package-lock.json missing: run npm install --package-lock-only on the build host and record it in the release source before building' >&2
  exit 2
fi
printf '[XtraPEC] Building backend 0.3.0-beta.13...\n'
docker build --memory=768m --memory-swap=1536m -t xtrapec-api:0.3.0-beta.13 ./backend
printf '[XtraPEC] Building frontend 0.3.0-beta.13 (tsc + Vite)...\n'
docker build --memory=1024m --memory-swap=2048m -t xtrapec-web:0.3.0-beta.13 ./frontend
docker run --rm --entrypoint python xtrapec-api:0.3.0-beta.13 -c 'import ldap3, webauthn, openpyxl, app.main; print("[XtraPEC] API dependencies import OK")'
printf '[XtraPEC] Images built, existing stack unchanged.\n'
docker image inspect xtrapec-api:0.3.0-beta.13 xtrapec-web:0.3.0-beta.13 --format '{{.RepoTags}} {{.Id}}'
