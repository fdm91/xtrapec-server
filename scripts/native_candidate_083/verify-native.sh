#!/usr/bin/env bash
# Exercise only the actual candidate images and shared QA layers.
set -Eeuo pipefail
bash scripts/security_runtime_083/local-guard.sh
test "$#" = 7
out=$1; bundle=$2; api=$3; web=$4; pg=$5; gateway=$6; qa=$7
S="$PWD/scripts/security_runtime_083"
G="$PWD/scripts/security_cumulative_082"
fixtures="$RUNNER_TEMP/xtrapec-candidate-work/qa-fixtures"
test "${XTRAPEC_QA_FIXTURES:-}" = "$fixtures"
native=$(cat "$bundle/wheel-native.sha256")
rclone_sha=$(python3 -c 'from scripts.native_candidate_083.rclone_input import load_lock; print(load_lock()["binary_sha256"])')
[[ "$rclone_sha" =~ ^[a-f0-9]{64}$ ]]
test "$(wc -l < "$bundle/sqlite/installed.sha256")" -eq 1
read -r sqlite_sha sqlite_path < "$bundle/sqlite/installed.sha256"
[[ "$sqlite_sha" =~ ^[a-f0-9]{64}$ && "$sqlite_path" =~ ^/usr/lib/libsqlite3\.so\.[0-9]+(\.[0-9]+)*$ ]]
libssl=$(awk '$2=="/usr/lib/libssl.so.3"{print $1}' "$bundle/apk/evidence/installed.sha256")
libcrypto=$(awk '$2=="/usr/lib/libcrypto.so.3"{print $1}' "$bundle/apk/evidence/installed.sha256")
grpc=6f1ae5881300d449102c2e0325f34f7f1a39b3412819a107ad10050c27fdf448
test "${#libssl}" = 64 && test "${#libcrypto}" = 64
isolation=(--rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,nodev,size=256m,mode=1777)
for component in api web postgres gateway; do
  case "$component" in api) tag=$api;; web) tag=$web;; postgres) tag=$pg;; gateway) tag=$gateway;; esac
  docker run "${isolation[@]}" --entrypoint sh "$tag" -ec '
    test "$(id -u)" != 0
    test -z "${LD_LIBRARY_PATH:-}"
    test ! -e /opt/xtrapec-backport
    test ! -e /etc/apk/keys/xtrapec-lab.rsa.pub
    apk info -v | grep -Fx libssl3-3.5.10-r0
    apk info -v | grep -Fx libcrypto3-3.5.10-r0
    for p in busybox busybox-binsh ssl_client; do apk info -v | grep -Fx "$p-1.37.0-r32"; done
    apk info --who-owns /usr/lib/libssl.so.3 | grep -F libssl3-3.5.10-r0
    apk info --who-owns /usr/lib/libcrypto.so.3 | grep -F libcrypto3-3.5.10-r0
  ' > "$out/$component-native-inventory.txt"
  docker run "${isolation[@]}" --entrypoint sh "$tag" -ec '
    sha256sum /usr/lib/libssl.so.3 /usr/lib/libcrypto.so.3 /usr/lib/ossl-modules/legacy.so
    if command -v openssl >/dev/null; then sha256sum /usr/bin/openssl; fi
  ' > "$out/$component-native-payload.sha256"
  python3 - "$bundle/apk/evidence/installed.sha256" "$out/$component-native-payload.sha256" "$component" <<'PY'
import sys
from pathlib import Path
def hashes(p):
    rows = [line.split() for line in Path(p).read_text().splitlines()]
    result = {name: h for h,name in rows}
    if len(result) != len(rows): raise ValueError("duplicate hash")
    return result
expected, actual = map(hashes, sys.argv[1:3])
required = {"/usr/lib/libssl.so.3", "/usr/lib/libcrypto.so.3", "/usr/lib/ossl-modules/legacy.so"}
if sys.argv[3] in ("api","gateway"): required.add("/usr/bin/openssl")
if set(actual) != required or any(expected.get(n) != actual[n] for n in required):
    raise ValueError("native payload mismatch")
