#!/usr/bin/env bash
echo 'BLOCKED: 0.4.0-rc.1 development source; original RC2 tooling is historical. No publish/deploy.' >&2
exit 3
# Candidate build only. No Compose, live volumes or publish.
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/.."
version=0.3.0-rc.2
command -v docker >/dev/null
command -v python3 >/dev/null
node_version=$(python3 -c 'import json;print(json.load(open("frontend/package.json"))["version"])')
[[ "$node_version" == "$version" ]]
if [[ -n ${QA_RC2_BUILD_OUT:-} ]]; then
  [[ "$QA_RC2_BUILD_OUT" == "$PWD"/qa-rc2-*/build ]] || exit 2
  out="$QA_RC2_BUILD_OUT"; mkdir "$out"
else out=$(mktemp -d "$PWD/qa-build-XXXXXXXX"); fi
exec > >(tee "$out/build.log") 2>&1
printf 'Build evidence: %s\n' "$out"
source scripts/qa_resources_030rc2.sh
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
pg_tag="xtrapec-postgres:$version"
resume=${QA_RC2_RESUME_FROM:-}
if [[ -n "$resume" ]]; then
  # Reuse only the exact previous build evidence and the corresponding local PostgreSQL candidate.
  python3 scripts/qa_resume_build_030rc2.py prepare "$resume" "$out/resume-origin"
  cp "$out/resume-origin/base-digests.txt" "$out/base-digests.txt"
  resolve_local() {
    local tag=$1 ref actual
    ref=$(awk -v tag="$tag" '$1==tag {print $2}' "$out/base-digests.txt")
    [[ "$ref" =~ ^[^[:space:]]+@sha256:[a-f0-9]{64}$ ]] || { echo "BLOCKED: invalid base reference / Base non valida: $tag" >&2; return 2; }
    actual=$(docker image inspect --format '{{.Id}}' "$ref") || { echo "BLOCKED: pinned local base missing / Base locale assente: $ref" >&2; return 2; }
    [[ "$actual" =~ ^sha256:[a-f0-9]{64}$ ]] || return 2
    printf '%s %s\n' "$ref" "$actual" >> "$out/resume-base-local-ids.txt"
    printf '%s' "$ref"
  }
  python_base=$(resolve_local python:3.13-slim-trixie)
  rclone_base=$(resolve_local rclone/rclone:1.76.0)
  node_base=$(resolve_local node:22-alpine)
  nginx_base=$(resolve_local nginx:stable-alpine)
  pg_base=$(resolve_local postgres:17-alpine)
  pg_id=$(docker image inspect --format '{{.Id}}' "$pg_tag")
  [[ "$pg_id" =~ ^sha256:25ade9baf801[a-f0-9]{52}$ ]] || { echo 'BLOCKED: PostgreSQL candidate differs from the original build / Candidata PostgreSQL differente' >&2; exit 2; }
  printf '%s\n' "$pg_id" > "$out/resumed-postgres-id.txt"
  echo "Reusing PostgreSQL / Riutilizzo PostgreSQL: $pg_id (original build logged 12 hex digits)"
else
  python_base=$(resolve python:3.13-slim-trixie)
  rclone_base=$(resolve rclone/rclone:1.76.0)
  node_base=$(resolve node:22-alpine)
  nginx_base=$(resolve nginx:stable-alpine)
  pg_base=$(resolve postgres:17-alpine)
  docker build --no-cache "${qa_build_args[@]}" --build-arg "POSTGRES_BASE=$pg_base" -t "$pg_tag" ./postgres
  pg_id=$(docker image inspect --format '{{.Id}}' "$pg_tag")
