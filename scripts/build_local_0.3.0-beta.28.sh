#!/usr/bin/env bash
# Candidate build only. No Compose, live volumes or publish.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
version=0.3.0-beta.28
command -v docker >/dev/null
command -v python3 >/dev/null
node_version=$(python3 -c 'import json;print(json.load(open("frontend/package.json"))["version"])')
[[ "$node_version" == "$version" ]]
out=$(mktemp -d "$PWD/qa-build-XXXXXXXX")
exec > >(tee "$out/build.log") 2>&1
printf 'Build evidence: %s\n' "$out"
source scripts/qa_resources_030b28.sh
bash scripts/prepare_lockfile_0.3.0-beta.28.sh
resolve() {
  local tag=$1 digest
  docker pull "$tag" >&2
  digest=$(docker image inspect --format '{{index .RepoDigests 0}}' "$tag")
  [[ "$digest" =~ @sha256:[a-f0-9]{64}$ ]] || return 1
  printf '%s %s\n' "$tag" "$digest" >> "$out/base-digests.txt"
  printf '%s' "$digest"
}
python_base=$(resolve python:3.13-slim)
rclone_base=$(resolve rclone/rclone:1.76.0)
node_base=$(resolve node:22-alpine)
nginx_base=$(resolve nginx:stable-alpine)
pg_base=$(resolve postgres:17-alpine)
docker tag "$pg_base" "xtrapec-postgres-qa:$version"
docker build --no-cache "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$python_base" --build-arg "RCLONE_BASE=$rclone_base" -t "xtrapec-api:$version" ./backend
docker build --no-cache "${qa_build_args[@]}" --build-arg "NODE_BASE=$node_base" --build-arg "NGINX_BASE=$nginx_base" -t "xtrapec-web:$version" ./frontend
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip check
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip freeze --all > "$out/python-resolved.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint rclone "xtrapec-api:$version" version > "$out/rclone-version.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -c 'import ldap3, webauthn, openpyxl, pywebpush, app.main; print("API imports OK")'
docker image inspect "xtrapec-api:$version" "xtrapec-web:$version" "xtrapec-postgres-qa:$version" --format '{{.RepoTags}} {{.Id}}' > "$out/candidate-images.txt"
printf 'Candidate build PASS; no deploy. Evidence: %s\n' "$out"
