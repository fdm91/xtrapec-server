#!/usr/bin/env bash
# Lockfile preflight for the local build host; never starts/stops Portainer services.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v python3 >/dev/null || { echo '[XtraPEC] python3 missing' >&2; exit 1; }
TARGET=frontend/package-lock.json
# Root manifest, lockfile and complete resolved package graph are required.
validate() {
  python3 - "$1" <<'PY_LOCK'
import json, pathlib, sys
p = json.loads(pathlib.Path('frontend/package.json').read_text())
lock = json.loads(pathlib.Path(sys.argv[1]).read_text())
root = lock.get('packages', {}).get('')
if not isinstance(root, dict) or lock.get('lockfileVersion') not in (2,3):
    sys.exit('Invalid npm lockfile format')
for k in ('name','dependencies','devDependencies'):
    if p.get(k, {}) != root.get(k, {}):
        sys.exit('Manifest dependency mismatch: '+k)
if not isinstance(lock.get('packages'), dict) or len(lock['packages']) < 2:
    sys.exit('Incomplete npm lockfile: missing resolved packages')
if sys.argv[1] == 'frontend/package-lock.json' and root.get('version') != p.get('version'):
    sys.exit('Lockfile version does not match beta.26')
PY_LOCK
}
if [[ -s "$TARGET" ]]; then
  validate "$TARGET" || { echo '[XtraPEC] Existing lockfile invalid: no changes made.' >&2; exit 2; }
  echo '[XtraPEC] Validated existing npm lockfile.'
  exit 0
fi
# Prefer a previous fully resolved lockfile, preserving resolved integrity hashes.
for candidate in "../XtraPEC_v0.3.0-beta.25/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.24/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.23/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.22/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.21/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.20/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.19/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.18/frontend/package-lock.json" "../XtraPEC_v0.3.0-beta.17/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.16/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.15/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.14/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.13/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.12/frontend/package-lock.json"   "../XtraPEC_v0.3.0-beta.11/frontend/package-lock.json"; do
  if [[ -s "$candidate" ]] && validate "$candidate"; then
    python3 - "$candidate" <<'PY_COPY'
import json, pathlib, sys
p = json.loads(pathlib.Path('frontend/package.json').read_text())
lock = json.loads(pathlib.Path(sys.argv[1]).read_text())
lock['version'] = p['version']
lock['packages']['']['version'] = p['version']
target = pathlib.Path('frontend/package-lock.json')
with target.open('x') as out:
    json.dump(lock, out, ensure_ascii=False, indent=2)
    out.write('\n')
PY_COPY
    validate "$TARGET"
    echo '[XtraPEC] Dependency-validated npm lockfile copied from a previous local beta.'
    exit 0
  fi
done
# No reusable lockfile is installed. Generate using an isolated Node container,
# writing only the frontend lockfile and not changing any application containers.
command -v docker >/dev/null || { echo '[XtraPEC] Docker required to bootstrap npm lockfile.' >&2; exit 2; }
echo '[XtraPEC] Generating npm lockfile via Node 22 on the build host...'
docker run --rm   -v "$ROOT/frontend:/workspace" -w /workspace node:22-alpine   npm install --package-lock-only --ignore-scripts --no-audit --no-fund
[[ -s "$TARGET" ]] || { echo '[XtraPEC] npm did not create package-lock.json' >&2; exit 2; }
validate "$TARGET"
echo '[XtraPEC] npm lockfile validated. Commit it to the official source/repository for reproducibility.'