fi
[[ "$pg_id" =~ ^sha256:[a-f0-9]{64}$ ]] || exit 2
printf '%s\n' "$pg_base" > "$out/postgres-base-reference.txt"
# Check runtime settings without treating Docker's null/empty default User as a difference.
compare_pg_config(){
  docker image inspect "$pg_base" "$1" | python3 -c 'import json,sys; a,b=json.load(sys.stdin); la=a["RootFS"]["Layers"]; lb=b["RootFS"]["Layers"]; a,b=a["Config"],b["Config"]; fields=("Entrypoint","Cmd","User","Env","WorkingDir","Volumes","ExposedPorts","StopSignal","Healthcheck"); a["User"]=a.get("User") or ""; b["User"]=b.get("User") or ""; delta={k:[a.get(k),b.get(k)] for k in fields if a.get(k)!=b.get(k)}; ancestry=lb[:len(la)]==la; print(json.dumps({"changed_fields":delta,"base_layers":len(la),"candidate_layers":len(lb),"ancestry":ancestry},indent=2)); sys.exit(bool(delta) or not ancestry)'
}
compare_pg_config "$pg_id" > "$out/postgres-config-diff.json"
gosu_version=$(docker run --rm --network none --entrypoint gosu "$pg_id" --version)
printf '%s\n' "$gosu_version" > "$out/gosu-upstream-version.txt"
# The beta29 lookup of v1.20.0 returned 404 unknown revision. Do not
# substitute an unverifiable source or skip Trivy. Fresh upstream only here.
printf 'Official upstream plus stable Alpine updates; exact derived image is the QA AND distribution candidate; gosu retained from resolved upstream; binary hash recorded; raw findings retained.\n' > "$out/gosu-status.txt"
compare_pg_config "$pg_id" > "$out/postgres-final-config-diff.json"
docker run --rm --network none --entrypoint sh "$pg_id" -ec 'postgres --version; gosu --version; sha256sum /usr/local/bin/gosu; apk info -v' > "$out/postgres-inventory.txt"
if [[ -n "$resume" ]]; then
  for file in postgres-base-reference.txt postgres-config-diff.json postgres-final-config-diff.json postgres-inventory.txt; do
    cmp -s "$out/$file" "$out/resume-origin/$file" || { echo "BLOCKED: previous PostgreSQL evidence differs / Evidenza PostgreSQL differente: $file" >&2; exit 2; }
  done
fi
# Read the installed inventory, never the online repository indexes. apk info -v PKG
# prints detailed fields, not the no-argument package list (apk-tools 3).
v=$(python3 scripts/qa_resume_build_030rc2.py version "$out/postgres-inventory.txt")
if [[ "$v" == 2.13.9-r3 ]]; then
  r='='
else
  r=$(docker run --rm --network none --entrypoint apk "$pg_id" --no-network version -t "$v" 2.13.9-r3)
fi
[[ "$r" == '=' || "$r" == '>' ]] || { echo "BLOCKED: libxml2 below minimum / inferiore al minimo: $v" >&2; exit 2; }
printf 'libxml2 %s meets minimum 2.13.9-r3 / versione minima soddisfatta\n' "$v" | tee "$out/postgres-libxml2-check.txt"
[[ $(docker image inspect --format '{{.Id}}' "$pg_tag") == "$pg_id" ]] || exit 2
grep -Eq '^postgres \(PostgreSQL\) 17\.' "$out/postgres-inventory.txt" || exit 2
docker build --pull=false --no-cache "${qa_build_args[@]}" --build-arg "PYTHON_BASE=$python_base" --build-arg "RCLONE_BASE=$rclone_base" -t "xtrapec-api:$version" ./backend
docker build --pull=false --no-cache "${qa_build_args[@]}" --build-arg "NODE_BASE=$node_base" --build-arg "NGINX_BASE=$nginx_base" -t "xtrapec-web:$version" ./frontend
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip check
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -m pip freeze --all > "$out/python-resolved.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint rclone "xtrapec-api:$version" version > "$out/rclone-version.txt"
docker run --rm "${qa_run_args[@]}" --network none --entrypoint python "xtrapec-api:$version" -c 'import ldap3, webauthn, openpyxl, pywebpush, app.main; print("API imports OK")'
[[ $(docker image inspect --format '{{.Id}}' "$pg_tag") == "$pg_id" ]] || exit 2
docker image inspect "xtrapec-api:$version" "xtrapec-web:$version" "xtrapec-postgres:$version" --format '{{.RepoTags}} {{.Id}}' > "$out/candidate-images.txt"
printf 'Candidate build PASS; no deploy. Evidence: %s\n' "$out"
