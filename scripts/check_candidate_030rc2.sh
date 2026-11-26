#!/usr/bin/env bash
echo 'BLOCKED: 0.4.0-rc.1 development source; original RC2 tooling is historical. No publish/deploy.' >&2
exit 3
# Isolated, sequential QA only; no compose, existing volumes, provider access or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-rc2-XXXXXXXX")
export QA_RC2_OUT="$out"
source scripts/qa_resources_030rc2.sh
version=0.3.0-rc.2
id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
runner="xtrapec-qa:rc2-regression-$id"
scratch=$(mktemp -d)
archive(){
  local rc=$?
  trap - EXIT
  docker image rm "$runner" >/dev/null 2>&1 || true
  rm -rf -- "$scratch"
  printf 'runner_exit=%s\n' "$rc" >> "$out/status.txt"
  python3 - "$out" <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys
p=Path(sys.argv[1]); z=p.with_suffix('.zip')
with ZipFile(z,'w',ZIP_DEFLATED) as out:
    for f in sorted(p.rglob('*')):
        if f.is_file() and not f.is_symlink() and f.suffix != ".dump": out.write(f,f.relative_to(p.parent))
print('Evidence ZIP / ZIP evidenze:',z)
PY
  exit "$rc"
}
trap archive EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
free -h > "$out/host-memory-before.txt"; df -h . > "$out/disk-before.txt"
run(){ local name=$1 rc=0; shift; printf '\n=== %s ===\n' "$name"; "$@" > "$out/$name.log" 2>&1 || rc=$?; printf '%s exit=%s\n' "$name" "$rc" | tee -a "$out/status.txt"; tail -n 20 "$out/$name.log"; return "$rc"; }
# No rebuild if a required input checksum fails; use the exact reviewed source archive.
if [[ -f SOURCE_SHA256SUMS.txt ]]; then sha256sum -c SOURCE_SHA256SUMS.txt > "$out/source-checksums.txt" || exit 2; else echo 'Missing source manifest' >&2; exit 2; fi
# Require the exact previous acceptance baseline before starting costly work.
if [[ $(docker image inspect --format '{{.Id}}' sha256:0f9d50e8d0e9b42cd1169d2ec78bad9295966d573786cdd978a8d2dee81566cb 2>/dev/null || true) != sha256:0f9d50e8d0e9b42cd1169d2ec78bad9295966d573786cdd978a8d2dee81566cb ]]; then
  echo 'BLOCKED: preserve the exact tested beta30 API image for upgrade QA.' >&2; exit 2
