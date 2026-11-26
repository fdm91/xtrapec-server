#!/usr/bin/env bash
# Resume isolated pre-RC1 QA from an exact prior evidence directory. No production changes.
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
sha256sum -c QA_PRERC1_RESUME_SHA256SUMS.txt
# Confirm the original test source before running it against a changed DB image.
printf '%s  %s\n' '421dd4ea3bc0db31ddc0bafd58ad8b1f605bbb1bdaf3684a0d465c299e18815b' scripts/qa_pg_030b28.py 'ea808a4930be8dc33653454d899e253db3c682390ff0e6673bb7be3aab9b36e0' backend/tests/test_postgres_locks_030b24.py '1f548a3d39318c669f7e29e31e07fc81eca9b363f569251da5e2554f9d7f1c88' frontend/package-lock.json | sha256sum -c -
# Accept only a previous QA directory in this checkout, never a path to live data.
[[ $# == 1 && "$1" =~ ^qa-prerc1-[a-zA-Z0-9]{8}$ ]] || { echo 'Usage: bash scripts/qa_prerc1_resume_030b28.sh qa-prerc1-XXXXXXXX'; exit 2; }
previous="$PWD/$1"
[[ -d "$previous" && ! -L "$previous" && -f "$previous/new-postgres-image.txt" && ! -L "$previous/new-postgres-image.txt" && -f "$previous/baseline-images.txt" && ! -L "$previous/baseline-images.txt" ]] || { echo 'BLOCKED: previous evidence missing'; exit 2; }
expected=$(printf '%s\n' "$api $api_id" "$web $web_id" "$pg $pg_id")
[[ $(cat "$previous/baseline-images.txt") == "$expected" ]] || { echo 'BLOCKED: previous baseline mismatch'; exit 2; }
read -r newpg newid extra < "$previous/new-postgres-image.txt"
[[ -z "$extra" && "$newpg" =~ ^xtrapec-postgres-qa:beta28-prerc1-[a-f0-9]{12}$ && "$newid" =~ ^sha256:[a-f0-9]{64}$ && "$newid" != "$pg_id" ]] || { echo 'BLOCKED: invalid prior candidate identity'; exit 2; }
[[ $(docker image inspect --format '{{.Id}}' "$newpg") == "$newid" ]] || { echo 'BLOCKED: previous candidate missing or tag changed'; exit 2; }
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
printf '%s\n' "$1" > "$out/resumed-from.txt"
printf '%s %s\n' "$newpg" "$newid" > "$out/previous-postgres-image.txt"
# Log only known runtime fields and layer identities; inspect images, never live containers.
# The original APK-upgraded image is not changed or re-tagged. A metadata-only child
# is permitted only when the source layer chain is proved and exactly the known
# runtime fields differ. All other runtime settings must remain the same.
mkdir "$scratch/config"
python3 - "$pg_id" "$newid" "$scratch/config" "$out/config-before.json" <<'PYCFG'
import json, pathlib, subprocess, sys
base, candidate, scratch, report = sys.argv[1:]
def inspect(i):
    r=json.loads(subprocess.check_output(['docker','image','inspect',i],text=True)); assert len(r)==1 and r[0]['Id']==i, 'image identity mismatch'; return r[0]
a,b=inspect(base),inspect(candidate)
la,lb=a['RootFS']['Layers'],b['RootFS']['Layers']
assert la and len(lb)>len(la) and lb[:len(la)]==la, 'candidate is not a descendant of verified base'
assert (a['Os'],a['Architecture'],a.get('Variant'))==(b['Os'],b['Architecture'],b.get('Variant')), 'platform changed'
keys=('Entrypoint','Cmd','User','Env','WorkingDir','ExposedPorts','Volumes','StopSignal','Healthcheck','Labels','OnBuild','Shell','ArgsEscaped','StopTimeout')
# Docker versions can omit empty fields. For other fields, null and empty are not silently equated.
ca,cb=a['Config'],b['Config']; differences={k:{'base':ca.get(k),'candidate':cb.get(k)} for k in keys if ca.get(k)!=cb.get(k)}
# Log only expected fields; other values may be sensitive, so log only field names for them.
known={'Entrypoint','Cmd','User'}
other=sorted(set(differences)-known)
# Only inspectable metadata fields may be different without affecting runtime; reject unknown config changes.
legacy={'Hostname','Domainname','Image','ContainerID','AttachStdin','AttachStdout','AttachStderr','Tty','OpenStdin','StdinOnce'}
other+=sorted(k for k in set(ca)|set(cb) if k not in keys and k not in legacy and ca.get(k)!=cb.get(k))
output={'base_id':base,'candidate_id':candidate,'base_layers':len(la),'candidate_layers':len(lb),'runtime_fields':{k:{'base':ca.get(k),'candidate':cb.get(k)} for k in sorted(known)},'unexpected_changed_fields':other}
pathlib.Path(report).write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output,indent=2))
assert not other, 'unexpected runtime config change; no automatic repair'
assert ca.get('User') in (None,'','root','0','0:0','root:root'), 'unexpected base USER'
# Validate the authoritative official PG entrypoint/command before copying them into Dockerfile syntax.
ep,cmd=ca.get('Entrypoint'),ca.get('Cmd')
assert isinstance(ep,list) and ep in [['docker-entrypoint.sh'],['/usr/local/bin/docker-entrypoint.sh']] and cmd==['postgres'], 'unexpected upstream entrypoint or command'
s=pathlib.Path(scratch)
# Empty/absent user is Docker default root; explicit root will be checked using id -u/g below.
def user(u): return '0:0' if u in (None,'','root','0','0:0','root:root') else u
if ep==cb.get('Entrypoint') and cmd==cb.get('Cmd') and user(ca.get('User'))==user(cb.get('User')):
    (s/'action').write_text('reuse\n')
