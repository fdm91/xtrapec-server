#!/usr/bin/env bash
# Exact integration image tests; isolated disposable runner only.
set -Eeuo pipefail
[[ "$GITHUB_REPOSITORY" == fdm91github/xtrapec && "$GITHUB_REF" == refs/heads/release-integration-083 && "$RUNNER_ENVIRONMENT" == github-hosted && "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]]
test "$#" = 2
candidate=$1
out=$2
S="$PWD/scripts/native_crypto_083"
work=$(mktemp -d "$RUNNER_TEMP/psycopg-integration.XXXXXXXX")
net="xtrapec-native-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
pg="$net-pg"
prefix="xtrapec-native-$GITHUB_RUN_ID"
qa="$prefix:qa"
deps="$prefix:deps"
cleanup() {
  docker rm -f "$pg" >/dev/null 2>&1 || true
  docker network rm "$net" >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT
certs() {
  local host=$1
  mkdir -p "$work/certs" "$work/client" "$work/server"
  chmod 0755 "$work" "$work/certs" "$work/client" "$work/server"
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=XtraPEC-Lab-CA -keyout "$work/ca.key" -out "$work/certs/ca.crt" >/dev/null 2>&1
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=XtraPEC-Wrong-CA -keyout "$work/wrong.key" -out "$work/certs/wrong-ca.crt" >/dev/null 2>&1
  openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$host" -keyout "$work/certs/server.key" -out "$work/server.csr" >/dev/null 2>&1
  printf 'subjectAltName=DNS:%s,DNS:qa-pg\nextendedKeyUsage=serverAuth\n' "$host" > "$work/server.ext"
  openssl x509 -req -in "$work/server.csr" -CA "$work/certs/ca.crt" -CAkey "$work/ca.key" -CAcreateserial -days 1 -extfile "$work/server.ext" -out "$work/certs/server.crt" >/dev/null 2>&1
  cp "$work/certs/ca.crt" "$work/certs/wrong-ca.crt" "$work/client/"
  cp "$work/certs/server.crt" "$work/certs/server.key" "$work/server/"
  chmod 0644 "$work/client/"*.crt "$work/server/server.crt" "$work/certs/"*.crt
}

build_contexts=()
if [[ -n ${XTRAPEC_NATIVE_INPUTS_CONTEXT:-} || -n ${XTRAPEC_RCLONE_CONTEXT:-} ]]; then
  [[ -d "${XTRAPEC_NATIVE_INPUTS_CONTEXT:?missing native context}/out" && -d "${XTRAPEC_RCLONE_CONTEXT:?missing rclone context}/out" ]]
  build_contexts=(--build-context "native_inputs=$XTRAPEC_NATIVE_INPUTS_CONTEXT" --build-context "rclone_build=$XTRAPEC_RCLONE_CONTEXT")
fi

docker buildx build "${build_contexts[@]}" --platform linux/amd64 --load --target qa -t "$qa" backend > "$out/psycopg-qa-build.log" 2>&1 || { tail -n 60 "$out/psycopg-qa-build.log"; exit 1; }
docker buildx build "${build_contexts[@]}" --platform linux/amd64 --load --target dependencies -t "$deps" backend > "$out/psycopg-deps-build.log" 2>&1 || { tail -n 60 "$out/psycopg-deps-build.log"; exit 1; }
layers(){ docker image inspect --format '{{join .RootFS.Layers ","}}' "$1"; }
common=$(layers "$deps")
[[ -n "$common" && $(layers "$candidate") == "$common,"* && $(layers "$qa") == "$common,"* ]]
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$candidate" -ec 'test "$(id -u):$(id -g)" = 10001:10001; test -z "$(command -v gcc || true)"; test -z "$(command -v pg_config || true)"; apk info -v | grep -Fx libpq-18.7-r0; apk info -v | sort; cat /app/psycopg-wheel.sha256 /app/psycopg-pg-config.txt; openssl version' > "$out/psycopg-runtime.txt"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$candidate" -ec 'apk info -v | sort' > "$out/locked-api-apk-inventory.txt"
printf '%s  %s\n' 3b3399795bef84bb6d3c72c0f5603d80553815a2c149a04e5fdd11ec5c509c2f "$out/locked-api-apk-inventory.txt" | sha256sum -c -
docker run --rm --network none --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= --mount "type=bind,src=$PWD/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" -m pytest -q -rs -p no:cacheprovider /app/tests > "$out/psycopg-alpine-regression.log" 2>&1 || { tail -n 60 "$out/psycopg-alpine-regression.log"; exit 1; }
grep -Eq '421 passed, 4 skipped' "$out/psycopg-alpine-regression.log"
docker buildx build --platform linux/amd64 --load -t "$prefix:pg" postgres > "$out/psycopg-postgres-build.log" 2>&1 || { tail -n 60 "$out/psycopg-postgres-build.log"; exit 1; }
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$prefix:pg" > "$out/psycopg-postgres-image.txt"
  certs pg-tls
  uid=$(docker run --rm --network none --entrypoint id "$prefix:pg" -u)
  gid=$(docker run --rm --network none --entrypoint id "$prefix:pg" -g)
  sudo chown "$uid:$gid" "$work/server/server.key"
  sudo chmod 0600 "$work/server/server.key"
  docker network create --internal "$net" >/dev/null
  docker run -d --name "$pg" --network "$net" --network-alias pg-tls --network-alias pg-wrong --network-alias qa-pg -e POSTGRES_USER=xtrapec -e POSTGRES_PASSWORD=ci-test-only -e POSTGRES_DB=xtrapec --tmpfs "/var/lib/postgresql/data:rw,mode=0700,uid=$uid,gid=$gid" --mount "type=bind,src=$work/server,dst=/tls,readonly" "$prefix:pg" postgres -c ssl=on -c ssl_cert_file=/tls/server.crt -c ssl_key_file=/tls/server.key -c ssl_min_protocol_version=TLSv1.2 > /dev/null
  for i in $(seq 1 60); do
    if docker exec "$pg" pg_isready -h 127.0.0.1 -U xtrapec -d xtrapec >/dev/null 2>&1; then break; fi
    sleep 2
  done
  docker exec "$pg" pg_isready -h 127.0.0.1 -U xtrapec -d xtrapec
  docker run --rm --network "$net" --read-only --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$work/client,dst=/tls,readonly" --mount "type=bind,src=$S/probe.py,dst=/probe.py,readonly" --entrypoint python "$candidate" /probe.py > "$out/c-tls.json"
  dburl='postgresql+psycopg://xtrapec:ci-test-only@pg-tls/xtrapec?sslmode=verify-full&sslrootcert=/tls/ca.crt'
  docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$work/client,dst=/tls,readonly" -e "DATABASE_URL=$dburl" -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= --entrypoint sh "$qa" -ec 'alembic upgrade head; alembic upgrade head; python -c "from sqlalchemy import create_engine,text; from app.config import get_settings; e=create_engine(get_settings().database_url); c=e.connect(); assert c.execute(text(\"SELECT version_num FROM alembic_version\")).scalar_one()==\"038_provider_retention\"; assert c.execute(text(\"SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()\")).scalar_one(); print(\"PASS: migration 038, repeat, TLS\")"' > "$out/migration.log" 2>&1 || { tail -n 60 "$out/migration.log"; exit 1; }
  docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$work/client,dst=/tls,readonly" -e DATABASE_URL=sqlite+pysqlite:///:memory: -e "XTRAPEC_TEST_PG_URL=$dburl" -e PYTHONPATH=/app --mount "type=bind,src=$PWD/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" -m pytest -q -p no:cacheprovider /app/tests/test_postgres_locks_030b24.py > "$out/pg-locks.log" 2>&1 || { tail -n 60 "$out/pg-locks.log"; exit 1; }
  grep -Eq '2 passed' "$out/pg-locks.log"

  # Recover the two application-level PostgreSQL concurrency tests skipped by
  # the SQLite suite. Reuse this disposable TLS server, but never its migration
  # database or privileged bootstrap role. The fixture accepts only qa-pg,
  # qa_synthetic and qa; no host ports or external network are available.
  docker exec "$pg" psql -X -v ON_ERROR_STOP=1 -U xtrapec -d xtrapec \
    -c "CREATE ROLE qa LOGIN PASSWORD 'ci-test-only'" \
    -c 'CREATE DATABASE qa_synthetic OWNER qa' > "$out/pg-concurrency-setup.log" 2>&1 || { tail -n 40 "$out/pg-concurrency-setup.log"; exit 1; }
  concurrency_url='postgresql+psycopg://qa:ci-test-only@qa-pg/qa_synthetic?sslmode=verify-full&sslrootcert=/tls/ca.crt'
  docker run --rm --network "$net" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --mount "type=bind,src=$work/client,dst=/tls,readonly" -e "XTRAPEC_TEST_PG_URL=$concurrency_url" \
    --entrypoint python "$qa" -c 'import os; from sqlalchemy import create_engine,text; e=create_engine(os.environ["XTRAPEC_TEST_PG_URL"],hide_parameters=True); c=e.connect(); assert c.execute(text("SELECT current_database(), current_user, (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid())")).one()==("qa_synthetic","qa",True); print("PASS: isolated non-superuser fixture database over verified TLS")' >> "$out/pg-concurrency-setup.log" 2>&1 || { tail -n 40 "$out/pg-concurrency-setup.log"; exit 1; }
  docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges \
    --mount "type=bind,src=$work/client,dst=/tls,readonly" \
    -e DATABASE_URL=sqlite+pysqlite:///:memory: -e "XTRAPEC_TEST_PG_URL=$concurrency_url" \
    -e PYTHONPATH=/app -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= \
    --mount "type=bind,src=$PWD/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" \
    -m pytest -v -rs -p no:cacheprovider \
    /app/tests/test_acceptance_050.py::test_pg_concurrent_reply_lease \
    /app/tests/test_acceptance_050.py::test_pg_concurrent_email_code_consumption \
    > "$out/pg-application-concurrency.log" 2>&1 || { tail -n 80 "$out/pg-application-concurrency.log"; exit 1; }
  grep -Eq 'test_pg_concurrent_reply_lease PASSED' "$out/pg-application-concurrency.log"
  grep -Eq 'test_pg_concurrent_email_code_consumption PASSED' "$out/pg-application-concurrency.log"
  grep -Eq '2 passed' "$out/pg-application-concurrency.log"
  if grep -Eq '(^|[[:space:]])[0-9]+ skipped' "$out/pg-application-concurrency.log"; then exit 1; fi

printf 'qualification=PASS_NATIVE_INTEGRATION_ONLY\npublic_release=BLOCKED\n' > "$out/psycopg-result.txt"
