#!/usr/bin/env bash
# Resume REV1 after backend allowlist fix. Reuse exact compiled Web; never touch live stack.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."; ROOT=$PWD
command -v docker >/dev/null; command -v python3 >/dev/null
out=$(mktemp -d "$ROOT/qa-040rc3-rev2-XXXXXXXX"); runid=${out##*/}; runid=${runid,,}
api="xtrapec-qa-api:$runid"; runner="xtrapec-qa-regression:$runid"
old_api='sha256:851ff0b650ee54391cb9e71e354a0d80d4c4848dedd97bc68672029424306496'
web='xtrapec-qa-web:qa-040rc3-dev-bohhazos'
web_id='sha256:8139d942449fd018e2147c35eeeeb12b76c0cb5aa3b818f4ba53d109053b9017'
py='python@sha256:7249d5587b78209a006dc4a3b5340678f84ea729239193aa559962cd8c1fce50'
rb='rclone/rclone@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466'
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
run(){ local label=$1 rc=0; shift; printf '\n=== %s ===\n' "$label"; "$@" > "$out/$label.log" 2>&1 || rc=$?; printf '%s exit=%s\n' "$label" "$rc" | tee -a "$out/status.txt"; tail -n 20 "$out/$label.log"; return "$rc"; }
preflight(){
    sha256sum -c SOURCE_SHA256SUMS.txt > "$out/source-checksums.txt" || return 2
    sha256sum SOURCE_SHA256SUMS.txt > "$out/source-manifest.sha256"
    # All 85 frontend file hashes must match the actual REV1 build source.
    local fh
    fh=$(grep '  frontend/' SOURCE_SHA256SUMS.txt | sha256sum | cut -d' ' -f1) || return 2
    [[ "$fh" == '1d8a5139d430bc58e870f4d7ba45ddf6f08d49b0a050f275d456720a26fa2bb9' ]] || { echo 'Frontend changed; cannot reuse REV1 Web.'; return 2; }
    [[ $(docker image inspect --format '{{.Id}}' xtrapec-qa-api:qa-040rc3-dev-bohhazos) == "$old_api" ]] || { echo 'REV1 API image missing or changed.'; return 2; }
    [[ $(docker image inspect --format '{{.Id}}' "$web") == "$web_id" ]] || { echo 'REV1 Web image missing or changed.'; return 2; }
    docker image inspect "$py" "$rb" --format '{{.Id}} {{.RepoDigests}}' > "$out/base-digests.txt" || { echo 'Original pinned bases missing; no automatic pull.'; return 2; }
    printf 'Prior evidence: qa-040rc3-dev-bOhhaZos.zip\nOriginal Web reused; no Web build or base pull.\n'
    printf '%s %s\n' "$web" "$web_id" > "$out/reused-web.txt"
}
run preflight preflight || exit 2
source scripts/qa_resources_030rc2.sh
free -h > "$out/memory-before.txt"
build_api(){ docker build --pull=false "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rb" -t "$api" ./backend; }
run build-api build_api || exit 2
api_id=$(docker image inspect --format '{{.Id}}' "$api")
[[ "$api_id" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2
printf '%s %s\n%s %s\n' "$api" "$api_id" "$web" "$web_id" > "$out/images.txt"
common=(--rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE=)
api_import(){
    docker run "${common[@]}" --entrypoint python "$api_id" -c 'import hashlib; from pathlib import Path; import app.main; from app.services.impersonation import preview_read_allowed; assert hashlib.sha256(Path("/app/app/services/impersonation.py").read_bytes()).hexdigest()=="bb37c95df5f3c0fce03a8ceb821a6271228d5754e8fe81328924a94849524062"; assert preview_read_allowed("GET","/api/v1/messages"); assert not preview_read_allowed("POST","/api/v1/messages/send"); print("API import and patched file integrity PASS")'
}
regression(){
    printf 'FROM %s\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' "$api" | docker build --pull=false "${qa_build_args[@]}" -t "$runner" -f - "$scratch" || return $?
    docker image inspect --format '{{.Id}}' "$runner" > "$out/regression-image-id.txt" || return $?
    docker run "${common[@]}" -v "$ROOT/backend/tests:/qa-tests:ro" --entrypoint python "$runner" -m pytest -q -p no:cacheprovider /qa-tests
}
fail=0
run api-import api_import || fail=1
run regression regression || fail=1
run sqlite-migration docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e DATABASE_URL=sqlite+pysqlite:////tmp/qa.sqlite --entrypoint sh "$api_id" -ec 'alembic upgrade 024_storage_monitor; alembic upgrade 026_html_composer; alembic upgrade head; python -c "import sqlite3; c=sqlite3.connect(\"/tmp/qa.sqlite\"); assert c.execute(\"SELECT version_num FROM alembic_version\").fetchone()[0]==\"027_impersonation\"; assert not c.execute(\"PRAGMA foreign_key_check\").fetchall(); print(\"SQLite migration PASS\")"' || fail=1
[[ $(docker image inspect --format '{{.Id}}' "$api") == "$api_id" && $(docker image inspect --format '{{.Id}}' "$web") == "$web_id" ]] || exit 2
free -h > "$out/memory-after.txt"
if (( fail )); then exit 2; fi
printf 'Development checks PASS only. Prior Web build retained; PostgreSQL, browser passkey, PST, SPA and security pending. No deploy.\n' | tee -a "$out/status.txt"
exit 3
