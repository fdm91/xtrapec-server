#!/usr/bin/env bash
# Explicit private local native candidate; hosted path remains blocked. No registry pushes or live hosts.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
if [[ "${1:-}" == --local-native && "$#" = 1 ]]; then
  bash scripts/security_runtime_083/local-guard.sh
  lab_root=$(python3 scripts/security_runtime_083/local_storage.py --root)
  test "$(readlink /proc/$$/fd/9)" = "$lab_root/server-build.lock"
  flock -n 9
  ctx="$RUNNER_TEMP/candidate-contexts"
  test -d "$ctx/crypto/apk" && test -d "$ctx/crypto/sqlite" && test -d "$ctx/native/out" && test -d "$ctx/rclone/out"
  (cd "$ctx/recipes"; sha256sum -c SHA256SUMS)
else
  # The hosted publisher-facing path remains explicitly blocked.
  [[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_REPOSITORY:-} == fdm91github/xtrapec && ${GITHUB_REF:-} == refs/heads/develop && $(uname -m) == x86_64 ]] || { echo 'BLOCKED: disposable GitHub AMD64 runner required'; exit 3; }
  echo "BLOCKED: system and embedded OpenSSL remediation not complete" >&2
  exit 3
fi
[[ $GITHUB_SHA =~ ^[0-9a-f]{40}$ && $(git rev-parse HEAD) == "$GITHUB_SHA" && -z $(git status --porcelain) ]]
sha256sum -c SOURCE_SHA256SUMS.txt >/dev/null
version=$(python3 -c 'import json; print(json.load(open("frontend/package.json"))["version"])')
case "$GITHUB_REF:$version" in
  refs/heads/release/1.0.0:1.0.0|refs/heads/develop:0.8.3|refs/heads/release-integration-083:0.8.3|refs/heads/security/vendor-runtime:0.8.3|refs/heads/feature/provider-retention:0.8.3) ;;
  *) echo 'STOP: candidate branch/version mismatch' >&2; exit 2;;