fi
sha256sum SOURCE_SHA256SUMS.txt | cut -d' ' -f1 > "$out/source-manifest.sha256"
export QA_RC2_BUILD_OUT="$out/build" QA_RC2_SCAN_OUT="$out/security"
if ! run build bash scripts/build_local_0.3.0-rc.2.sh; then exit 2; fi
export QA_RC2_API_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-api:$version")
export QA_RC2_WEB_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-web:$version")
export QA_RC2_PG_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-postgres:$version")
export QA_RC2_PG_IMAGE="xtrapec-postgres:$version"
for v in "$QA_RC2_API_ID" "$QA_RC2_WEB_ID" "$QA_RC2_PG_ID"; do [[ "$v" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2; done
printf 'api=%s\nweb=%s\npostgres=%s\n' "$QA_RC2_API_ID" "$QA_RC2_WEB_ID" "$QA_RC2_PG_ID" > "$out/images.txt"
verify_ids(){ [[ $(docker image inspect --format '{{.Id}}' "xtrapec-api:$version") == "$QA_RC2_API_ID" && $(docker image inspect --format '{{.Id}}' "xtrapec-web:$version") == "$QA_RC2_WEB_ID" && $(docker image inspect --format '{{.Id}}' "$QA_RC2_PG_IMAGE") == "$QA_RC2_PG_ID" ]]; }
verify_ids || exit 2
hardening(){
  docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint python "$QA_RC2_API_ID" -c 'import os; from pathlib import Path; d=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line); assert os.getuid()==10001 and int(d["CapEff"].strip(),16)==0 and int(d["NoNewPrivs"])==1; print("nonroot/caps/no-new-privileges PASS")' || return $?
  docker run --rm --network none "${qa_run_args[@]}" --security-opt no-new-privileges --entrypoint sh "$QA_RC2_WEB_ID" -ec 'test "$(awk "/^NoNewPrivs:/{print \$2}" /proc/self/status)" = 1; mkdir -p /tmp; nginx -V; grep -q "xtrapec_metadata" /etc/nginx/conf.d/default.conf; echo "web no-new-privileges/log format PASS"' || return $?
  docker run --rm --network none "${qa_run_args[@]}" --entrypoint sh "$QA_RC2_PG_ID" -ec 'postgres --version; gosu --version; test "$(gosu postgres id -u)" = "$(id -u postgres)"; test "$(gosu postgres id -u)" != 0; sha256sum /usr/local/bin/gosu; apk info -v' || return $?
}
regression(){
  printf 'FROM xtrapec-api:%s\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' "$version" | docker build --pull=false "${qa_build_args[@]}" -t "$runner" -f - "$scratch" || return $?
  docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests
}
fail=0
run hardening hardening || fail=1
verify_ids || exit 2
run web-smoke bash scripts/qa_web_030rc2.sh || fail=1
verify_ids || exit 2
run api-inventory docker run --rm --network none --read-only "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$ROOT/scripts/qa_api_inventory_030rc2.py:/qa-inventory.py:ro" --entrypoint python "$QA_RC2_API_ID" /qa-inventory.py || fail=1
run debian-policy docker run --rm "${qa_run_args[@]}" --security-opt no-new-privileges --user 0:0 --entrypoint sh "$QA_RC2_API_ID" -ec 'cat /etc/os-release; apt-get -o Acquire::Retries=1 -o APT::Update::Error-Mode=any update; apt-cache policy bsdutils libacl1 libblkid1 liblastlog2-2 libmount1 libncursesw6 libsmartcols1 libsqlite3-0 libssl3t64 libsystemd0 libtinfo6 libudev1 libuuid1 login mount ncurses-base ncurses-bin openssl openssl-provider-legacy perl-base util-linux; apt-get -s upgrade' || fail=1
verify_ids || exit 2
run backend regression || fail=1
verify_ids || exit 2
run security bash scripts/security_review_030rc2.sh || fail=1
gosu_review(){
  local gocont go_image go_id
  gocont=$(docker create --network none "$QA_RC2_PG_ID") || return $?
  if ! docker cp "$gocont:/usr/local/bin/gosu" "$scratch/gosu"; then docker rm -v "$gocont" >/dev/null; return 1; fi
  docker rm -v "$gocont" >/dev/null || return $?
  chmod 0555 "$scratch/gosu"
  sha256sum "$scratch/gosu" > "$out/gosu-sha256.txt"
  go_image=golang:1.27.4-alpine
  docker pull "$go_image" || return $?
  go_id=$(docker image inspect --format '{{.Id}}' "$go_image") || return $?
  docker image inspect "$go_image" --format '{{.Id}} {{json .RepoDigests}}' > "$out/go-image.txt"
  docker run --rm "${qa_scan_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e CGO_ENABLED=0 -e GOTOOLCHAIN=local -e GOFLAGS=-p=1 -e GOMAXPROCS=1 -e GOMEMLIMIT=384MiB -v "$scratch/gosu:/qa/gosu:ro" -v "$out:/qa-out" --entrypoint /bin/sh "$go_id" -ec 'go version; go version -m /qa/gosu; go install golang.org/x/vuln/cmd/govulncheck@v1.10.0; /go/bin/govulncheck -version; status=0; /go/bin/govulncheck -mode binary -show verbose /qa/gosu || status=$?; /go/bin/govulncheck -mode binary -json /qa/gosu > /qa-out/gosu-govulncheck.json; exit "$status"'
}
run gosu-review gosu_review || fail=1
run gosu-coverage python3 scripts/qa_go_coverage_030rc2.py "$out" || fail=1

verify_ids || exit 2
if [[ ${QA_PG_SMOKE:-1} == 1 ]]; then run postgres-smoke bash scripts/qa_pg_030rc2.sh || fail=1; else echo 'postgres-smoke SKIP: pending' | tee -a "$out/status.txt"; fail=1; fi
verify_ids || exit 2
# Create a pending review draft only from complete evidence. Never auto-approve.
if [[ -f "$out/security/collection-complete.json" ]]; then
  python3 scripts/security_assessment_030rc2.py draft "$out" "$out/security-review-draft.json" > "$out/security-review-draft.log" 2>&1 || fail=1
fi
free -h > "$out/host-memory-after.txt"
# Even all automated checks passing do not authorize publication.
if (( fail )); then printf 'BLOCKED: review failed/incomplete checks; no deployment.\n' | tee -a "$out/status.txt"; exit 3; fi
printf 'Automated checks PASS; manual security assessment and maintainer approval still pending. No deployment.\n' | tee -a "$out/status.txt"
