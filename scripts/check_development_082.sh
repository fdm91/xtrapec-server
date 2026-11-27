#!/usr/bin/env bash
# Development build, regression and isolated synthetic PostgreSQL. No Compose, live DB, SMTP or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-082-dev-XXXXXXXX"); runid=${out##*/}; runid=${runid,,}
api="xtrapec-qa-api:$runid"; web="xtrapec-qa-web:$runid"; runner="xtrapec-qa-regression:$runid"; deps="xtrapec-qa-dependencies:$runid"
scratch=$(mktemp -d); name=xtrapec-$runid; net=""; vol=""; cid=""; app_owned=0; phase=preflight
finish(){ local rc=$?; trap - EXIT;
    if [[ "$app_owned" == 1 ]] && docker container inspect "$name-app" >/dev/null 2>&1; then docker rm -f "$name-app" >/dev/null || rc=2; fi
    if [[ -n "$cid" ]]; then docker rm -fv "$cid" >/dev/null || rc=2; fi
    if [[ -n "$vol" ]]; then docker volume rm "$vol" >/dev/null || rc=2; fi
    if [[ -n "$net" ]]; then docker network rm "$net" >/dev/null || rc=2; fi
    rm -rf -- "$scratch"; printf 'last_phase=%s\n' "$phase" >> "$out/status.txt"; printf 'runner_exit=%s\nrelease_gate=BLOCKED\n' "$rc" >> "$out/status.txt"; python3 - "$out" <<'PY'
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import sys
p=Path(sys.argv[1]);z=p.with_suffix('.zip')
with ZipFile(z,'w',ZIP_DEFLATED) as a:
    for f in sorted(p.iterdir()):
        if f.is_file() and not f.is_symlink():a.write(f,f.relative_to(p.parent))
print('Evidence ZIP:',z)
PY
exit "$rc"; }
trap finish EXIT
trap 'exit 130' INT; trap 'exit 143' TERM
source scripts/qa_resources_030rc2.sh
fail(){ echo "STOP: $*" >&2; echo "$*" >> "$out/status.txt"; exit 2; }
resource_guard(){
    local mem swap
    mem=$(awk '$1=="MemAvailable:"{print $2}' /proc/meminfo); swap=$(awk '$1=="SwapFree:"{print $2}' /proc/meminfo)
    [[ "$mem" =~ ^[0-9]+$ && "$mem" -ge 512000 && "$swap" =~ ^[0-9]+$ ]] || fail 'Less than 500 MiB available or unreadable memory counters'
    if ((mem < 917504)); then ((swap >= 524288)) || fail 'Below 896 MiB RAM: at least 512 MiB free swap required'; echo 'WARNING: low-memory QA; swapping/OOM possible'; fi
}
old=sha256:6c332f35cad8689c5eac6f3a49e3058546b7c2474ae6de385d57122393089faf
pg=sha256:f9cf3e1f0066f0eb0c48707d864f0ac5941e9ff454a072077d97a4d278d07d73
for img in "$old" "$pg"; do [[ $(docker image inspect -f '{{.Id}} {{.Os}}/{{.Architecture}}' "$img") == "$img linux/amd64" ]] || fail "Missing exact synthetic baseline: $img"; done
for tag in xtrapec-api:0.8.2 xtrapec-web:0.8.2; do
    if docker image inspect "$tag" >/dev/null 2>&1; then fail "Candidate tag already exists: $tag; preserve and inspect rather than overwrite"; fi
