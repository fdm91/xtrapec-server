#!/usr/bin/env bash
# Development build and offline regression only. No Compose, real DB, SMTP or publication.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-040rc3-dev-XXXXXXXX"); runid=${out##*/}; runid=${runid,,}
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
resolve(){ local tag=$1 ref; docker pull "$tag" >&2 || return $?; ref=$(docker image inspect --format '{{index .RepoDigests 0}}' "$tag") || return $?; [[ "$ref" =~ @sha256:[a-f0-9]{64}$ ]] || return 2; printf '%s %s\n' "$tag" "$ref" >> "$out/base-digests.txt"; printf '%s' "$ref"; }
build(){ local py rb node nginx; py=$(resolve python:3.13-slim-trixie) || return $?; rb=$(resolve rclone/rclone:1.76.0) || return $?; node=$(resolve node:22-alpine) || return $?; nginx=$(resolve nginx:stable-alpine) || return $?; docker build --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$api" ./backend || return $?; docker build --pull=false "${qa_build_args[@]}" --build-arg "NODE_BASE=$node" --build-arg "NGINX_BASE=$nginx" -t "$web" ./frontend || return $?; docker image inspect "$api" "$web" --format '{{.RepoTags}} {{.Id}}' > "$out/images.txt"; }
run build build || exit 2
api_id=$(docker image inspect --format '{{.Id}}' "$api"); web_id=$(docker image inspect --format '{{.Id}}' "$web")
regression(){ printf 'FROM %s\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' "$api" | docker build --pull=false "${qa_build_args[@]}" -t "$runner" -f - "$scratch" || return $?; docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests; }
fail=0
run api-import docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:///:memory: --entrypoint python "$api_id" -c 'import app.main; print("API import PASS")' || fail=1
run regression regression || fail=1
run sqlite-migration docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:////tmp/qa.sqlite --entrypoint sh "$api_id" -ec 'alembic upgrade 024_storage_monitor; alembic upgrade 026_html_composer; alembic upgrade head; python -c "import sqlite3; c=sqlite3.connect(\"/tmp/qa.sqlite\"); assert c.execute(\"SELECT version_num FROM alembic_version\").fetchone()[0]==\"027_impersonation\"; assert not c.execute(\"PRAGMA foreign_key_check\").fetchall(); print(\"SQLite migration PASS\")"' || fail=1
[[ $(docker image inspect --format '{{.Id}}' "$api") == "$api_id" && $(docker image inspect --format '{{.Id}}' "$web") == "$web_id" ]] || exit 2
free -h > "$out/memory-after.txt"
if (( fail )); then exit 2; fi
printf 'Development checks PASS only. PostgreSQL, real browser passkey, real PST, SPA and security pending. No deploy.\n' | tee -a "$out/status.txt"
exit 3
