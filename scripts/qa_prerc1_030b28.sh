#!/usr/bin/env bash
# Targeted pre-RC1 QA only. No Compose, production mounts, tags or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
command -v docker >/dev/null; command -v python3 >/dev/null
export QA_LOW_MEMORY=${QA_LOW_MEMORY:-1}
source scripts/qa_resources_030b28.sh
api=xtrapec-api:0.3.0-beta.28
web=xtrapec-web:0.3.0-beta.28
pg=xtrapec-postgres-qa:0.3.0-beta.28
api_id=sha256:28f73ab5eb6799aebb762ad588e7f824afcaccd6a6af3088b19def738e6b66fc
web_id=sha256:8891077f26076305f332cf54a0f7c781caab380937e5b2fb05c6f750e0d1c167
pg_id=sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73
for pair in "$api=$api_id" "$web=$web_id" "$pg=$pg_id"; do
  [[ $(docker image inspect --format '{{.Id}}' "${pair%%=*}") == "${pair#*=}" ]] || { echo "BLOCKED: unexpected image ${pair%%=*}" >&2; exit 2; }
done
sha256sum -c QA_REV2_SHA256SUMS.txt
sha256sum -c QA_PRERC1_SHA256SUMS.txt
# Confirm the original test source before running it against a changed DB image.
printf '%s  %s\n' '421dd4ea3bc0db31ddc0bafd58ad8b1f605bbb1bdaf3684a0d465c299e18815b' scripts/qa_pg_030b28.py 'ea808a4930be8dc33653454d899e253db3c682390ff0e6673bb7be3aab9b36e0' backend/tests/test_postgres_locks_030b24.py '1f548a3d39318c669f7e29e31e07fc81eca9b363f569251da5e2554f9d7f1c88' frontend/package-lock.json | sha256sum -c -
out=$(mktemp -d "$PWD/qa-prerc1-XXXXXXXX")
scratch=$(mktemp -d)
finish(){
  local rc=$?; trap - EXIT
  rm -rf -- "$scratch"
  printf 'release_gate=BLOCKED (existing API findings; no waiver)\nrunner_exit=%s\n' "$rc" >> "$out/status.txt"
  python3 - "$out" <<'PY'
import pathlib, sys, zipfile
p=pathlib.Path(sys.argv[1]); zpath=p.with_suffix('.zip')
with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(p.rglob('*')):
        if f.is_file() and not f.is_symlink() and f.suffix != '.dump':
            z.write(f,f.relative_to(p.parent))
print('Evidence ZIP / ZIP evidenze:',zpath)
PY
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT; trap 'exit 143' TERM
printf 'Evidence / Evidenze: %s\n' "$out"
printf '%s\n' "$api $api_id" "$web $web_id" "$pg $pg_id" > "$out/baseline-images.txt"
date -u +%FT%TZ > "$out/checked-at.txt"
free -m > "$out/host-memory-before.txt" || true
df -h "$PWD" > "$out/disk-before.txt"
# Check actual runtime code rather than only an SBOM vendor manifest.
if docker run --rm -i --network none --read-only "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint python "$api_id" - > "$out/api-runtime.log" 2>&1 <<'PY'
import importlib.util, importlib.metadata, pathlib, shutil, sqlite3, ssl, subprocess, sys
import pip
vendor=pathlib.Path(pip.__file__).parent/'_vendor'
print('pip',pip.__version__,'vendor',vendor)
for n in ['setuptools','pip._vendor.setuptools','pip._vendor.pkg_resources','pip._vendor.setuptools.package_index']:
    try: s=importlib.util.find_spec(n); print(n, s.origin if s else 'NOT IMPORTABLE')
    except (ModuleNotFoundError, ImportError, AttributeError): print(n,'NOT IMPORTABLE')
for p in sorted(vendor.iterdir()):
    if 'setuptools' in p.name or 'pkg_resources' in p.name: print('actual vendor entry',p)
for n in ('setuptools','pkg_resources'):
    try: print('dist',n,importlib.metadata.version(n))
    except importlib.metadata.PackageNotFoundError: print('dist',n,'NOT INSTALLED')
for n in ['mount','umount','nsenter','login','infocmp','systemd-homed','homectl','perl','openssl']:
    print('binary',n,shutil.which(n))
for p in ('/usr/lib/systemd/systemd-homed','/lib/systemd/systemd-homed'):
    print('path',p,pathlib.Path(p).exists())
if shutil.which('perl'):
    p=subprocess.run(['perl','-MArchive::Tar','-e','print $Archive::Tar::VERSION'],capture_output=True,text=True,timeout=10)
    print('Perl Archive::Tar:',p.returncode,p.stdout,p.stderr)
print('ssl:',ssl.OPENSSL_VERSION,'sqlite:',sqlite3.sqlite_version)
with sqlite3.connect(':memory:') as c: print('SQLite build options:',[r[0] for r in c.execute('PRAGMA compile_options')])
print('Inventory only. No vulnerability waiver.')
PY
then echo 'api-runtime exit=0' | tee -a "$out/status.txt"; else echo 'api-runtime exit=1' | tee -a "$out/status.txt"; exit 2; fi
# Build a separate QA-only PostgreSQL derivative; preserve entrypoint/user and original tags.
pg_user=$(docker image inspect --format '{{.Config.User}}' "$pg_id")
case "$pg_user" in ''|root|0|0:0|root:root) ;; *) echo 'BLOCKED: unexpected upstream USER'; exit 2;; esac
id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
newpg="xtrapec-postgres-qa:beta28-prerc1-$id"
mkdir "$scratch/pg"
cat > "$scratch/pg/Dockerfile" <<DOCKERFILE
FROM $pg
RUN apk upgrade --no-cache && v=\$(apk info -v | grep '^libxml2-[0-9]' | sed 's/^libxml2-//') && test -n "\$v" && c=\$(apk version -t "\$v" 2.13.9-r3) && { test "\$c" = '=' || test "\$c" = '>'; }
DOCKERFILE
cp "$scratch/pg/Dockerfile" "$out/postgres.Dockerfile"
if ! DOCKER_BUILDKIT=0 docker build --pull=false --no-cache "${qa_build_args[@]}" -t "$newpg" "$scratch/pg" > "$out/postgres-build.log" 2>&1; then tail -n 30 "$out/postgres-build.log"; echo 'postgres-build exit=1' >> "$out/status.txt"; exit 2; fi
[[ $(docker image inspect --format '{{.Id}}' "$pg") == "$pg_id" ]] || { echo 'BLOCKED: baseline PG tag changed'; exit 2; }
newid=$(docker image inspect --format '{{.Id}}' "$newpg")
[[ "$newid" != "$pg_id" ]]
printf '%s %s\n' "$newpg" "$newid" > "$out/new-postgres-image.txt"
# Check that the upstream entrypoint, command, runtime user and PG major are retained.
for template in '{{json .Config.Entrypoint}}' '{{json .Config.Cmd}}' '{{.Config.User}}'; do
  [[ $(docker image inspect --format "$template" "$pg_id") == $(docker image inspect --format "$template" "$newid") ]] || { echo 'BLOCKED: PostgreSQL image config changed unexpectedly'; exit 2; }
