#!/usr/bin/env bash
# Isolated PostgreSQL QA. Does not inspect or connect to any production container or volume.
set -Eeuo pipefail
umask 077
# Run only on a resource-appropriate lab host; no production data or mounts.
cd "$(dirname "$0")/.."; ROOT="$PWD"
profile=smoke; messages=1000; users=20
[[ $# == 0 ]] || exit 2
: "${QA_RC2_OUT:?Run through check_candidate_030rc2.sh}"
: "${QA_RC2_PG_IMAGE:?Missing isolated candidate}"
: "${QA_RC2_PG_ID:?Missing isolated image ID}"
[[ "$QA_RC2_OUT" == "$ROOT"/qa-rc2-* && -d "$QA_RC2_OUT" ]] || exit 2
[[ "$QA_RC2_PG_IMAGE" =~ ^xtrapec-postgres:0\.3\.0-rc\.2$ ]] || exit 2
source scripts/qa_resources_030rc2.sh
command -v docker >/dev/null; command -v python3 >/dev/null
api=xtrapec-api:0.3.0-rc.2
pg_image=$QA_RC2_PG_IMAGE
[[ $(docker image inspect --format '{{.Id}}' "$pg_image") == "$QA_RC2_PG_ID" ]] || exit 2
: "${QA_RC2_API_ID:?Missing isolated API image ID}"
[[ $(docker image inspect --format '{{.Id}}' "$api") == "$QA_RC2_API_ID" ]] || exit 2
docker image inspect "$pg_image" >/dev/null
docker image inspect "$api" >/dev/null
# Use only fresh resources whose IDs are recorded by this script; no named volumes/host ports.
out=$(mktemp -d "$QA_RC2_OUT/pg-smoke-XXXXXXXX")
net=''; pg=''; runner=''; image=''; tls_scratch=''; tls_runner=''; upgrade_scratch=''; id=$(python3 -c 'import secrets;print(secrets.token_hex(6))')
cleanup(){ [[ -z "$upgrade_scratch" ]] || rm -rf -- "$upgrade_scratch"; [[ -z "$tls_runner" ]] || docker rm -f "$tls_runner" >/dev/null 2>&1 || true; [[ -z "$tls_scratch" ]] || rm -rf -- "$tls_scratch"; [[ -z "$runner" ]] || docker rm -f "$runner" >/dev/null 2>&1 || true; [[ -z "$pg" ]] || docker rm -fv "$pg" >/dev/null 2>&1 || true; [[ -z "$net" ]] || docker network rm "$net" >/dev/null 2>&1 || true; [[ -z "$image" ]] || docker image rm "$image" >/dev/null 2>&1 || true; }
on_exit(){
  local status=$?
  trap - EXIT
  if (( status != 0 )); then
    printf 'QA failed (exit %s). Evidence: %s\n' "$status" "$out" >&2
    if [[ -n "$pg" ]]; then
      docker logs --tail 150 "$pg" 2>&1 | sed "s/${password:-QA_PASSWORD_NOT_SET}/[QA-REDACTED]/g" > "$out/postgres-server.log" || true
      docker inspect -f 'status={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}}' "$pg" > "$out/postgres-state.txt" 2>/dev/null || true
    fi
  fi
  rm -f -- "$out/recovery-test.dump"
  cleanup
  exit "$status"
}
trap on_exit EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# All PostgreSQL CLI operations use TCP and the disposable container's password.
# Never accept the temporary Unix-socket-only postmaster during initialization.
pg_cli(){
  docker exec "$pg" sh -ec 'export PGPASSWORD="$POSTGRES_PASSWORD" PGCONNECT_TIMEOUT=3; exec "$@"' sh "$@"
}
pg_cli_input(){
  docker exec -i "$pg" sh -ec 'export PGPASSWORD="$POSTGRES_PASSWORD" PGCONNECT_TIMEOUT=3; exec "$@"' sh "$@"
}
# A separate image has test-only dependencies. No production secrets or mounts.
image="xtrapec-qa:rc2-$id"
printf 'FROM %s\nUSER root\nRUN pip install --no-cache-dir pytest==9.0.2 httpx==0.28.1\nUSER app\n' "$api" | DOCKER_BUILDKIT=0 docker build --pull=false "${qa_build_args[@]}" -t "$image" -f - "$out"
net=$(docker network create --internal "xtrapec-qa-$id")
password=$(python3 -c 'import secrets;print(secrets.token_hex(24))')
pg=$(docker run --pull never -d --network "$net" --network-alias qa-pg --network-alias qa-pg-wrong --memory "${QA_PG_DB_MEMORY:-384m}" --cpus "${QA_CPUS:-1}" -e POSTGRES_USER=qa -e "POSTGRES_PASSWORD=$password" -e POSTGRES_DB=xtrapec_qa_source "$QA_RC2_PG_ID")
ready=false
for i in $(seq 1 120); do
  if probe=$(pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_source -c 'SELECT 1' 2>/dev/null) && [[ "$probe" == 1 ]]; then
    ready=true
    break
  fi
  sleep 1
done
if [[ "$ready" != true ]]; then
  echo 'PostgreSQL did not accept authenticated TCP connections.' >&2
  exit 1
fi
printf 'PostgreSQL authenticated TCP readiness PASS\n' | tee "$out/postgres-readiness.log"
# Separate database and synthetic EML; actual previously tested beta30 image required.
old_id=sha256:0f9d50e8d0e9b42cd1169d2ec78bad9295966d573786cdd978a8d2dee81566cb
[[ $(docker image inspect --format '{{.Id}}' "$old_id") == "$old_id" ]] || { echo 'BLOCKED: exact beta30 API baseline missing'; exit 2; }
pg_cli createdb -h 127.0.0.1 -U qa xtrapec_qa_upgrade
upgrade_scratch=$(mktemp -d); chmod 0777 "$upgrade_scratch"
upgrade_url="postgresql+psycopg://qa:$password@qa-pg:5432/xtrapec_qa_upgrade"
upgrade_run(){
  docker run --rm --pull never --network "$net" --memory "${QA_PG_RUN_MEMORY:-512m}" --cpus "${QA_CPUS:-1}" --cap-drop ALL --security-opt no-new-privileges -e "DATABASE_URL=$upgrade_url" -e XTRAPEC_ISOLATED_QA=yes -e PYTHONPATH=/app -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$upgrade_scratch:/qa-upgrade" -v "$ROOT/scripts/qa_upgrade_030rc2.py:/qa-upgrade.py:ro" --entrypoint sh "$1" -ec "alembic upgrade head && python /qa-upgrade.py $2"
}
{ upgrade_run "$old_id" seed && upgrade_run "$QA_RC2_API_ID" verify && upgrade_run "$QA_RC2_API_ID" verify; } 2>&1 | sed -u "s/$password/[QA-REDACTED]/g" | tee "$out/upgrade-beta30-rc2.log"
grep -q '^Beta30 to RC2 upgrade PASS' "$out/upgrade-beta30-rc2.log"
pg_cli createdb -h 127.0.0.1 -U qa xtrapec_qa_recovery
url="postgresql+psycopg://qa:$password@qa-pg:5432/xtrapec_qa_source"
runner=$(docker create --network "$net" --memory "${QA_PG_RUN_MEMORY:-512m}" --cpus "${QA_CPUS:-1}" --cap-drop ALL --security-opt no-new-privileges -e "DATABASE_URL=$url" -e "XTRAPEC_TEST_PG_URL=$url" -e XTRAPEC_ISOLATED_QA=yes -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/app -e COOKIE_SECURE=false -v "$ROOT/backend/tests:/qa-tests:ro" -v "$ROOT/scripts/qa_pg_030rc2.py:/qa-pg.py:ro" --entrypoint sh "$image" -ec "python -m pytest -q -p no:cacheprovider /qa-tests/test_postgres_locks_030b24.py && python /qa-pg.py --messages $messages --users $users --readers 1 --repeats 5")
# Output can include SQL exception details but contains exclusively synthetic data; do not export credentials.
if ! docker start -a "$runner" 2>&1 | sed -u "s/$password/[QA-REDACTED]/g" | tee "$out/postgres.log"; then echo "QA failed: $out/postgres.log"; exit 1; fi
[[ $(docker inspect -f '{{.State.ExitCode}}' "$runner") == 0 ]]
grep -q '^QA_REPORT=' "$out/postgres.log"
# Native dump/restore of the small recovered QA DB (not the 500k-row stress dataset).
pg_cli pg_dump -h 127.0.0.1 -U qa -Fc --no-owner --no-privileges xtrapec_qa_recovery > "$out/recovery-test.dump"
pg_cli createdb -h 127.0.0.1 -U qa xtrapec_qa_native
pg_cli_input pg_restore -h 127.0.0.1 -U qa --exit-on-error --no-owner --no-privileges -d xtrapec_qa_native < "$out/recovery-test.dump"
query="select (select count(*) from users),(select count(*) from messages),(select count(*) from mailbox_grants),(select version_num from alembic_version),(select count(*) from mailboxes where active),(select count(*) from messages where delivery_status='unknown')"
expected=$(pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_recovery -c "$query")
actual=$(pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_native -c "$query")
[[ "$expected" == "$actual" && "$actual" == '2|1|1|024_storage_monitor|0|1' ]]
printf 'Native restore parity PASS: %s\n' "$actual" | tee "$out/native-restore.log"
rm -f "$out/recovery-test.dump"  # exclusively our disposable synthetic dump
# Reuse the same disposable PG server, but create a distinct database owned by a
# non-elevated login. Test external mode with real TLS and wrong-host rejection.
command -v openssl >/dev/null
tls_scratch=$(mktemp -d)
mkdir -m 0755 "$tls_scratch/client"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=XtraPEC-QA-CA -keyout "$tls_scratch/ca.key" -out "$tls_scratch/client/ca.pem" > /dev/null 2>&1
openssl req -newkey rsa:2048 -nodes -subj /CN=qa-pg -keyout "$tls_scratch/server.key" -out "$tls_scratch/server.csr" >/dev/null 2>&1
printf 'subjectAltName=DNS:qa-pg\nextendedKeyUsage=serverAuth\n' > "$tls_scratch/extensions"
openssl x509 -req -in "$tls_scratch/server.csr" -CA "$tls_scratch/client/ca.pem" -CAkey "$tls_scratch/ca.key" -CAcreateserial -days 1 -extfile "$tls_scratch/extensions" -out "$tls_scratch/server.crt" >/dev/null 2>&1
docker exec -u 0 "$pg" mkdir -p /tmp/xtrapec-qa-tls
docker cp "$tls_scratch/server.crt" "$pg:/tmp/xtrapec-qa-tls/server.crt"
docker cp "$tls_scratch/server.key" "$pg:/tmp/xtrapec-qa-tls/server.key"
docker exec -u 0 "$pg" sh -ec 'chown -R postgres:postgres /tmp/xtrapec-qa-tls; chmod 700 /tmp/xtrapec-qa-tls; chmod 600 /tmp/xtrapec-qa-tls/server.key; chmod 644 /tmp/xtrapec-qa-tls/server.crt'
pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_source -c "ALTER SYSTEM SET ssl_cert_file='/tmp/xtrapec-qa-tls/server.crt'" -c "ALTER SYSTEM SET ssl_key_file='/tmp/xtrapec-qa-tls/server.key'" -c 'ALTER SYSTEM SET ssl=on' -c 'SELECT pg_reload_conf()' > /dev/null
for i in $(seq 1 30); do
  [[ $(pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_source -c 'SHOW ssl') == on ]] && break
  sleep 1
done
[[ $(pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_source -c 'SHOW ssl') == on ]]
printf '%s\n' "$password" > "$tls_scratch/client/password"
chmod 0444 "$tls_scratch/client/password" "$tls_scratch/client/ca.pem"
pg_cli psql -h 127.0.0.1 -XAt -v ON_ERROR_STOP=1 -U qa -d xtrapec_qa_source -c "CREATE ROLE qa_external LOGIN PASSWORD '$password' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS" > /dev/null
pg_cli createdb -h 127.0.0.1 -U qa --owner=qa_external xtrapec_qa_external
tls_runner=$(docker create --network "$net" --memory "${QA_PG_RUN_MEMORY:-512m}" --cpus "${QA_CPUS:-1}" --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_MODE=external -e POSTGRES_HOST=qa-pg -e POSTGRES_DB=xtrapec_qa_external -e POSTGRES_USER=qa_external -e POSTGRES_PASSWORD_FILE=/qa-secret/password -e POSTGRES_SSLROOTCERT=/qa-secret/ca.pem -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= -v "$tls_scratch/client:/qa-secret:ro" -v "$ROOT/scripts/qa_external_db_030rc2.py:/qa-external.py:ro" --entrypoint sh "$QA_RC2_API_ID" -ec 'alembic upgrade head && python /qa-external.py')
docker start -a "$tls_runner" 2>&1 | sed -u "s/$password/[QA-REDACTED]/g" | tee "$out/external-tls.log"
[[ $(docker inspect -f '{{.State.ExitCode}}' "$tls_runner") == 0 ]]
grep -q '^External PostgreSQL verify-full PASS' "$out/external-tls.log"
printf 'PASS: isolated PostgreSQL %s. Evidence: %s\n' "$profile" "$out"