done
resource_guard
sha256sum -c SOURCE_SHA256SUMS.txt > "$out/source-checksums.txt"
free -h > "$out/memory-before.txt"
run(){ local label=$1 rc=0; shift; printf '\n=== %s ===\n' "$label"; "$@" > "$out/$label.log" 2>&1 || rc=$?; printf '%s exit=%s\n' "$label" "$rc" | tee -a "$out/status.txt"; tail -n 20 "$out/$label.log"; return "$rc"; }
# Pinned bases from the successful Alpine lab; no automatic fallback or pull.
resolve(){ local tag=$1 ref=$2; docker image inspect "$ref" >/dev/null || { echo "Missing pinned local base: $ref" >&2; return 2; }; printf '%s %s\n' "$tag" "$ref" >> "$out/base-digests.txt"; printf '%s' "$ref"; }
build(){ local py rb node nginx; py=$(resolve python:3.13-alpine python@sha256:9ef1a599f863231c3d91e941389bfdc4a2d6070557243d54df1a4e57015b960e) || return $?; rb=$(resolve rclone/rclone:1.76.0 rclone/rclone@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466) || return $?; node=$(resolve node:22-alpine node@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a) || return $?; nginx=$(resolve nginx:stable-alpine nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3) || return $?; docker build --target dependencies --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$deps" ./backend || return $?; docker build --target runtime --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$api" ./backend || return $?; docker build --target qa --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$runner" ./backend || return $?; docker build --pull=false "${qa_build_args[@]}" --build-arg "NODE_BASE=$node" --build-arg "NGINX_BASE=$nginx" -t "$web" ./frontend || return $?; docker image inspect "$api" "$web" --format '{{.RepoTags}} {{.Id}}' > "$out/images.txt"; }
phase=build
run build build || exit 2
phase=regression
api_id=$(docker image inspect --format '{{.Id}}' "$api"); web_id=$(docker image inspect --format '{{.Id}}' "$web")
regression(){ docker run --rm --pull never --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests; }
fail=0
run api-import docker run --rm --pull never --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:///:memory: --entrypoint python "$api_id" -c 'import app.main; print("API import PASS")' || fail=1
run regression regression || fail=1
run sqlite-migration docker run --rm --pull never --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:////tmp/qa.sqlite --entrypoint sh "$api_id" -ec 'alembic upgrade 024_storage_monitor; alembic upgrade 026_html_composer; alembic upgrade 028_installation_mode; alembic upgrade 029_recovery_preferences; alembic upgrade head; alembic upgrade head; python -c "import sqlite3; c=sqlite3.connect(\"/tmp/qa.sqlite\"); assert c.execute(\"SELECT version_num FROM alembic_version\").fetchone()[0]==\"036_rule_run_reports\"; assert not c.execute(\"PRAGMA foreign_key_check\").fetchall(); print(\"SQLite migration PASS\")"' || fail=1
run sqlite-encryption-upgrade docker run --rm --pull never --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:///:memory: -v "$ROOT/backend/tests/probe_encryption_upgrade_060.py:/qa-probe.py:ro" --entrypoint python "$api_id" /qa-probe.py || fail=1
[[ $(docker image inspect --format '{{.Id}}' "$api") == "$api_id" && $(docker image inspect --format '{{.Id}}' "$web") == "$web_id" ]] || exit 2
free -h > "$out/memory-after.txt"
if (( fail )); then exit 2; fi


grep -Eq '^395 passed, 4 skipped(, [0-9]+ warnings?)? in [0-9.]+s' "$out/regression.log" || fail 'Unexpected full regression summary'
# Pin the newly built images and regression ancestry. No extra rebuilds for PG.
api=$api_id; web=$web_id; runner=$(docker image inspect -f '{{.Id}}' "$runner")
for img in "$api" "$web" "$runner"; do [[ $(docker image inspect -f '{{.Id}} {{.Os}}/{{.Architecture}}' "$img") == "$img linux/amd64" ]] || fail 'Unexpected candidate architecture or identity'; done
layers=$(docker image inspect -f '{{join .RootFS.Layers ","}}' "$deps")
alayers=$(docker image inspect -f '{{join .RootFS.Layers ","}}' "$api")
rlayers=$(docker image inspect -f '{{join .RootFS.Layers ","}}' "$runner")
[[ -n "$layers" && "$alayers" == "$layers,"* && "$rlayers" == "$layers,"* ]] || fail 'Regression ancestry mismatch'
printf '%s\n' "$api" "$web" "$runner" "$old" "$pg" > "$out/exact-images.txt"
resource_guard

phase=isolated-postgres
if docker container inspect "$name-app" >/dev/null 2>&1 || docker container inspect "$name-db" >/dev/null 2>&1 || docker volume inspect "$name-mail" >/dev/null 2>&1 || docker network inspect "$name" >/dev/null 2>&1; then fail 'Unexpected QA name collision'; fi
app_owned=1
net=$(docker network create --internal "$name")
vol=$(docker volume create "$name-mail")
pw=$(python3 -c 'import secrets;print(secrets.token_hex(24))')
cid=$(docker run -d --pull never --name "$name-db" --network "$net" --network-alias qa-pg --memory 384m --cpus 1 --pids-limit 128 -e POSTGRES_USER=qa -e POSTGRES_DB=qa_synthetic -e POSTGRES_PASSWORD="$pw" "$pg" -c shared_buffers=32MB -c max_connections=20 -c statement_timeout=60000 -c lock_timeout=15000)
pg_exec(){ docker exec "$cid" sh -ec 'export PGPASSWORD="$POSTGRES_PASSWORD"; exec "$@"' sh "$@"; }
ready=0
for i in $(seq 1 60); do
    if pg_exec psql -X -h 127.0.0.1 -U qa -d qa_synthetic -Atc "SELECT current_setting('server_version_num')::int / 10000" 2>/dev/null | grep -qx 17; then ready=1; break; fi
    sleep 1
done
[[ "$ready" == 1 ]] || fail 'Isolated PostgreSQL 17 not ready'
for db in qa_upgrade qa_restored qa_fresh; do pg_exec createdb -h 127.0.0.1 -U qa "$db"; done
key=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE=
app(){ local img=$1 db=$2; shift 2; local entry=$1; shift; local url="postgresql+psycopg://qa:$pw@qa-pg:5432/$db"; docker run --rm --pull never --name "$name-app" --network "$net" --workdir /app --memory 384m --cpus 1 --pids-limit 128 --cap-drop ALL --security-opt no-new-privileges \
    -e PYTHONPATH=/app:/qa-tests -e DATABASE_MODE=integrated -e DATABASE_URL="$url" -e XTRAPEC_TEST_PG_URL="$url" -e COOKIE_SECURE=false -e UPDATE_AUTO_CHECK=false -e APP_ENCRYPTION_KEY="$key" -e STORAGE_ROOT=/data/mail \
    -v "$vol:/data/mail" -v "$ROOT/scripts/qa_probe_082.py:/qa-probe.py:ro" -v "$ROOT/scripts/qa_pg_admin_proof_082.py:/qa-extra/test_pg_admin_proof_070.py:ro" -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint "$entry" "$img" "$@"; }
run(){ phase=$1; shift; echo "=== $phase ==="; local rc=0; "$@" > "$out/$phase.log" 2>&1 || rc=$?; tail -n 30 "$out/$phase.log"; printf '%s exit=%s\n' "$phase" "$rc" >> "$out/status.txt"; [[ $rc == 0 ]] || fail "$phase failed"; }
run fresh app "$api" qa_fresh sh -ec 'alembic upgrade head; alembic upgrade head; python -c "from app.database import SessionLocal; from sqlalchemy import text; d=SessionLocal(); assert d.scalar(text(\"SELECT version_num FROM alembic_version\"))==\"036_rule_run_reports\"; print(\"PASS fresh 036\")"'
run seed app "$old" qa_upgrade sh -ec 'alembic upgrade head; python /qa-probe.py seed'
phase=dump-restore
# Clone synthetic 035 with PostgreSQL logical dump; no production DB or mail volume.
pg_exec pg_dump -h 127.0.0.1 -U qa --no-owner --no-privileges qa_upgrade > "$scratch/encrypted.sql"
if grep -aiEq 'XtraPECSentinel080Alpha|sentinel080alpha@example\.org' "$scratch/encrypted.sql"; then fail 'Recognizable plaintext in synthetic logical dump'; fi
docker exec -i "$cid" sh -ec 'PGPASSWORD="$POSTGRES_PASSWORD" exec psql -X -v ON_ERROR_STOP=1 -h 127.0.0.1 -U qa -d qa_restored' < "$scratch/encrypted.sql" > "$out/restore.log" 2>&1
run restored035 app "$old" qa_restored python /qa-probe.py before
run upgrade036 app "$api" qa_restored sh -ec 'alembic upgrade head; python /qa-probe.py after'
run repeat036 app "$api" qa_restored sh -ec 'alembic upgrade head; python /qa-probe.py repeat'
phase=compare
expected=$(grep -E '^FINGERPRINT [0-9a-f]{64} tables=69 rows=[0-9]+ files=5$' "$out/seed.log")
[[ -n "$expected" ]] || fail 'Missing 035 fingerprint'
for step in restored035 upgrade036 repeat036; do
    actual=$(grep -E '^FINGERPRINT [0-9a-f]{64} tables=69 rows=[0-9]+ files=5$' "$out/$step.log")
    [[ "$expected" == "$actual" ]] || fail "Existing data or encrypted files changed: $step"
done
printf '%s\nPASS: all pre-existing rows and encrypted file bytes identical.\n' "$expected" | tee "$out/compare.log"
echo 'compare exit=0' >> "$out/status.txt"
run targeted app "$runner" qa_synthetic python -m pytest -q -p no:cacheprovider /qa-tests/test_acceptance_050.py /qa-tests/test_acceptance_060.py /qa-tests/test_acceptance_070.py /qa-tests/test_acceptance_071.py /qa-tests/test_acceptance_080.py /qa-tests/test_acceptance_081.py /qa-tests/test_assignment_rejection_082.py /qa-tests/test_postgres_locks_030b24.py /qa-extra/test_pg_admin_proof_070.py
grep -Eq '(^|[ =])60 passed([, =]|$)' "$out/targeted.log" || fail 'Expected 60 focused PostgreSQL tests without skips'
if grep -Eq '[0-9]+ (skipped|failed|errors?)' "$out/targeted.log"; then fail 'Unexpected skips/failures in focused suite'; fi
phase=tags
for tag in xtrapec-api:0.8.2 xtrapec-web:0.8.2; do
    expected=$api; [[ "$tag" != xtrapec-web:0.8.2 ]] || expected=$web
    existing=$(docker image inspect -f '{{.Id}}' "$tag" 2>/dev/null) || existing=''
    [[ -z "$existing" || "$existing" == "$expected" ]] || fail "Conflicting candidate tag: $tag"
    if [[ -z "$existing" ]]; then docker tag "$expected" "$tag"; fi
    [[ $(docker image inspect -f '{{.Id}}' "$tag") == "$expected" ]] || fail "Tag verification failed: $tag"
    docker image inspect -f '{{.RepoTags}} {{.Id}}' "$tag" | tee -a "$out/tags.txt"
done
free -h > "$out/memory-after.txt"
phase=complete
printf 'Development and synthetic PostgreSQL checks PASS. Public/production gate BLOCKED; no deploy.\n' | tee -a "$out/status.txt"
exit 3
