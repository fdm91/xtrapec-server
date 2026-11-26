#!/usr/bin/env bash
# Resolve actual npm registry metadata in an isolated directory; never invent a lockfile.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
command -v python3 >/dev/null
TARGET=frontend/package-lock.json
validate() {
  python3 - "$1" <<'PY_LOCK'
import json, pathlib, sys
p=json.loads(pathlib.Path('frontend/package.json').read_text())
lock=json.loads(pathlib.Path(sys.argv[1]).read_text()); root=lock.get('packages',{}).get('')
if not isinstance(root,dict) or lock.get('lockfileVersion') not in (2,3) or lock.get('version')!=p['version']:
    sys.exit('Invalid lockfile or version')
for k in ('name','version','dependencies','devDependencies'):
    if p.get(k,{})!=root.get(k,{}): sys.exit('Manifest mismatch: '+k)
for k,v in {**p['dependencies'],**p['devDependencies']}.items():
    if lock['packages'].get('node_modules/'+k,{}).get('version')!=v: sys.exit('Missing exact package: '+k)
for name,entry in lock['packages'].items():
    if name and (not entry.get('version') or not entry.get('resolved','').startswith('https://registry.npmjs.org/') or not entry.get('integrity')):
        sys.exit('Unresolved or non-registry dependency: '+name)
print('Resolved graph: %d entries'% (len(lock['packages'])-1))
PY_LOCK
}
if [[ -e "$TARGET" ]]; then
  validate "$TARGET" || { echo 'Existing lockfile invalid; no replacement performed.' >&2; exit 2; }
else
  command -v docker >/dev/null || { echo 'Docker required to resolve the lockfile on an Internet-enabled build host.' >&2; exit 2; }
  temp=$(mktemp -d "$ROOT/frontend/.lock-XXXXXXXX")
  trap 'rm -rf -- "$temp"' EXIT
  cp frontend/package.json "$temp/package.json"
  docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e npm_config_cache=/tmp/npm-cache -v "$temp:/workspace" -w /workspace node:22-alpine npm install --package-lock-only --ignore-scripts --no-audit --no-fund --registry=https://registry.npmjs.org
  validate "$temp/package-lock.json"
  # Atomic no-clobber link on the same filesystem.
  ln "$temp/package-lock.json" "$TARGET"
fi
sha256sum "$TARGET"
echo 'Keep the exact package-lock.json with the source; npm ci and audit must pass before release.'