done
docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$newid" -ec 'postgres --version; gosu --version; apk info -v; v=$(apk info -v | grep "^libxml2-[0-9]" | sed "s/^libxml2-//"); test -n "$v"; c=$(apk version -t "$v" 2.13.9-r3); { test "$c" = "=" || test "$c" = ">"; }; sha256sum /usr/local/bin/gosu' > "$out/postgres-inventory.log" 2>&1
if ! grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-inventory.log"; then echo 'BLOCKED: PG major changed'; exit 2; fi
if grep -q '^b1892636c281590f34bc63c1118f058cd9de66c4ea463772e3909672d8b302ac  /usr/local/bin/gosu$' "$out/postgres-inventory.log"; then
  echo 'gosu unchanged; previous binary evidence still relevant, per-CVE review pending' | tee -a "$out/status.txt"
else
  echo 'gosu changed; repeat govulncheck before any release' | tee -a "$out/status.txt"
fi
echo 'postgres-build exit=0' | tee -a "$out/status.txt"
# Scan only the changed image, with the same HIGH/CRITICAL policy and a fresh DB.
scanner=${TRIVY_IMAGE:-aquasec/trivy:0.76.2}
case "$scanner" in aquasec/trivy:0.76.2|aquasec/trivy@sha256:*) ;; *) echo 'BLOCKED: unexpected scanner'; exit 2;; esac
mkdir "$scratch/cache"
scan_rc=0
if docker pull "$scanner" > "$out/trivy-pull.log" 2>&1 && docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$scanner" > "$out/scanner-image.txt" && docker save -o "$scratch/image.tar" "$newid"; then
  scanner_id=$(docker image inspect --format '{{.Id}}' "$scanner")
  trivy(){ docker run --rm "${qa_scan_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$scratch/image.tar:/scan/image.tar:ro" -v "$scratch/cache:/cache" --entrypoint trivy "$scanner_id" --cache-dir /cache "$@"; }
  trivy image --input /scan/image.tar --format cyclonedx --timeout 20m > "$out/postgres.cdx.json" 2> "$out/postgres-sbom.stderr" || scan_rc=2
  trivy image --input /scan/image.tar --scanners vuln --format json --timeout 20m > "$out/postgres-vulnerabilities.json" 2> "$out/postgres-scan.stderr" || scan_rc=2
  if ((scan_rc==0)); then
    python3 - "$out" <<'PY' || { rc=$?; if ((rc==3)); then scan_rc=1; else scan_rc=2; fi; }