PY
  if [[ "$component" = api || "$component" = gateway ]]; then
    docker run "${isolation[@]}" --entrypoint sh "$tag" -ec '
      apk info -v | grep -Fx sqlite-libs-3.54.1-r0
      sha256sum "$1"
      python -c "import sqlite3; assert sqlite3.sqlite_version == \"3.54.1\"; assert sqlite3.connect(\":memory:\").execute(\"PRAGMA quick_check\").fetchone() == (\"ok\",); print(sqlite3.sqlite_version)"
    ' sh "$sqlite_path" > "$out/$component-sqlite-runtime.txt"
    grep -Fxq "$sqlite_sha  $sqlite_path" "$out/$component-sqlite-runtime.txt"
    grep -Fxq '3.54.1' "$out/$component-sqlite-runtime.txt"
    grpc_args=()
    if [ "$component" = gateway ]; then grpc_args=("$grpc"); fi
    docker run -i "${isolation[@]}" --entrypoint python "$tag" - < "$G/legacy-provider-probe.py" > "$out/$component-legacy.txt" 2>&1
    if docker run -i "${isolation[@]}" -e CRYPTOGRAPHY_OPENSSL_NO_LEGACY=1 --entrypoint python "$tag" - < "$G/legacy-provider-probe.py" > "$out/$component-legacy-negative.txt" 2>&1; then
      echo 'STOP: legacy negative control unexpectedly passed' >&2; exit 1
    fi
    grep -Fxq 'FAIL: legacy cipher unavailable' "$out/$component-legacy-negative.txt"
    docker run -i "${isolation[@]}" -e LAB_OPENSSL_PREFIX=/usr/lib/ -e "LAB_RCLONE_SHA256=$rclone_sha" --entrypoint python "$tag" - vendor "$component" "$native" "$libssl" "$libcrypto" "${grpc_args[@]}" < "$S/probe.py" > "$out/$component-crypto-probe.txt" 2>&1
    cli=/usr/bin/openssl; cliargs=()
  else
    hostargs=()
    if [ "$component" = web ]; then hostargs=(--add-host api:127.0.0.1); fi
    docker run "${isolation[@]}" "${hostargs[@]}" --mount "type=bind,src=$fixtures/scripts/security_runtime_083/service-probe.sh,dst=/probe.sh,readonly" --entrypoint sh "$tag" /probe.sh "$component" > "$out/$component-service-probe.txt" 2>&1
    for lib in libssl.so.3 libcrypto.so.3; do grep -Fq "/usr/lib/$lib" "$out/$component-service-probe.txt"; done
    cli=/probe-openssl
    cliargs=(--mount "type=bind,src=$bundle/apk/openssl-probe,dst=/probe-openssl,readonly")
  fi
  docker run "${isolation[@]}" "${cliargs[@]}" --mount "type=bind,src=$fixtures/scripts/security_cumulative_082/cms-smoke.sh,dst=/cms-smoke.sh,readonly" --entrypoint sh "$tag" /cms-smoke.sh "$cli" > "$out/$component-cms.txt" 2>&1
done
mkdir "$RUNNER_TEMP/grpc-candidate-probe"
bash "$S/combined-grpc.sh" "$gateway" "$out" "$RUNNER_TEMP/grpc-candidate-probe" "$grpc"
python3 - "$out/combined-grpc-tls.json" "$native" "$libssl" "$libcrypto" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]))
if x["cryptography_native_sha256"] != sys.argv[2] or x["mapped_sha256"].get("/usr/lib/libssl.so.3") != sys.argv[3] or x["mapped_sha256"].get("/usr/lib/libcrypto.so.3") != sys.argv[4]:
    raise ValueError("combined gRPC TLS mapped unexpected libraries")
PY
docker run "${isolation[@]}" --pull never --user 10001:10001 --entrypoint sha256sum "$api" /usr/local/bin/rclone /usr/local/share/licenses/rclone/LICENSE > "$out/runtime-rclone.sha256"
python3 scripts/native_candidate_083/rclone_input.py check-payload "$out/runtime-rclone.sha256"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001:10001 --tmpfs /tmp:rw,noexec,nosuid,nodev,size=33554432,mode=1777 --mount "type=bind,src=$fixtures/backend/rclone-build/smoke.sh,dst=/smoke.sh,readonly" --entrypoint /bin/sh "$api" /smoke.sh > "$out/runtime-rclone-smoke.txt" 2>&1
test -n "${XTRAPEC_CANDIDATE_DEPS:?}"
bash scripts/native_candidate_083/verify-postgres.sh "$api" "$out" "$bundle" "$qa" "$XTRAPEC_CANDIDATE_DEPS" "$pg"
printf 'PASS\n' > "$out/native-pass.txt"