esac
out="$RUNNER_TEMP/xtrapec-candidate"; work="$RUNNER_TEMP/xtrapec-candidate-work"; mkdir "$out" "$work"
root="$work/source"; mkdir "$root"
git archive "$GITHUB_SHA" | tar -xf - -C "$root"
(cd "$root"; sha256sum -c SOURCE_SHA256SUMS.txt >/dev/null)
# Only exact, hash-verified test inputs receive non-root-readable modes; keep the run private.
export XTRAPEC_QA_FIXTURES="$work/qa-fixtures"
python3 scripts/native_candidate_083/stage_qa_fixtures.py "$root" "$XTRAPEC_QA_FIXTURES"
project="xtrapec-ci-${GITHUB_RUN_ID,,}-${GITHUB_RUN_ATTEMPT}"
api="xtrapec-candidate-api:$GITHUB_SHA"; web="xtrapec-candidate-web:$GITHUB_SHA"; pg="xtrapec-candidate-postgres:$GITHUB_SHA"
qa="xtrapec-candidate-qa:$GITHUB_SHA"; deps="xtrapec-candidate-deps:$GITHUB_SHA"
gateway="xtrapec-candidate-gateway:$GITHUB_SHA"; gatewayqa="xtrapec-candidate-gateway-qa:$GITHUB_SHA"; gatewaydeps="xtrapec-candidate-gateway-deps:$GITHUB_SHA"
secret_file=$(mktemp "$RUNNER_TEMP/xtrapec-env-XXXXXXXX")
# Keep credential-bearing services on an internal network. Only static Nginx
# joins a second bridge so Docker has a gateway network for loopback publishing.
# This is a private synthetic smoke override, never a production Compose change.
printf '%s\n' '{"services":{"web":{"networks":["appnet","smoke_ingress"]}},"networks":{"appnet":{"internal":true},"smoke_ingress":{"internal":false}}}' > "$work/isolated-compose.yaml"
compose(){ docker compose -p "$project" --env-file "$secret_file" -f "$root/compose.prod.yaml" -f "$work/isolated-compose.yaml" "$@"; }
cleanup(){
  local rc=$?; trap - EXIT
  if [[ -s "$secret_file" ]]; then
    if (( rc != 0 )); then
      compose ps -a > "$out/compose-ps.txt" 2>&1 || true
      # Collect only diagnostic state/logs, never the container environment.
      # Local synthetic values must not be echoed into the transcript or report.
      {
        compose logs --no-color --tail 120 api migrate web || true
        compose port web 8080 || true
        for service in api web; do
          cid=$(compose ps -a -q "$service" 2>/dev/null || true)
          if [[ "$cid" =~ ^[0-9a-f]{12,64}$ ]]; then
            printf '%s\n' "$service"
            docker inspect --format 'status={{.State.Status}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} restarts={{.RestartCount}} health={{json .State.Health}} ports={{json .NetworkSettings.Ports}}' "$cid" || true
          fi
        done
      } 2>&1 | python3 -c '
import sys
from pathlib import Path
from urllib.parse import quote, quote_plus
keys = {"POSTGRES_PASSWORD", "APP_ENCRYPTION_KEY", "BOOTSTRAP_ADMIN_PASSWORD"}
values = [line.partition("=")[2] for line in Path(sys.argv[1]).read_text().splitlines() if line.partition("=")[0] in keys]
data = sys.stdin.read()
variants = {v for value in values if value for v in (value, quote(value,safe=""), quote_plus(value))}
for value in sorted(variants,key=len,reverse=True):
    data = data.replace(value,"[REDACTED]")
sys.stdout.write(data)
' "$secret_file" > "$out/compose-failure.log" || true
    fi
    compose down --volumes --remove-orphans >/dev/null 2>&1 || rc=2
  fi
  rm -f "$secret_file"
  if (( rc != 0 )); then
    printf 'candidate_exit=%s\npublic_release=BLOCKED\n' "$rc" > "$out/failure.txt"
    # No incomplete or unapproved image archive is publishable.
    rm -f "$out/images.tar.gz" "$out/gateway-image.tar.gz" "$out/status.txt" "$out/SHA256SUMS.txt"
  fi
  exit "$rc"
}
trap cleanup EXIT
trap 'printf "candidate error line=%s exit=%s\n" "$LINENO" "$?" >&2' ERR
# Pin the exact observed lab bases. A later base refresh requires a new candidate.
resolve(){ local ref=$1; [[ "$ref" =~ @sha256:[a-f0-9]{64}$ ]]; docker pull --platform linux/amd64 "$ref" >&2; docker image inspect "$ref" >/dev/null; printf '%s\n' "$ref" >> "$out/base-digests.txt"; printf '%s' "$ref"; }
base_arg(){ sed -n "s/^ARG $1=//p" "$root/$2/Dockerfile"; }
py=$(resolve "$(base_arg PYTHON_BASE backend)")
node=$(resolve "$(base_arg NODE_BASE frontend)")
nginx=$(resolve "$(base_arg NGINX_BASE frontend)")
postgres=$(resolve "$(base_arg POSTGRES_BASE postgres)")
gatewaybase=$(resolve "$(base_arg PYTHON_BASE push-gateway)")
label="org.opencontainers.image.revision=$GITHUB_SHA"
printf '{"revision":"%s","version":"%s"}\n' "$GITHUB_SHA" "$version" > "$out/candidate-identity.json"
backend_build(){ docker buildx build --load --build-context "crypto_bundle=$ctx/crypto" --build-context "native_inputs=$ctx/native" --build-context "rclone_build=$ctx/rclone" -f "$ctx/recipes/api/Dockerfile" --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "PYTHON_BASE=$py" --target "$1" -t "$2" "$root/backend"; }
backend_build dependencies "$deps" > "$out/dependencies-build.log" 2>&1 || { tail -n 30 "$out/dependencies-build.log"; exit 2; }
backend_build qa "$qa" > "$out/qa-build.log" 2>&1 || { tail -n 30 "$out/qa-build.log"; exit 2; }
backend_build runtime "$api" > "$out/api-build.log" 2>&1 || { tail -n 30 "$out/api-build.log"; exit 2; }
docker buildx build --load --build-context "crypto_bundle=$ctx/crypto" -f "$ctx/recipes/web/Dockerfile" --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "NODE_BASE=$node" --build-arg "NGINX_BASE=$nginx" -t "$web" "$root/frontend" > "$out/web-build.log" 2>&1 || { tail -n 30 "$out/web-build.log"; exit 2; }
docker buildx build --load --build-context "crypto_bundle=$ctx/crypto" -f "$ctx/recipes/postgres/Dockerfile" --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "POSTGRES_BASE=$postgres" -t "$pg" "$root/postgres" > "$out/postgres-build.log" 2>&1 || { tail -n 30 "$out/postgres-build.log"; exit 2; }
# Distinguish test image from final runtime, and require common dependency ancestry.
layers(){ docker image inspect -f '{{join .RootFS.Layers ","}}' "$1"; }
common=$(layers "$deps"); [[ -n "$common" && $(layers "$api") == "$common,"* && $(layers "$qa") == "$common,"* ]]
gateway_build(){ docker buildx build --load --build-context "crypto_bundle=$ctx/crypto" -f "$ctx/recipes/gateway/Dockerfile" --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "PYTHON_BASE=$gatewaybase" --target "$1" -t "$2" "$root/push-gateway"; }
gateway_build dependencies "$gatewaydeps" > "$out/gateway-deps-build.log" 2>&1 || { tail -n 30 "$out/gateway-deps-build.log"; exit 2; }
gateway_build qa "$gatewayqa" > "$out/gateway-qa-build.log" 2>&1 || { tail -n 30 "$out/gateway-qa-build.log"; exit 2; }
gateway_build runtime "$gateway" > "$out/gateway-build.log" 2>&1 || { tail -n 30 "$out/gateway-build.log"; exit 2; }
gateway_common=$(layers "$gatewaydeps")
[[ -n "$gateway_common" && $(layers "$gateway") == "$gateway_common,"* && $(layers "$gatewayqa") == "$gateway_common,"* ]]
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m,mode=1777 \
  -e PYTHONPATH=/app --mount "type=bind,src=$XTRAPEC_QA_FIXTURES/push-gateway/tests,dst=/qa/push-gateway/tests,readonly" \
  --mount "type=bind,src=$XTRAPEC_QA_FIXTURES/backend/app/services/mobile_push_relay.py,dst=/qa/backend/app/services/mobile_push_relay.py,readonly" \
  --entrypoint python "$gatewayqa" -m pytest -q -p no:cacheprovider /qa/push-gateway/tests > "$out/gateway-alpine-regression.log" 2>&1 || { tail -n 40 "$out/gateway-alpine-regression.log"; exit 2; }
