#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
# Sequential isolated QA; no deployment or production volumes.
bash scripts/build_local_0.3.0-beta.28.sh
out=$(mktemp -d "$PWD/qa-regression-XXXXXXXX")
source scripts/qa_resources_030b28.sh
id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
image="xtrapec-qa:beta28-regression-$id"
trap 'docker image rm "$image" >/dev/null 2>&1 || true' EXIT
printf 'FROM xtrapec-api:0.3.0-beta.28\nUSER root\nRUN python -m pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1 && python -m pip check\nUSER app\n' | docker build "${qa_build_args[@]}" -t "$image" -f - "$out" 2>&1 | tee "$out/runner-build.log"
fail=0
if ! docker run --rm --network none "${qa_run_args[@]}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$PWD/backend/tests:/qa-tests:ro" --entrypoint python "$image" -m pytest -q -p no:cacheprovider /qa-tests 2>&1 | tee "$out/backend.log"; then fail=1; fi
if ! bash scripts/security_review_030b28.sh; then fail=1; fi
if ((fail)); then echo "BLOCKED: review regression and scan evidence. $out"; exit 1; fi
echo "Candidate checks passed; manual review and PostgreSQL retest still required. $out"
