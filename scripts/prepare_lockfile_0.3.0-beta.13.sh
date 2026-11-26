#!/usr/bin/env bash
# Build-host only, reproducible copy of the previously generated npm lockfile.
# Never touches running containers, databases, EML or Portainer.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [[ -s frontend/package-lock.json ]]; then
  echo '[XtraPEC] Lockfile already exists; verify with npm ci during Docker build.'
  exit 0
fi
CANDIDATES=()
if [[ $# -gt 0 ]]; then
  CANDIDATES+=("$1")
else
  CANDIDATES+=("../XtraPEC_v0.3.0-beta.12/frontend/package-lock.json")
  CANDIDATES+=("../XtraPEC_v0.3.0-beta.11/frontend/package-lock.json")
fi
for candidate in "${CANDIDATES[@]}"; do
  if [[ -s "$candidate" ]]; then
    python3 - "$candidate" <<'PY'
import sys, json, pathlib, os
source = pathlib.Path(sys.argv[1])
package = json.loads(pathlib.Path('frontend/package.json').read_text())
lock = json.loads(source.read_text())
root = lock.get('packages', {}).get('')
if not isinstance(root, dict) or lock.get('lockfileVersion') not in (2,3):
    raise SystemExit('Incompatible or missing npm package-lock metadata: no changes made')
if (root.get('name') != package.get('name') or
    root.get('dependencies', {}) != package.get('dependencies', {}) or
    root.get('devDependencies', {}) != package.get('devDependencies', {})):
    raise SystemExit('Dependency graph changed: cannot reuse prior lockfile safely')
# App version is metadata only, not a dependency resolution change.
root['version'] = package['version']
lock['version'] = package['version']
target = pathlib.Path('frontend/package-lock.json')
if target.exists():
    raise SystemExit('Refusing to overwrite existing lockfile')
# Exclusive atomic create; chmod 0644 for source packaging.
with target.open('x') as output:
    json.dump(lock, output, indent=2, ensure_ascii=False)
    output.write('\n')
print('[XtraPEC] Reused dependency-verified lockfile from prior build: '+str(source))
PY
    echo '[XtraPEC] Build validation will use npm ci; save this lockfile in release source.'
    exit 0
  fi
done
echo '[XtraPEC] No reusable lockfile. Generate it once with Node.js 22:' >&2
echo '  docker run --rm -v "$PWD/frontend:/workspace" -w /workspace node:22-alpine npm install --package-lock-only --ignore-scripts --no-audit --no-fund' >&2
exit 2