import json,sys,pathlib,collections
p=pathlib.Path(sys.argv[1]); b=json.loads((p/'postgres.cdx.json').read_text()); s=json.loads((p/'postgres-vulnerabilities.json').read_text())
assert b.get('bomFormat')=='CycloneDX' and b.get('components'), 'SBOM incomplete'
assert s.get('ArtifactName') and isinstance(s.get('Results'),list) and s['Results'], 'scan incomplete'
findings=[v for r in s['Results'] for v in r.get('Vulnerabilities') or []]
c=collections.Counter(v.get('Severity','UNKNOWN') for v in findings)
summary={'counts':dict(c),'libxml2_CVE_2026_86144':[v for v in findings if v.get('VulnerabilityID')=='CVE-2026-86144'],'postgres_gate':'BLOCKED' if c['HIGH'] or c['CRITICAL'] else 'PASS_HIGH_CRITICAL_THRESHOLD','overall_gate':'BLOCKED (API residual findings)'}
(p/'postgres-summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
sys.exit(3 if c['HIGH'] or c['CRITICAL'] else 0)
PY
  fi
else scan_rc=2; fi
printf 'postgres-trivy exit=%s\n' "$scan_rc" | tee -a "$out/status.txt"
# Release scanner scratch space before smoke, which is allowed only on synthetic QA data.
rm -f "$scratch/image.tar"
case "${QA_PG_SMOKE:-1}" in 0|1) ;; *) echo "Invalid QA_PG_SMOKE"; exit 2;; esac
if [[ "${QA_PG_SMOKE:-1}" == 1 ]]; then
  smoke_rc=0
  QA_PRERC1_OUT="$out" QA_PRERC1_PG_IMAGE="$newpg" QA_PRERC1_PG_ID="$newid" bash scripts/qa_pg_prerc1_030b28.sh > "$out/postgres-smoke.log" 2>&1 || smoke_rc=$?
  printf 'postgres-smoke exit=%s\n' "$smoke_rc" | tee -a "$out/status.txt"
  tail -n 12 "$out/postgres-smoke.log"
else smoke_rc=2; echo 'postgres-smoke SKIPPED (not a pass)' | tee -a "$out/status.txt"; fi
free -m > "$out/host-memory-after.txt" || true
printf 'STOP: overall RC1 release gate remains BLOCKED. No deployment. Candidate PG image retained: %s\n' "$newpg"
if ((scan_rc==2 || smoke_rc!=0)); then exit 2; fi
exit 3 # Diagnostics completed, release gate deliberately blocked (including API findings).
