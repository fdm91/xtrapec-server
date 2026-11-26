#!/usr/bin/env bash
# Isolated, sequential QA only; no compose, existing volumes, provider access or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-beta29-XXXXXXXX")
export QA_B29_OUT="$out"
source scripts/qa_resources_030b29.sh
version=0.3.0-beta.29
id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
runner="xtrapec-qa:beta29-regression-$id"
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
export QA_B29_BUILD_OUT="$out/build" QA_B29_SCAN_OUT="$out/security"
if ! run build bash scripts/build_local_0.3.0-beta.29.sh; then exit 2; fi
export QA_B29_API_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-api:$version")
export QA_B29_WEB_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-web:$version")
export QA_B29_PG_ID=$(docker image inspect --format '{{.Id}}' "xtrapec-postgres-qa:$version")
export QA_B29_PG_IMAGE="xtrapec-postgres-qa:$version"
for v in "$QA_B29_API_ID" "$QA_B29_WEB_ID" "$QA_B29_PG_ID"; do [[ "$v" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2; done
printf 'api=%s\nweb=%s\npostgres=%s\n' "$QA_B29_API_ID" "$QA_B29_WEB_ID" "$QA_B29_PG_ID" > "$out/images.txt"
verify_ids(){ [[ $(docker image inspect --format '{{.Id}}' "xtrapec-api:$version") == "$QA_B29_API_ID" && $(docker image inspect --format '{{.Id}}' "xtrapec-web:$version") == "$QA_B29_WEB_ID" && $(docker image inspect --format '{{.Id}}' "$QA_B29_PG_IMAGE") == "$QA_B29_PG_ID" ]]; }
verify_ids || exit 2
hardening(){
  docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges --entrypoint python "$QA_B29_API_ID" -c 'import os; from pathlib import Path; d=dict(line.split(":",1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line); assert os.getuid()==10001 and int(d["CapEff"].strip(),16)==0 and int(d["NoNewPrivs"])==1; print("nonroot/caps/no-new-privileges PASS")' || return $?
  docker run --rm --network none "${qa_run_args[@]}" --security-opt no-new-privileges --entrypoint sh "$QA_B29_WEB_ID" -ec 'test "$(awk "/^NoNewPrivs:/{print \$2}" /proc/self/status)" = 1; mkdir -p /tmp; nginx -V; grep -q "xtrapec_metadata" /etc/nginx/conf.d/default.conf; echo "web no-new-privileges/log format PASS"' || return $?
  docker run --rm --network none "${qa_run_args[@]}" --entrypoint sh "$QA_B29_PG_ID" -ec 'postgres --version; gosu --version; test "$(gosu postgres id -u)" = "$(id -u postgres)"; test "$(gosu postgres id -u)" != 0; sha256sum /usr/local/bin/gosu; apk info -v' || return $?
}
regression(){
  printf 'FROM xtrapec-api:%s\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' "$version" | docker build --pull=false "${qa_build_args[@]}" -t "$runner" -f - "$scratch" || return $?
  docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests
}
fail=0
run hardening hardening || fail=1
verify_ids || exit 2
run web-smoke bash scripts/qa_web_030b29.sh || fail=1
verify_ids || exit 2
run api-inventory docker run --rm --network none --read-only "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -v "$ROOT/scripts/qa_api_inventory_030b29.py:/qa-inventory.py:ro" --entrypoint python "$QA_B29_API_ID" /qa-inventory.py || fail=1
run debian-policy docker run --rm "${qa_run_args[@]}" --security-opt no-new-privileges --user 0:0 --entrypoint sh "$QA_B29_API_ID" -ec 'cat /etc/os-release; apt-get -o Acquire::Retries=1 -o APT::Update::Error-Mode=any update; apt-cache policy bsdutils libacl1 libblkid1 liblastlog2-2 libmount1 libncursesw6 libsmartcols1 libsqlite3-0 libssl3t64 libsystemd0 libtinfo6 libudev1 libuuid1 login mount ncurses-base ncurses-bin openssl openssl-provider-legacy perl-base util-linux; apt-get -s upgrade' || fail=1
verify_ids || exit 2
run backend regression || fail=1
verify_ids || exit 2
run security bash scripts/security_review_030b29.sh || fail=1
verify_ids || exit 2
if [[ ${QA_PG_SMOKE:-1} == 1 ]]; then run postgres-smoke bash scripts/qa_pg_030b29.sh || fail=1; else echo 'postgres-smoke SKIP: pending' | tee -a "$out/status.txt"; fail=1; fi
verify_ids || exit 2
free -h > "$out/host-memory-after.txt"
# Even all automated checks passing do not authorize publication.
if (( fail )); then printf 'BLOCKED: review failed/incomplete checks; no deployment.\n' | tee -a "$out/status.txt"; exit 3; fi
printf 'Automated checks PASS; manual security assessment and maintainer approval still pending. No deployment.\n' | tee -a "$out/status.txt"
