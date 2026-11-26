#!/usr/bin/env bash
# GitHub-hosted disposable runner only. Never run on an existing Docker host.
set -Eeuo pipefail
umask 077
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted && ${GITHUB_REPOSITORY:-} == fdm91github/xtrapec && ${GITHUB_REF:-} == refs/heads/develop && $(uname -m) == x86_64 ]] || { echo 'BLOCKED: disposable GitHub AMD64 runner required'; exit 3; }
[[ $GITHUB_SHA =~ ^[0-9a-f]{40}$ && $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
cd "$(dirname "$0")/.."
[[ -z $(git status --porcelain) ]]
sha256sum -c SOURCE_SHA256SUMS.txt >/dev/null
version=$(python3 -c 'import json; print(json.load(open("frontend/package.json"))["version"])')
[[ "$version" == 0.8.2 ]]
out="$RUNNER_TEMP/xtrapec-candidate"; mkdir "$out"
project="xtrapec-ci-${GITHUB_RUN_ID}-${GITHUB_RUN_ATTEMPT}"
api="xtrapec-candidate-api:$GITHUB_SHA"; web="xtrapec-candidate-web:$GITHUB_SHA"; pg="xtrapec-candidate-postgres:$GITHUB_SHA"
secret_file=$(mktemp "$RUNNER_TEMP/xtrapec-env-XXXXXXXX")
compose(){ docker compose -p "$project" --env-file "$secret_file" -f compose.prod.yaml "$@"; }
cleanup(){ local rc=$?; trap - EXIT; if [[ -s "$secret_file" ]]; then compose down --volumes --remove-orphans >/dev/null || rc=2; fi; rm -f "$secret_file"; exit "$rc"; }
trap cleanup EXIT
resolve(){ local tag=$1 ref; docker pull --platform linux/amd64 "$tag" >&2; ref=$(docker image inspect --format '{{index .RepoDigests 0}}' "$tag"); [[ "$ref" =~ @sha256:[a-f0-9]{64}$ ]]; printf '%s %s\n' "$tag" "$ref" >> "$out/base-digests.txt"; printf '%s' "$ref"; }
py=$(resolve python:3.13-slim-trixie)
rclone=$(resolve rclone/rclone:1.76.0)
node=$(resolve node:22-alpine)
nginx=$(resolve nginx:stable-alpine)
postgres=$(resolve postgres:17-alpine)
label="org.opencontainers.image.revision=$GITHUB_SHA"
docker build --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "PYTHON_BASE=$py" --build-arg "RCLONE_BASE=$rclone" -t "$api" backend
docker build --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "NODE_BASE=$node" --build-arg "NGINX_BASE=$nginx" -t "$web" frontend
docker build --platform linux/amd64 --pull=false --label "$label" --label "org.opencontainers.image.version=$version" --build-arg "POSTGRES_BASE=$postgres" -t "$pg" postgres
for image in "$api" "$web" "$pg"; do
  [[ $(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image") == linux/amd64 ]]
  docker image inspect --format '{{index .RepoTags 0}} {{.Id}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image" >> "$out/image-ids.txt"
done
docker run --rm --network none --entrypoint python "$api" -m pip check
docker run --rm --network none --entrypoint postgres "$pg" --version | tee "$out/postgres-version.txt"
grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-version.txt"
# Random, disposable synthetic credentials only; never print or persist them in the artifact.
export CI_DB_PASSWORD=$(python3 -c 'import secrets;print(secrets.token_hex(24))')
export CI_BOOTSTRAP_PASSWORD=$(python3 -c 'import secrets;print("Qa!aA9"+secrets.token_hex(24))')
export CI_FERNET=$(python3 -c 'import secrets,base64;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())')
for name in CI_DB_PASSWORD CI_BOOTSTRAP_PASSWORD CI_FERNET; do printf '::add-mask::%s\n' "${!name}"; done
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
# Migrate and start only preflight services; no real PEC account is configured.
compose up -d --pull never --no-build db migrate api web
migrate_id=$(compose ps -a -q migrate); [[ -n "$migrate_id" ]]
[[ $(docker wait "$migrate_id") == 0 ]]
for i in $(seq 1 90); do
  if curl -fsS --max-time 3 http://127.0.0.1:18088/api/health > "$out/health.json"; then break; fi
  sleep 2
done
python3 - "$out/health.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1])); assert x['status']=='ok' and x['version']=='0.8.2',x
PY
curl -fsS --max-time 10 http://127.0.0.1:18088/ >/dev/null
schema=$(compose exec -T db psql -U xtrapec -d xtrapec -tAc 'SELECT version_num FROM alembic_version')
[[ "$schema" == 036_rule_run_reports ]]; printf '%s\n' "$schema" > "$out/schema.txt"
compose run --rm --no-deps --pull never migrate alembic upgrade head
compose up -d --pull never --no-build worker
worker_id=$(compose ps -q worker); [[ -n "$worker_id" ]]; sleep 10
[[ $(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$worker_id") == 'true 0' ]]
compose ps -a > "$out/compose-ps.txt"
# Prove the exact tested local image IDs survived smoke. Registry manifest digests are NOT image IDs.
while read -r tag id commit; do [[ $(docker image inspect -f '{{.Id}}' "$tag") == "$id" && "$commit" == "$GITHUB_SHA" ]]; done < "$out/image-ids.txt"
printf 'commit=%s\nversion=%s\narchitecture=amd64\nrun=%s\npublic_release=BLOCKED\n' "$GITHUB_SHA" "$version" "$GITHUB_RUN_ID" > "$out/status.txt"
docker save "$api" "$web" "$pg" | gzip -1 > "$out/images.tar.gz"
(cd "$out"; sha256sum -- * > SHA256SUMS.txt)
echo 'Candidate build and synthetic smoke PASS. Public release remains BLOCKED.'