grep -Eq '^18 passed(, [0-9]+ warnings?)? in [0-9.]+s' "$out/gateway-alpine-regression.log"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint python "$gateway" -c 'import inspect,os,importlib.util,google_crc32c,ssl,grpc; from gateway.api import app; from firebase_admin import app_check; from cryptography.hazmat.backends.openssl.backend import backend; assert os.getuid()==10001; assert "consume" in inspect.signature(app_check.verify_token).parameters; assert google_crc32c.implementation=="c" and google_crc32c.value(b"123456789")==0xe3069283; assert all(importlib.util.find_spec(x) is None for x in ("pip","ensurepip","pytest","wheel")); assert not os.path.exists("/run/secrets/push_firebase_service_account") and not os.path.exists("/run/secrets/push_registry_key"); print(ssl.OPENSSL_VERSION,backend.openssl_version_text(),grpc.__version__)' > "$out/gateway-runtime.txt"
printf 'PASS\n' > "$out/gateway-smoke-pass.txt"
for image in "$api" "$web" "$pg" "$gateway"; do
  [[ $(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image") == linux/amd64 ]]
  docker image inspect --format '{{index .RepoTags 0}} {{.Id}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image" >> "$out/image-ids.txt"
done
# Run the full suite in Alpine test target with the shared dependency stage, not in production images.
# Bind the manifest-verified test staging area, not host-checkout permissions.
docker run --rm --pull never --network none --cap-drop ALL --security-opt no-new-privileges \
  -e PYTHONPATH=/app -e DATABASE_URL=sqlite+pysqlite:///:memory: -e COOKIE_SECURE=false \
  -e APP_ENCRYPTION_KEY=YWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWE= \
  --mount "type=bind,src=$XTRAPEC_QA_FIXTURES/backend/tests,dst=/qa-tests,readonly" --entrypoint python "$qa" -m pytest -q -rs -p no:cacheprovider /qa-tests > "$out/alpine-regression.log" 2>&1 || { tail -n 60 "$out/alpine-regression.log"; exit 2; }
tail -n 8 "$out/alpine-regression.log"
grep -Eq '^582 passed, 6 skipped(, [0-9]+ warnings?)? in [0-9.]+s' "$out/alpine-regression.log"
# Runtime checks (no pip, no test dependencies, exact version and import behavior).
docker run --rm --network none --entrypoint python "$api" -c 'import importlib.util as u,importlib.metadata as m; assert all(u.find_spec(x) is None for x in ("pip","ensurepip","pytest")); assert m.version("setuptools")=="84.2.1"; assert m.version("http-ece")=="1.2.1"; import ssl,sqlite3,zoneinfo,psycopg,cryptography,ldap3,PIL,openpyxl,webauthn,argon2,pywebpush,http_ece; from cryptography.hazmat.backends.openssl.backend import backend; print(ssl.OPENSSL_VERSION,backend.openssl_version_text(),sqlite3.sqlite_version,psycopg.pq.version(),zoneinfo.ZoneInfo("Europe/Rome"))' > "$out/api-runtime.txt"
docker run --rm --network none --entrypoint sh "$api" -ec 'test "$(id -u):$(id -g)" = 10001:10001; openssl version; rclone version; apk info -vv' >> "$out/api-runtime.txt"
docker run --rm --network none --entrypoint sh "$pg" -ec 'test "$(id -u)" != 0; test ! -e /usr/local/bin/gosu; id; stat -c "%u:%g %a" /var/lib/postgresql/data; postgres --version' > "$out/postgres-runtime.txt"
grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-runtime.txt"
# Native regression on the exact candidate and shared QA layers.
XTRAPEC_CANDIDATE_DEPS="$deps" bash scripts/native_candidate_083/verify-native.sh "$out" "$ctx/crypto" "$api" "$web" "$pg" "$gateway" "$qa"
cp -a "$ctx/recipes" "$out/effective-recipes"
cp "$RUNNER_TEMP/combined-inputs.json" "$out/qualified-native-inputs.json"
cp scripts/security_runtime_083/local-combined-lock.json "$out/native-input-lock.json"
cp "$ctx/crypto/apk/evidence/installed.sha256" "$out/expected-apk-payload.sha256"
cp "$ctx/crypto/vendor-input-lock.json" "$out/vendor-input-lock.json"
cp "$ctx/crypto/sqlite/SHA256SUMS" "$out/sqlite-apk.sha256"
cp "$ctx/crypto/sqlite/installed.sha256" "$out/sqlite-payload.sha256"
cp "$ctx/crypto/wheel-native.sha256" "$out/vendor-cryptography-native.sha256"
cp "$ctx/rclone-evidence/rclone-reuse.txt" "$out/"
cp scripts/native_candidate_083/rclone-input-lock.json "$out/"
cp backend/psycopg-build/locked-inputs.json "$out/libpq-input-lock.json"
# Refuse any occupied host smoke port before Compose starts.
python3 - <<'PY'
import socket
with socket.socket() as sock:
    sock.bind(("127.0.0.1",18088))
PY
# Random, disposable synthetic credentials only; never store in artifact.
CI_DB_PASSWORD=$(python3 -c 'import secrets;print(secrets.token_hex(24))')
CI_BOOTSTRAP_PASSWORD=$(python3 -c 'import secrets;print("Qa!aA9"+secrets.token_hex(24))')
CI_FERNET=$(python3 -c 'import secrets,base64;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())')
# Do not emit GitHub masking commands on the private local runner.
cat > "$secret_file" <<EOF
POSTGRES_DB=xtrapec
POSTGRES_USER=xtrapec
POSTGRES_PASSWORD=$CI_DB_PASSWORD
APP_ENCRYPTION_KEY=$CI_FERNET
BOOTSTRAP_ADMIN_EMAIL=admin@example.invalid
BOOTSTRAP_ADMIN_PASSWORD=$CI_BOOTSTRAP_PASSWORD
COOKIE_SECURE=false
APP_HTTP_PORT=18088
UPDATE_IMAGE_NAMESPACE=fdm91
XTRAPEC_IMAGE_NAMESPACE=fdm91
UPDATE_AUTO_CHECK=false
UPDATE_CHANNEL=stable
XTRAPEC_API_IMAGE=$api
XTRAPEC_WEB_IMAGE=$web
XTRAPEC_POSTGRES_IMAGE=$pg
EOF
unset CI_DB_PASSWORD CI_BOOTSTRAP_PASSWORD CI_FERNET
compose config --quiet
# Validate the actual merged model without persisting or displaying its environment.
compose config --format json | python3 -c '
import json,sys
x=json.load(sys.stdin)
services=x["services"]
networks=x["networks"]
if set(services)!={"db","migrate","api","worker","web"} or set(networks)!={"appnet","smoke_ingress"}:
    raise SystemExit("unexpected smoke services/networks")
if networks["appnet"].get("internal") is not True or networks["smoke_ingress"].get("internal",False) is not False or any(n.get("external",False) for n in networks.values()):
    raise SystemExit("unexpected smoke network isolation")
for name,svc in services.items():
    expected={"appnet","smoke_ingress"} if name=="web" else {"appnet"}
    if set(svc.get("networks",{}))!=expected or svc.get("network_mode"):
        raise SystemExit("unexpected smoke service network: "+name)
    ports=svc.get("ports",[])
    if name!="web":
        if ports: raise SystemExit("unexpected published port: "+name)
    elif len(ports)!=1 or ports[0].get("host_ip")!="127.0.0.1" or str(ports[0].get("published"))!="18088" or ports[0].get("target")!=8080 or ports[0].get("protocol","tcp")!="tcp":
        raise SystemExit("unexpected smoke web binding")
'
compose up -d --pull never --no-build db migrate api
mid=$(compose ps -a -q migrate); [[ -n "$mid" && $(docker wait "$mid") == 0 ]]
compose run --rm --no-deps --pull never --entrypoint nginx web -t
compose up -d --pull never --no-build web
[[ $(docker network inspect -f '{{.Internal}}' "${project}_appnet") == true ]]
[[ $(docker network inspect -f '{{.Internal}}' "${project}_smoke_ingress") == false ]]
[[ $(compose port web 8080) == '127.0.0.1:18088' ]] || { echo 'FAIL: expected loopback smoke port was not published' >&2; exit 2; }
webid=$(compose ps -q web); [[ -n "$webid" ]]
ready=false
for i in $(seq 1 90); do
  [[ $(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$webid") == 'true 0' ]] || break
  if [[ $(docker inspect -f '{{.State.Health.Status}}' "$webid") == healthy ]] && compose exec -T web wget -qO- http://127.0.0.1:8080/api/health >/dev/null && curl -fsS --max-time 3 http://127.0.0.1:18088/api/health > "$out/health.json"; then ready=true; break; fi
  sleep 2
done
[[ "$ready" == true ]]
python3 - "$out/health.json" "$version" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert x['status']=='ok' and x['version']==sys.argv[2],x
PY
for asset in index.html service-worker.js manifest.webmanifest; do
  curl -fsS --max-time 10 "http://127.0.0.1:18088/$asset" > "$work/web-$asset"
  compose exec -T web cat "/usr/share/nginx/html/$asset" | cmp - "$work/web-$asset"
done
curl -fsS --max-time 10 http://127.0.0.1:18088/ | cmp - "$work/web-index.html"
curl -fsS -D "$out/web-headers.txt" -o /dev/null http://127.0.0.1:18088/
grep -iq '^Content-Security-Policy:' "$out/web-headers.txt"
compose exec -T db sh -ec 'test "$(id -u)" != 0 && test ! -e /usr/local/bin/gosu'
compose exec -T web sh -ec 'test "$(id -u)" != 0'
compose exec -T api sh -ec 'test "$(id -u):$(id -g)" = 10001:10001'
schema=$(compose exec -T db psql -U xtrapec -d xtrapec -tAc 'SELECT version_num FROM alembic_version'); [[ "$schema" == 038_provider_retention ]]; printf '%s\n' "$schema" > "$out/schema.txt"
compose run --rm --no-deps --pull never migrate alembic upgrade head
compose exec -T db psql -U xtrapec -d xtrapec -v ON_ERROR_STOP=1 -c 'CREATE TABLE candidate_marker (v integer); INSERT INTO candidate_marker VALUES (82);'
compose restart db
for i in $(seq 1 60); do if compose exec -T db pg_isready -U xtrapec -d xtrapec; then break; fi; sleep 2; done
[[ $(compose exec -T db psql -U xtrapec -d xtrapec -tAc 'SELECT v FROM candidate_marker') == 82 ]]
compose up -d --pull never --no-build worker
wid=$(compose ps -q worker); [[ -n "$wid" ]]; sleep 10
[[ $(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$wid") == 'true 0' ]]
compose ps -a > "$out/compose-ps.txt"
printf 'PASS\n' > "$out/smoke-pass.txt"
# Scan the exact source archive and exact final image IDs with the verified scanner.
curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 --retry 2 --max-time 300 https://github.com/aquasecurity/trivy/releases/download/v0.76.2/trivy_0.76.2_Linux-64bit.tar.gz -o "$work/trivy.tgz"
printf '%s  %s\n' bc0fc726e017b8927a62b2d3531d7a84ee01769daf5c99ed866dced54089fdbf "$work/trivy.tgz" | sha256sum -c -
tar -xzf "$work/trivy.tgz" -C "$work" trivy
scanner="$work/trivy"; export TRIVY_CACHE_DIR="$work/trivy-cache"
"$scanner" image --download-db-only --timeout 10m
"$scanner" --version > "$out/trivy-version.txt"
"$scanner" fs --scanners vuln,secret,misconfig --ignorefile /dev/null --format json --output "$out/source-scan.json" --exit-code 0 --timeout 10m "$root"
for component in api web postgres gateway; do
  case "$component" in api) image=$api;; web) image=$web;; postgres) image=$pg;; gateway) image=$gateway;; esac
  docker save -o "$work/image.tar" "$image"
  python3 scripts/candidate_security.py record-image "$work/image.tar" "$image" "$component" "$out" "$GITHUB_SHA" "$version"
  "$scanner" image --input "$work/image.tar" --scanners vuln,secret --list-all-pkgs --ignorefile /dev/null --format json --output "$out/$component-scan.json" --exit-code 0 --timeout 10m
  "$scanner" image --input "$work/image.tar" --format cyclonedx --output "$out/$component-sbom.cdx.json" --timeout 10m
  rm "$work/image.tar"
done
"$scanner" fs --scanners vuln,secret,misconfig --ignorefile /dev/null --format json --output "$out/native-recipes-scan.json" --exit-code 0 --timeout 10m "$ctx/recipes"
python3 scripts/native_candidate_083/verify-sbom.py "$out"
python3 scripts/candidate_security.py "$out"
# Archive only if the gate passed; image IDs are not registry manifest digests.
while read -r tag id commit; do [[ $(docker image inspect -f '{{.Id}}' "$tag") == "$id" && "$commit" == "$GITHUB_SHA" ]]; done < "$out/image-ids.txt"
# Complete cleanup before producing the successful immutable artifact.
compose down --volumes --remove-orphans >/dev/null
rm -f "$secret_file"
printf 'commit=%s\nversion=%s\narchitecture=amd64\nrun=%s\npublic_release=BLOCKED\n' "$GITHUB_SHA" "$version" "$GITHUB_RUN_ID" > "$out/status.txt"
docker save "$api" "$web" "$pg" | gzip -1 > "$out/images.tar.gz"
# Central gateway remains a separate private archive, never a customer release asset.
docker save "$gateway" | gzip -1 > "$out/gateway-image.tar.gz"
python3 scripts/candidate_security.py verify-archive "$out/images.tar.gz" "$out" "$GITHUB_SHA" "$version" api web postgres
python3 scripts/candidate_security.py verify-archive "$out/gateway-image.tar.gz" "$out" "$GITHUB_SHA" "$version" gateway
(cd "$out"; find . -type f ! -name SHA256SUMS.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
echo 'Private candidate build, Alpine regression, smoke and raw security thresholds PASS. Public release remains BLOCKED.'
