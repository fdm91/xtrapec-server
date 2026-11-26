#!/usr/bin/env bash
# Development build and offline regression only. No Compose, real DB, SMTP or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-071-dev-XXXXXXXX"); runid=${out##*/}; runid=${runid,,}
api="xtrapec-qa-api:$runid"; web="xtrapec-qa-web:$runid"; runner="xtrapec-qa-regression:$runid"
scratch=$(mktemp -d)
finish(){ local rc=$?; trap - EXIT; rm -rf -- "$scratch"; printf 'runner_exit=%s\nrelease_gate=BLOCKED\n' "$rc" >> "$out/status.txt"; python3 - "$out" <<'PY'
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
sha256sum -c SOURCE_SHA256SUMS.txt > "$out/source-checksums.txt"
free -h > "$out/memory-before.txt"
run(){ local label=$1 rc=0; shift; printf '\n=== %s ===\n' "$label"; "$@" > "$out/$label.log" 2>&1 || rc=$?; printf '%s exit=%s\n' "$label" "$rc" | tee -a "$out/status.txt"; tail -n 20 "$out/$label.log"; return "$rc"; }
# Historical RC3 build base digests, verified locally; no automatic fallback or pull.
resolve(){ local tag=$1 ref=$2; docker image inspect "$ref" >/dev/null || { echo "Missing pinned local base: $ref" >&2; return 2; }; printf '%s %s\n' "$tag" "$ref" >> "$out/base-digests.txt"; printf '%s' "$ref"; }
build(){ local py rb node nginx; py=$(resolve python:3.13-slim-trixie python@sha256:7249d5587b78209a006dc4a3b5340678f84ea729239193aa559962cd8c1fce50) || return $?; rb=$(resolve rclone/rclone:1.76.0 rclone/rclone@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466) || return $?; node=$(resolve node:22-alpine node@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a) || return $?; nginx=$(resolve nginx:stable-alpine nginx@sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3) || return $?; docker build --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$api" ./backend || return $?; docker build --pull=false "${qa_build_args[@]}" --build-arg "NODE_BASE=$node" --build-arg "NGINX_BASE=$nginx" -t "$web" ./frontend || return $?; docker image inspect "$api" "$web" --format '{{.RepoTags}} {{.Id}}' > "$out/images.txt"; }
run build build || exit 2
api_id=$(docker image inspect --format '{{.Id}}' "$api"); web_id=$(docker image inspect --format '{{.Id}}' "$web")
regression(){ printf 'FROM %s\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' "$api" | docker build --pull=false "${qa_build_args[@]}" -t "$runner" -f - "$scratch" || return $?; docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests; }
fail=0
run api-import docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:///:memory: --entrypoint python "$api_id" -c 'import app.main; print("API import PASS")' || fail=1
run regression regression || fail=1
run sqlite-migration docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:////tmp/qa.sqlite --entrypoint sh "$api_id" -ec 'alembic upgrade 024_storage_monitor; alembic upgrade 026_html_composer; alembic upgrade 028_installation_mode; alembic upgrade 029_recovery_preferences; alembic upgrade head; alembic upgrade head; python -c "import sqlite3; c=sqlite3.connect(\"/tmp/qa.sqlite\"); assert c.execute(\"SELECT version_num FROM alembic_version\").fetchone()[0]==\"034_password_change_required\"; assert not c.execute(\"PRAGMA foreign_key_check\").fetchall(); print(\"SQLite migration PASS\")"' || fail=1
run sqlite-encryption-upgrade docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:///:memory: -v "$ROOT/backend/tests/probe_encryption_upgrade_060.py:/qa-probe.py:ro" --entrypoint python "$api_id" /qa-probe.py || fail=1
[[ $(docker image inspect --format '{{.Id}}' "$api") == "$api_id" && $(docker image inspect --format '{{.Id}}' "$web") == "$web_id" ]] || exit 2
free -h > "$out/memory-after.txt"
if (( fail )); then exit 2; fi
printf 'Development checks PASS only. PostgreSQL, real browser passkey, real PST, SPA and security pending. No deploy.\n' | tee -a "$out/status.txt"
exit 3
