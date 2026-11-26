#!/usr/bin/env bash
# Actual dependency and image assessment. No production mounts, Docker socket in scanners, or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; root=$PWD
version=$(python3 -c 'import json; print(json.load(open("frontend/package.json"))["version"])')
command -v docker >/dev/null; command -v python3 >/dev/null
[[ -s frontend/package-lock.json ]] || { echo 'BLOCKED: generate and review the real npm lockfile first'; exit 2; }
# Official scanner release; record the resolved digest. For controlled CI, supply a verified digest in TRIVY_IMAGE.
scanner=${TRIVY_IMAGE:-aquasec/trivy:0.76.2}
case "$scanner" in aquasec/trivy:0.76.2|aquasec/trivy@sha256:*) ;; *) echo 'Use the approved Trivy release or verified digest'; exit 2;; esac
if [[ -n ${QA_RC2_SCAN_OUT:-} ]]; then
  [[ "$QA_RC2_SCAN_OUT" == "$root"/qa-rc2-*/security ]] || exit 2
  out="$QA_RC2_SCAN_OUT"; mkdir "$out"
else out=$(mktemp -d "$root/qa-security-XXXXXXXX"); fi
scratch=$(mktemp -d); cache="$scratch/cache"; mkdir "$cache"
trap 'rm -rf -- "$scratch"' EXIT
source scripts/qa_resources_030rc2.sh
printf 'Security evidence: %s\n' "$out"
# Scan only the resolved public dependency graph; no application files, env, database, or secrets are mounted.
mkdir "$scratch/npm"; cp frontend/package.json frontend/package-lock.json "$scratch/npm/"
docker image inspect node:22-alpine >/dev/null 2>&1 || docker pull node:22-alpine
docker pull "$scanner"
docker image inspect "$scanner" node:22-alpine --format '{{.Id}} {{json .RepoDigests}}' > "$out/scanner-images.txt"
date -u +%FT%TZ > "$out/scanned-at.txt"
fail=0
node_run(){ docker run --rm "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$scratch/npm:/workspace:ro" -w /workspace --entrypoint npm node:22-alpine "$@"; }
if ! node_run audit --package-lock-only --audit-level=high --json > "$out/npm-audit.json" 2> "$out/npm-audit.stderr"; then fail=1; fi
if ! node_run sbom --package-lock-only --sbom-format=cyclonedx > "$out/frontend-lock.cdx.json" 2> "$out/npm-sbom.stderr"; then fail=1; fi
# Scan the actual locally built API/web images AND PostgreSQL test base, not just manifests.
# Save one image at a time to a private disposable archive; scanner has no Docker socket.
scan_image(){
  local label=$1 image=$2
  docker image inspect "$image" --format '{{.Id}} {{json .RepoDigests}}' > "$out/$label-image.txt"
  local image_id expected
  image_id=$(docker image inspect --format '{{.Id}}' "$image")
  case "$label" in api) expected=${QA_RC2_API_ID:-$image_id};; web) expected=${QA_RC2_WEB_ID:-$image_id};; postgres) expected=${QA_RC2_PG_ID:-$image_id};; *) return 2;; esac
  [[ "$image_id" == "$expected" ]] || exit 2
  docker save -o "$scratch/image.tar" "$image_id"
  trivy(){ docker run --rm "${qa_scan_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$scratch/image.tar:/scan/image.tar:ro" -v "$cache:/cache" --entrypoint trivy "$scanner" --cache-dir /cache "$@"; }
  trivy image --input /scan/image.tar --format cyclonedx --timeout 20m > "$out/$label.cdx.json" 2> "$out/$label-sbom.stderr" || fail=1
  trivy image --input /scan/image.tar --scanners vuln --format json --timeout 20m > "$out/$label-vulnerabilities.json" 2> "$out/$label-scan.stderr" || fail=1
  python3 scripts/qa_scan_identity_030rc2.py "$image_id" "$scratch/image.tar" "$out/$label-vulnerabilities.json" > "$out/$label-identity.json" 2> "$out/$label-identity.stderr" || fail=1
  rm -f "$scratch/image.tar"
}
scan_image api "xtrapec-api:$version"
scan_image web "xtrapec-web:$version"
scan_image postgres "xtrapec-postgres:$version"
# Validate raw evidence. Preserve the raw threshold separately from collection success.
# An incomplete scan can NEVER be accepted by the human-review gate.
if ! python3 - "$out" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);summary={};blocked=False
for n in ('frontend-lock','api','web','postgres'):
    bom=json.loads((p/(n+'.cdx.json')).read_text());assert bom.get('bomFormat')=='CycloneDX' and bom.get('components'),n+' SBOM empty'
    summary[n]={'components':len(bom['components'])}
npm=json.loads((p/'npm-audit.json').read_text());assert not npm.get('error') and isinstance(npm.get('metadata',{}).get('vulnerabilities'),dict),'npm audit incomplete'
counts=npm['metadata']['vulnerabilities'];summary['frontend-lock']['vulnerabilities']=counts;blocked|=bool(counts.get('high',0) or counts.get('critical',0))
for n in ('api','web','postgres'):
    scan=json.loads((p/(n+'-vulnerabilities.json')).read_text());assert scan.get('ArtifactName') and isinstance(scan.get('Results'),list) and scan['Results'],n+' scan incomplete'
    identity=json.loads((p/(n+'-identity.json')).read_text());assert identity.get('pass') is True,n+' image identity not verified'
    counts={}
    for result in scan['Results']:
        for v in result.get('Vulnerabilities') or []:
            severity=v.get('Severity','UNKNOWN');counts[severity]=counts.get(severity,0)+1
    summary[n]['vulnerabilities']=counts;blocked|=bool(counts.get('HIGH',0) or counts.get('CRITICAL',0))
    blocked|=any(v.get('VulnerabilityID') in ('CVE-2026-121482','CVE-2026-86144') for r in scan['Results'] for v in r.get('Vulnerabilities') or [])
summary['gate']='BLOCKED' if blocked else 'PASS_HIGH_CRITICAL_THRESHOLD'
(p/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
PY
then fail=1; fi
# No false PASS on tool/network failures, even when other evidence is available.
if (( fail )); then echo "BLOCKED: incomplete scan or npm audit failure; inspect $out"; exit 2; fi
python3 scripts/security_assessment_030rc2.py seal "$out"
if ! python3 -c 'import json,sys;sys.exit(json.load(open(sys.argv[1]))["gate"]!="PASS_HIGH_CRITICAL_THRESHOLD")' "$out/summary.json"; then
  echo "BLOCKED: raw findings preserved; review is separate. Evidence: $out"; exit 1
fi
printf 'PASS: raw threshold; manual security review still required. Evidence: %s\n' "$out"