else:
    (s/'action').write_text('repair\n')
    # These instructions change image config only. ENTRYPOINT must precede CMD.
    (s/'instructions').write_text('USER '+(ca.get('User') or '0:0')+'\nENTRYPOINT '+json.dumps(ep)+'\nCMD '+json.dumps(cmd)+'\n')
PYCFG
oldid="$newid"
if [[ $(cat "$scratch/config/action") == repair ]]; then
  echo 'Known runtime metadata difference; restoring verified upstream entrypoint, command and user (no RUN/apk).'
  id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
  repaired="xtrapec-postgres-qa:beta28-prerc1-$id"
  mkdir "$scratch/pg"
  { printf 'FROM %s\n' "$newpg"; cat "$scratch/config/instructions"; } > "$scratch/pg/Dockerfile"
  cp "$scratch/pg/Dockerfile" "$out/postgres-metadata.Dockerfile"
  # Verify the parent tag immediately before building. No remote pull or build network.
  [[ $(docker image inspect --format '{{.Id}}' "$newpg") == "$oldid" ]] || exit 2
  DOCKER_BUILDKIT=0 docker build --pull=false --network none "${qa_build_args[@]}" -t "$repaired" "$scratch/pg" > "$out/postgres-metadata-build.log" 2>&1 || { tail -n 30 "$out/postgres-metadata-build.log"; exit 2; }
  newid=$(docker image inspect --format '{{.Id}}' "$repaired")
  newpg="$repaired"
else
  echo 'Image runtime configuration is equivalent; reusing previous image.'
fi
# Check final effective runtime identity without starting PostgreSQL. The image is not mounted to live data.
python3 - "$pg_id" "$oldid" "$newid" "$out/config-after.json" <<'PYCFG'
import json,pathlib,subprocess,sys
base,previous,final,report=sys.argv[1:]
def inspect(i):
    r=json.loads(subprocess.check_output(['docker','image','inspect',i],text=True));assert len(r)==1 and r[0]['Id']==i;return r[0]
a,b,c=map(inspect,(base,previous,final));ca,cc=a['Config'],c['Config']
assert b['RootFS']['Layers']==c['RootFS']['Layers'], 'metadata repair changed filesystem layers'
assert (a['Os'],a['Architecture'],a.get('Variant'))==(c['Os'],c['Architecture'],c.get('Variant')), 'platform changed'
legacy={'Hostname','Domainname','Image','ContainerID','AttachStdin','AttachStdout','AttachStderr','Tty','OpenStdin','StdinOnce'}
other=sorted(k for k in set(ca)|set(cc) if k not in legacy|{'User'} and ca.get(k)!=cc.get(k))
root_users=(None,'','root','0','0:0','root:root')
result={'base_id':base,'previous_id':previous,'final_id':final,'same_filesystem':True,'entrypoint':cc.get('Entrypoint'),'cmd':cc.get('Cmd'),'base_user':ca.get('User'),'candidate_user':cc.get('User'),'unexpected_changed_fields':other}
pathlib.Path(report).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
assert not other and ca.get('User') in root_users and cc.get('User') in root_users, 'runtime configuration still differs'
PYCFG
for i in "$pg_id" "$newid"; do
  uid=$(docker run --pull never --rm --network none --read-only "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint id "$i" -u)
  gid=$(docker run --pull never --rm --network none --read-only "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint id "$i" -g)
  printf '%s uid=%s gid=%s\n' "$i" "$uid" "$gid" | tee -a "$out/runtime-identity.txt"
  [[ "$uid" == 0 && "$gid" == 0 ]] || { echo 'BLOCKED: unexpected effective runtime user/group'; exit 2; }
done
[[ $(docker image inspect --format '{{.Id}}' "$pg") == "$pg_id" && $(docker image inspect --format '{{.Id}}' "$newpg") == "$newid" ]] || exit 2
printf '%s %s\n' "$newpg" "$newid" > "$out/new-postgres-image.txt"
echo 'postgres-config exit=0' | tee -a "$out/status.txt"
docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$newid" -ec 'postgres --version; gosu --version; apk info -v; v=$(apk info -v | grep "^libxml2-[0-9]" | sed "s/^libxml2-//"); test -n "$v"; c=$(apk version -t "$v" 2.13.9-r3); { test "$c" = "=" || test "$c" = ">"; }; sha256sum /usr/local/bin/gosu' > "$out/postgres-inventory.log" 2>&1
if ! grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-inventory.log"; then echo 'BLOCKED: PG major changed'; exit 2; fi
if grep -q '^b1892636c281590f34bc63c1118f058cd9de66c4ea463772e3909672d8b302ac  /usr/local/bin/gosu$' "$out/postgres-inventory.log"; then
  echo 'gosu unchanged; previous binary evidence still relevant, per-CVE review pending' | tee -a "$out/status.txt"
else
  echo 'gosu changed; repeat govulncheck before any release' | tee -a "$out/status.txt"
fi
echo 'postgres-inventory exit=0' | tee -a "$out/status.txt"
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
