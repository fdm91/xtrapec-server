#!/usr/bin/env bash
# Beta28 QA REV2: repeat regression and gather applicability evidence.
# No deploy, no live database, no production mounts, no application rebuild.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
export QA_LOW_MEMORY="${QA_LOW_MEMORY:-1}"
command -v docker >/dev/null; command -v python3 >/dev/null
version=0.3.0-beta.28
api="xtrapec-api:$version"
web="xtrapec-web:$version"
pg="xtrapec-postgres-qa:$version"
api_id=sha256:28f73ab5eb6799aebb762ad588e7f824afcaccd6a6af3088b19def738e6b66fc
web_id=sha256:8891077f26076305f332cf54a0f7c781caab380937e5b2fb05c6f750e0d1c167
pg_id=sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73
for pair in "$api=$api_id" "$web=$web_id" "$pg=$pg_id"; do
  tag=${pair%%=*}; expected=${pair#*=}
  actual=$(docker image inspect --format '{{.Id}}' "$tag")
  [[ "$actual" == "$expected" ]] || { printf 'BLOCKED: image changed / immagine diversa: %s\n' "$tag" >&2; exit 2; }
  printf '%s %s\n' "$tag" "$actual"
done
printf '%s  %s\n' 1f548a3d39318c669f7e29e31e07fc81eca9b363f569251da5e2554f9d7f1c88 frontend/package-lock.json | sha256sum -c -
printf '%s  %s\n' 32624e118bddb5cabe1eb61a84aa4617b5a82ee9b315ec472b903d314fe58502 backend/tests/test_identity_roles_health_030b16.py | sha256sum -c -
source scripts/qa_resources_030b28.sh
out=$(mktemp -d "$PWD/qa-residual-XXXXXXXX")
scratch=$(mktemp -d)
runner="xtrapec-qa:beta28-residual-$(python3 -c 'import secrets; print(secrets.token_hex(6))')"
cleanup(){ docker image rm "$runner" >/dev/null 2>&1 || true; rm -rf -- "$scratch"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf 'Evidence / Evidenze: %s\n' "$out"
printf '%s\n' "$api $api_id" "$web $web_id" "$pg $pg_id" > "$out/candidate-images.txt"
date -u +%FT%TZ > "$out/checked-at.txt"
sha256sum backend/tests/test_identity_roles_health_030b16.py frontend/package-lock.json > "$out/input-sha256.txt"
failed=0
run_check(){
  local label=$1 rc=0; shift
  printf '\n=== %s ===\n' "$label"
  "$@" > "$out/$label.log" 2>&1 || rc=$?
  printf '%s exit=%s\n' "$label" "$rc" | tee -a "$out/status.txt"
  if ((rc)); then failed=1; tail -n 30 "$out/$label.log"; fi
}
# Test-only image. The candidate images are not modified or retagged.
if printf 'FROM xtrapec-api:0.3.0-beta.28\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' | docker build "${qa_build_args[@]}" -t "$runner" -f - "$scratch" > "$out/runner-build.log" 2>&1; then
  run_check backend docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$PWD/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests
  tail -n 10 "$out/backend.log"
else
  printf 'runner-build exit=1\n' >> "$out/status.txt"; failed=1; tail -n 30 "$out/runner-build.log"
fi
docker image rm "$runner" >/dev/null 2>&1 || true
# Distinguish installed runtime distributions from bundled/wheel/SBOM evidence.
cat > "$scratch/python-inventory.py" <<'PY'
from importlib import metadata, util
from pathlib import Path
import json, sysconfig, zipfile
root=Path(sysconfig.get_path('stdlib'))
pure=Path(sysconfig.get_path('purelib'))
print('stdlib:',root,'site-packages:',pure)
for name in ('pip','setuptools','wheel'):
    try:
        d=metadata.distribution(name)
        print('distribution',name,d.version,d.locate_file(''))
    except metadata.PackageNotFoundError:
        print('distribution',name,'NOT INSTALLED')
    spec=util.find_spec(name)
    print('import path',name,spec.origin if spec else 'NOT IMPORTABLE')
for base in {root,pure}:
    for p in sorted(base.rglob('*setuptools*')):
        print('matching path:',p)
    for p in sorted(base.rglob('vendor.txt')):
        if 'pip' in p.parts:
            for line in p.read_text(errors='replace').splitlines():
                if 'setuptools' in line.lower(): print('vendor manifest:',p,line)
for p in sorted((root/'ensurepip'/'_bundled').glob('*.whl')):
    print('ensurepip wheel:',p.name)
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            if 'setuptools' in n.lower() and n.endswith('/METADATA'):
                print('nested metadata:',n)
print('Inventory only; not an applicability verdict.')
PY
chmod 0444 "$scratch/python-inventory.py"
run_check python-inventory docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$scratch/python-inventory.py:/qa-inventory.py:ro" --entrypoint python "$api_id" /qa-inventory.py
# Refresh only disposable container package indices, NOT the installed host or image.
run_check debian-policy docker run --rm "${qa_run_args[@]}" --security-opt no-new-privileges --user 0:0 --entrypoint /bin/sh "$api_id" -ec 'cat /etc/os-release; apt-get -o Acquire::Retries=1 -o APT::Update::Error-Mode=any update; apt-cache policy bsdutils libacl1 libblkid1 liblastlog2-2 libmount1 libncursesw6 libsmartcols1 libsqlite3-0 libssl3t64 libsystemd0 libtinfo6 libudev1 libuuid1 login mount ncurses-base ncurses-bin openssl openssl-provider-legacy perl-base util-linux; apt-get -s upgrade'
run_check alpine-policy docker run --rm "${qa_run_args[@]}" --security-opt no-new-privileges --user 0:0 --entrypoint /bin/sh "$pg_id" -ec 'cat /etc/alpine-release; postgres --version; gosu --version; apk info -v libxml2; apk update; apk policy libxml2; apk upgrade --simulate'
# Extract only the binary from the exact scanned image. No running DB, no volume access.
if docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint /bin/cat "$pg_id" /usr/local/bin/gosu > "$scratch/gosu"; then
  chmod 0444 "$scratch/gosu"
  sha256sum "$scratch/gosu" | sed 's@  .*@  gosu@' > "$out/gosu-sha256.txt"
  if [[ "${QA_GOVULNCHECK:-1}" == 1 ]]; then
    # Official Go image, exact tool version; keep all results even on nonzero exit.
    go_tag=golang:1.27.4-alpine
    if docker pull "$go_tag" > "$out/go-pull.log" 2>&1; then
      go_id=$(docker image inspect --format '{{.Id}}' "$go_tag")
      docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$go_tag" > "$out/go-image.txt"
      run_check govulncheck docker run --rm "${qa_scan_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e CGO_ENABLED=0 -e GOTOOLCHAIN=local -e GOFLAGS=-p=1 -e GOMAXPROCS=1 -e GOMEMLIMIT=384MiB -v "$scratch/gosu:/qa/gosu:ro" --entrypoint /bin/sh "$go_id" -ec 'go version; go version -m /qa/gosu; go install golang.org/x/vuln/cmd/govulncheck@v1.10.0; /go/bin/govulncheck -version; /go/bin/govulncheck -mode binary /qa/gosu'
    else
      failed=1; printf 'go-pull exit=1\n' >> "$out/status.txt"
    fi
  else
    failed=1; printf 'govulncheck SKIPPED (not a pass)\n' >> "$out/status.txt"
  fi
else
  failed=1; printf 'gosu-extract exit=1\n' >> "$out/status.txt"
fi
printf '\nEvidence / Evidenze: %s\n' "$out"
printf 'The original Trivy HIGH/CRITICAL gate remains BLOCKED. Manual review required; no deployment.\n'
(( failed == 0 )) || exit 1
