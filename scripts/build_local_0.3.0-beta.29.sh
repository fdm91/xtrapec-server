#!/usr/bin/env bash
# Candidate build only. No Compose, live volumes or publish.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
version=0.3.0-beta.29
command -v docker >/dev/null
command -v python3 >/dev/null
node_version=$(python3 -c 'import json;print(json.load(open("frontend/package.json"))["version"])')
[[ "$node_version" == "$version" ]]
if [[ -n ${QA_B29_BUILD_OUT:-} ]]; then
  [[ "$QA_B29_BUILD_OUT" == "$PWD"/qa-beta29-*/build ]] || exit 2
  out="$QA_B29_BUILD_OUT"; mkdir "$out"
else out=$(mktemp -d "$PWD/qa-build-XXXXXXXX"); fi
exec > >(tee "$out/build.log") 2>&1
printf 'Build evidence: %s\n' "$out"
source scripts/qa_resources_030b29.sh
test -s frontend/package-lock.json
python3 -c 'import json; p=json.load(open("frontend/package.json")); l=json.load(open("frontend/package-lock.json")); assert p["version"]==l["version"]==l["packages"][""]["version"]; assert all(p.get(k)==l["packages"][""].get(k) for k in ("dependencies","devDependencies"))'
resolve() {
  local tag=$1 digest
  docker pull "$tag" >&2 || return $?
  digest=$(docker image inspect --format '{{index .RepoDigests 0}}' "$tag") || return $?
  [[ "$digest" =~ @sha256:[a-f0-9]{64}$ ]] || return 1
  printf '%s %s\n' "$tag" "$digest" >> "$out/base-digests.txt"
  printf '%s' "$digest"
}
python_base=$(resolve python:3.13-slim-trixie)
rclone_base=$(resolve rclone/rclone:1.76.0)
node_base=$(resolve node:22-alpine)
nginx_base=$(resolve nginx:stable-alpine)
pg_base=$(resolve postgres:17-alpine)
docker build --no-cache "${qa_build_args[@]}" --build-arg "POSTGRES_BASE=$pg_base" -t "xtrapec-postgres-qa:$version" ./postgres
pg_tag="xtrapec-postgres-qa:$version"
# Check runtime settings without treating Docker's null/empty default User as a difference.
compare_pg_config(){
  docker image inspect "$pg_base" "$1" | python3 -c 'import json,sys; a,b=json.load(sys.stdin); la=a["RootFS"]["Layers"]; lb=b["RootFS"]["Layers"]; a,b=a["Config"],b["Config"]; fields=("Entrypoint","Cmd","User","Env","WorkingDir","Volumes","ExposedPorts","StopSignal","Healthcheck"); a["User"]=a.get("User") or ""; b["User"]=b.get("User") or ""; delta={k:[a.get(k),b.get(k)] for k in fields if a.get(k)!=b.get(k)}; ancestry=lb[:len(la)]==la; print(json.dumps({"changed_fields":delta,"base_layers":len(la),"candidate_layers":len(lb),"ancestry":ancestry},indent=2)); sys.exit(bool(delta) or not ancestry)'
}
compare_pg_config "$pg_tag" > "$out/postgres-config-diff.json"
gosu_version=$(docker run --rm --network none --entrypoint gosu "$pg_tag" --version)
printf '%s\n' "$gosu_version" > "$out/gosu-upstream-version.txt"
# Optional auto attempt only for the exact version/toolchain observed in beta28.
# Failure to fetch a checksum-verified source/build is evidence, never a waiver.
case "${QA_GOSU_REBUILD:-auto}" in auto|0) ;; *) echo 'QA_GOSU_REBUILD must be auto or 0' >&2; exit 2;; esac
if [[ ${QA_GOSU_REBUILD:-auto} == auto && "$gosu_version" == '1.20 (go1.24.6 '* ]]; then
  rebuilt="xtrapec-postgres-qa:beta29-gosu-$(python3 -c 'import secrets;print(secrets.token_hex(6))')"
  # Resolve the builder digest before build; do not use an unverified fork or older gosu.
  if go_base=$(resolve golang:1.27.4-alpine) && docker build --no-cache "${qa_build_args[@]}" --build-arg "GO_BASE=$go_base" --build-arg "POSTGRES_BASE=$pg_tag" -t "$rebuilt" -f postgres/Dockerfile.gosu-candidate ./postgres > "$out/gosu-rebuild.log" 2>&1 && compare_pg_config "$rebuilt" > "$out/gosu-config-diff.json"; then
    docker tag "$rebuilt" "$pg_tag"
    docker run --rm --network none --entrypoint sh "$pg_tag" -ec 'cat /usr/local/share/doc/xtrapec-gosu/source.json /usr/local/share/doc/xtrapec-gosu/build-info.txt /usr/local/share/doc/xtrapec-gosu/gosu.sha256' > "$out/gosu-build-provenance.txt"
    printf 'Rebuilt exact upstream module; QA only, pending scan and smoke.\n' > "$out/gosu-status.txt"
  else
    printf 'Source/checksum/dependencies/build/config not verified; original official-derived image retained. Gate unchanged.\n' > "$out/gosu-status.txt"
  fi
else
  printf 'No custom rebuild attempted; upstream gosu retained. Gate unchanged.\n' > "$out/gosu-status.txt"
fi
compare_pg_config "$pg_tag" > "$out/postgres-final-config-diff.json"
docker run --rm --network none --entrypoint sh "$pg_tag" -ec 'postgres --version; gosu --version; sha256sum /usr/local/bin/gosu; apk info -v' > "$out/postgres-inventory.txt"
grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-inventory.txt" || exit 2
docker build --no-cache "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$python_base" --build-arg "RCLONE_BASE=$rclone_base" -t "xtrapec-api:$version" ./backend
docker build --no-cache "${qa_build_args[@]}" --build-arg "NODE_BASE=$node_base" --build-arg "NGINX_BASE=$nginx_base" -t "xtrapec-web:$version" ./frontend
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip check
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip freeze --all > "$out/python-resolved.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint rclone "xtrapec-api:$version" version > "$out/rclone-version.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -c 'import ldap3, webauthn, openpyxl, pywebpush, app.main; print("API imports OK")'
docker image inspect "xtrapec-api:$version" "xtrapec-web:$version" "xtrapec-postgres-qa:$version" --format '{{.RepoTags}} {{.Id}}' > "$out/candidate-images.txt"
printf 'Candidate build PASS; no deploy. Evidence: %s\n' "$out"
