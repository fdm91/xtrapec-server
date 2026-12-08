#!/usr/bin/env bash
# Experimental backport tests; isolated disposable private runner only.
set -Eeuo pipefail
bash scripts/security_runtime_083/local-guard.sh
test "$#" = 6
candidate=$1
out=$2
bundle=$3
qa=$4
deps=$5
pg_image=$6
prefixlib=/usr/lib/
packaging=apk
S="$PWD/scripts/security_runtime_083"
fixtures="$RUNNER_TEMP/xtrapec-candidate-work/qa-fixtures"
test "${XTRAPEC_QA_FIXTURES:-}" = "$fixtures"
run_slug="${GITHUB_RUN_ID,,}"
[[ "$run_slug" =~ ^[a-z0-9][a-z0-9-]*$ && "$GITHUB_RUN_ATTEMPT" = 1 ]]
net="xtrapec-native-$run_slug-$GITHUB_RUN_ATTEMPT"
pg="$net-pg"
work=$(mktemp -d "$RUNNER_TEMP/psycopg-integration.XXXXXXXX")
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

layers(){ docker image inspect --format '{{join .RootFS.Layers ","}}' "$1"; }
common=$(layers "$deps")
[[ -n "$common" && $(layers "$candidate") == "$common,"* && $(layers "$qa") == "$common,"* ]]
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$candidate" -ec 'test "$(id -u):$(id -g)" = 10001:10001; test -z "$(command -v gcc || true)"; test -z "$(command -v pg_config || true)"; apk info -v | grep -Fx libpq-18.7-r0; cat /app/psycopg-wheel.sha256 /app/psycopg-pg-config.txt; openssl version' > "$out/psycopg-runtime.txt"
# Reuse the exact candidate QA and PostgreSQL images, not additional builds.
grep -Eq '^580 passed, 6 skipped(, [0-9]+ warnings?)? in [0-9.]+s' "$out/alpine-regression.log"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint sh "$candidate" -ec 'apk info -v | LC_ALL=C sort' > "$out/locked-patched-api-apk-inventory.txt"
# Only the six exact official OpenSSL/BusyBox packages and supplemental SQLite may differ from the frozen libpq inventory.
grep -Fxq 'sqlite-libs-3.54.1-r0' "$out/locked-patched-api-apk-inventory.txt"
# The frozen digest uses Python ASCII lexical order; do not inherit host collation.
sed -E 's/^(libssl3|libcrypto3|openssl)-3\.5\.10-r0$/\1-3.5.9-r1/; s/^(busybox|busybox-binsh|ssl_client)-1\.37\.0-r32$/\1-1.37.0-r31/; s/^sqlite-libs-3\.54\.1-r0$/sqlite-libs-3.53.4-r0/' "$out/locked-patched-api-apk-inventory.txt" | LC_ALL=C sort > "$out/locked-api-normalized-inventory.txt"
printf '%s  %s\n' 3b3399795bef84bb6d3c72c0f5603d80553815a2c149a04e5fdd11ec5c509c2f "$out/locked-api-normalized-inventory.txt" | sha256sum -c -
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$pg_image" > "$out/psycopg-postgres-image.txt"
  certs pg-tls
  uid=$(docker run --rm --network none --entrypoint id "$pg_image" -u)
  gid=$(docker run --rm --network none --entrypoint id "$pg_image" -g)
  bash "$S/lab-key-owner.sh" "$pg_image" "$uid:$gid" "$work/server/server.key"
  docker network create --internal "$net" >/dev/null
  docker run -d --name "$pg" --network "$net" --network-alias pg-tls --network-alias pg-wrong --network-alias qa-pg -e POSTGRES_USER=xtrapec -e POSTGRES_PASSWORD=ci-test-only -e POSTGRES_DB=xtrapec --tmpfs "/var/lib/postgresql/data:rw,mode=0700,uid=$uid,gid=$gid" --mount "type=bind,src=$work/server,dst=/tls,readonly" "$pg_image" postgres -c ssl=on -c ssl_cert_file=/tls/server.crt -c ssl_key_file=/tls/server.key -c ssl_min_protocol_version=TLSv1.2 > /dev/null
  for i in $(seq 1 60); do
    if docker exec "$pg" pg_isready -h 127.0.0.1 -U xtrapec -d xtrapec >/dev/null 2>&1; then break; fi
    sleep 2
  done
  docker exec "$pg" pg_isready -h 127.0.0.1 -U xtrapec -d xtrapec
  # Check the patched PG server process, then the actual API libpq TLS path.
  docker exec "$pg" cat /proc/1/maps > "$out/pg-server-maps.txt"
  grep -Fq "${prefixlib}libssl.so.3" "$out/pg-server-maps.txt"
  grep -Fq "${prefixlib}libcrypto.so.3" "$out/pg-server-maps.txt"
  if [ "$packaging" = apk ]; then
    sslsha=$(awk '$2=="/usr/lib/libssl.so.3"{print $1}' "$bundle/apk/evidence/installed.sha256")
    cryptosha=$(awk '$2=="/usr/lib/libcrypto.so.3"{print $1}' "$bundle/apk/evidence/installed.sha256")
  else
    sslsha=$(sha256sum "$bundle/shared/lib/libssl.so.3" | awk '{print $1}')
    cryptosha=$(sha256sum "$bundle/shared/lib/libcrypto.so.3" | awk '{print $1}')
  fi
  docker run --rm --network "$net" --read-only --cap-drop ALL --security-opt no-new-privileges -e "LAB_OPENSSL_PREFIX=$prefixlib" -e "LAB_SSL_SHA256=$sslsha" -e "LAB_CRYPTO_SHA256=$cryptosha" --mount "type=bind,src=$work/client,dst=/tls,readonly" --mount "type=bind,src=$fixtures/scripts/security_runtime_083/probe-native.py,dst=/probe.py,readonly" --entrypoint python "$candidate" /probe.py > "$out/c-tls.json"
  dburl='postgresql+psycopg://xtrapec:ci-test-only@pg-tls/xtrapec?sslmode=verify-full&sslrootcert=/tls/ca.crt'
  docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$work/client,dst=/tls,readonly" -e "DATABASE_URL=$dburl" -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= --entrypoint sh "$qa" -ec 'alembic upgrade head; alembic upgrade head; python -c "from sqlalchemy import create_engine,text; from app.config import get_settings; e=create_engine(get_settings().database_url); c=e.connect(); assert c.execute(text(\"SELECT version_num FROM alembic_version\")).scalar_one()==\"038_provider_retention\"; assert c.execute(text(\"SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()\")).scalar_one(); print(\"PASS: migration 038, repeat, TLS\")"' > "$out/migration.log" 2>&1 || { tail -n 60 "$out/migration.log"; exit 1; }
  docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,src=$work/client,dst=/tls,readonly" -e DATABASE_URL=sqlite+pysqlite:///:memory: -e "XTRAPEC_TEST_PG_URL=$dburl" -e PYTHONPATH=/app --mount "type=bind,src=$fixtures/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" -m pytest -v -rs -p no:cacheprovider /app/tests/test_postgres_locks_030b24.py > "$out/pg-locks.log" 2>&1 || { tail -n 60 "$out/pg-locks.log"; exit 1; }
  for name in test_distinct_mailboxes_and_lock_survives_commit test_connection_loss_disallows_reconnect test_concurrent_passkey_removal_preserves_required_factor; do
    grep -Eq "::${name} PASSED" "$out/pg-locks.log"
  done
  grep -Eq '^=+ 3 passed(, [0-9]+ warnings?)? in [0-9.]+s =+$' "$out/pg-locks.log"
  if grep -Eq '(^|[[:space:]])[0-9]+ skipped' "$out/pg-locks.log"; then exit 1; fi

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
    --mount "type=bind,src=$fixtures/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" \
    -m pytest -v -rs -p no:cacheprovider \
    /app/tests/test_acceptance_050.py::test_pg_concurrent_reply_lease \
    /app/tests/test_acceptance_050.py::test_pg_concurrent_email_code_consumption \
    > "$out/pg-application-concurrency.log" 2>&1 || { tail -n 80 "$out/pg-application-concurrency.log"; exit 1; }
  grep -Eq 'test_pg_concurrent_reply_lease PASSED' "$out/pg-application-concurrency.log"
  grep -Eq 'test_pg_concurrent_email_code_consumption PASSED' "$out/pg-application-concurrency.log"
  grep -Eq '2 passed' "$out/pg-application-concurrency.log"
  if grep -Eq '(^|[[:space:]])[0-9]+ skipped' "$out/pg-application-concurrency.log"; then exit 1; fi

  # The same two route-contract tests must pass on real PG/TLS, not just SQLite.
  # Pytest fd capture and the synthetic mail fixture need a private writable /tmp.
  docker run --rm --network "$net" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /tmp:rw,noexec,nosuid,nodev,size=256m,mode=1777 -e TMPDIR=/tmp \
    --mount "type=bind,src=$work/client,dst=/tls,readonly" \
    -e DATABASE_URL=sqlite+pysqlite:///:memory: -e "XTRAPEC_TEST_PG_URL=$concurrency_url" \
    -e PYTHONPATH=/app -e COOKIE_SECURE=false -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= \
    --mount "type=bind,src=$fixtures/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" \
    -m pytest -v -rs -p no:cacheprovider \
    /app/tests/test_acceptance_050.py::test_query_performance_contract \
    > "$out/pg-query-contract.log" 2>&1 || { tail -n 80 "$out/pg-query-contract.log"; exit 1; }
  for mode in enterprise private; do
    grep -Fq "test_query_performance_contract[$mode] PASSED" "$out/pg-query-contract.log"
  done
  grep -Eq '^=+ 2 passed(, [0-9]+ warnings?)? in [0-9.]+s =+$' "$out/pg-query-contract.log"
  if grep -Eq '(^|[[:space:]])[0-9]+ skipped' "$out/pg-query-contract.log"; then exit 1; fi

  # Full journal/EML DR test using two fresh databases on the isolated TLS server.
  # No host ports, external egress, live credentials or provider operations.
  docker exec "$pg" psql -X -v ON_ERROR_STOP=1 -U xtrapec -d xtrapec \
    -c 'CREATE DATABASE provider_source OWNER qa' \
    -c 'CREATE DATABASE provider_restore OWNER qa' > "$out/pg-provider-setup.log" 2>&1 || { tail -n 40 "$out/pg-provider-setup.log"; exit 1; }
  provider_source='postgresql+psycopg://qa:ci-test-only@qa-pg/provider_source?sslmode=verify-full&sslrootcert=/tls/ca.crt'
  provider_restore='postgresql+psycopg://qa:ci-test-only@qa-pg/provider_restore?sslmode=verify-full&sslrootcert=/tls/ca.crt'
  for url in "$provider_source" "$provider_restore"; do
    docker run --rm --network "$net" --cap-drop ALL --security-opt no-new-privileges \
      --mount "type=bind,src=$work/client,dst=/tls,readonly" -e "DATABASE_URL=$url" \
      -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= \
      --entrypoint sh "$qa" -ec 'alembic upgrade head; alembic upgrade head' >> "$out/pg-provider-setup.log" 2>&1 || { tail -n 60 "$out/pg-provider-setup.log"; exit 1; }
  done
  docker run --rm --network "$net" --read-only --cap-drop ALL --security-opt no-new-privileges \
    --tmpfs /tmp:rw,noexec,nosuid,nodev,size=256m,mode=1777 -e TMPDIR=/tmp \
    --mount "type=bind,src=$work/client,dst=/tls,readonly" \
    -e DATABASE_URL=sqlite+pysqlite:///:memory: -e PYTHONPATH=/app -e COOKIE_SECURE=false \
    -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= \
    -e "XTRAPEC_PROVIDER_PG_SOURCE=$provider_source" -e "XTRAPEC_PROVIDER_PG_TARGET=$provider_restore" \
    --mount "type=bind,src=$fixtures/backend/tests,dst=/app/tests,readonly" --entrypoint python "$qa" \
    -m pytest -v -rs -p no:cacheprovider /app/tests/test_provider_pg.py \
    > "$out/pg-provider-restore.log" 2>&1 || { tail -n 80 "$out/pg-provider-restore.log"; exit 1; }
  grep -Fq 'test_pg_provider_journal_lock_and_full_restore PASSED' "$out/pg-provider-restore.log"
  grep -Eq '^=+ 1 passed(, [0-9]+ warnings?)? in [0-9.]+s =+$' "$out/pg-provider-restore.log"
  if grep -Eq '(^|[[:space:]])[0-9]+ skipped' "$out/pg-provider-restore.log"; then exit 1; fi

printf 'qualification=PASS_PATCHED_NATIVE_CANDIDATE_TESTS_ONLY\npublic_release=BLOCKED\n' > "$out/psycopg-result.txt"
