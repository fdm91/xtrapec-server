#!/usr/bin/env bash
# Explicit local-only laboratory authorization; never emulate a hosted runner.
set -Eeuo pipefail
profile=$(python3 "$(dirname "${BASH_SOURCE[0]}")/local_storage.py" --profile)
root=$(python3 "$(dirname "${BASH_SOURCE[0]}")/local_storage.py" --root)
test "${XTRAPEC_LOCAL_LAB:-}" = 1
test "${GITHUB_ACTIONS:-}" != true
test "${RUNNER_ENVIRONMENT:-}" = local-private
test "$(id -un)" = xtrapec-build
test "$(uname -m)" = x86_64
test "$(pwd -P)" = "$root/xtrapec-server"
branch=$(git branch --show-current)
case "$branch" in develop|release-integration-083|security/vendor-runtime|feature/provider-retention|release/1.0.0) ;; *) echo "STOP: unauthorized local candidate branch" >&2; exit 1;; esac
case "$(git remote get-url origin)" in https://github.com/fdm91/xtrapec.git|https://github.com/fdm91github/xtrapec.git) ;; *) echo "STOP: unexpected repository remote" >&2; exit 1;; esac
status=$(git status --porcelain --untracked-files=all)
test -z "$status"
test "$(gh api user --jq .id)" = 149594646
test "$(gh api user --jq .login)" = fdm91
test "$(gh api repos/fdm91/xtrapec --jq '[.id,.private]|join(":")')" = 1473774976:true
test "$(gh api repos/fdm91/xtrapec --jq '[.owner.id,.full_name]|join(":")')" = 149594646:fdm91/xtrapec
test "$(gh api "repos/fdm91/xtrapec/git/ref/heads/$branch" --jq .object.sha)" = "$(git rev-parse HEAD)"
test "$GITHUB_SHA" = "$(git rev-parse HEAD)"
test "$GITHUB_REF" = "refs/heads/$branch"
test "$GITHUB_REPOSITORY" = fdm91/xtrapec
[[ "$GITHUB_RUN_ID" =~ ^local-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{12}$ ]]
test "$GITHUB_RUN_ATTEMPT" = 1
test -d "$root" && test -O "$root" && test ! -L "$root" || exit 1
test "$(stat -c %a "$root")" = 700
test "$(realpath "$root")" = "$root"
python3 "$(dirname "${BASH_SOURCE[0]}")/local_storage.py"
test "$(realpath "$RUNNER_TEMP")" = "$root/server-runs/$GITHUB_RUN_ID"
test -O "$RUNNER_TEMP" && test "$(stat -c %a "$RUNNER_TEMP")" = 700 || exit 1
# No access to the production daemon or any inherited Docker context.
test -z "${DOCKER_CONTEXT:-}"
test "$DOCKER_CONFIG" = "$root/server-docker-config"
case "$profile" in
  media-server) test "$DOCKER_HOST" = "unix:///run/user/$(id -u)/xtrapec-server/docker.sock";;
  omen-wsl2) test "$DOCKER_HOST" = "unix:///run/user/1000/docker.sock";;
  *) exit 2;;
esac
test -S "${DOCKER_HOST#unix://}" && test -O "${DOCKER_HOST#unix://}" || exit 1
docker info --format '{{json .SecurityOptions}}' | python3 -c 'import json,sys; assert any(x == "name=rootless" or x.startswith("name=rootless,") for x in json.load(sys.stdin))'
test "$(docker info --format '{{.CgroupVersion}}')" = 2
if [ "$profile" = omen-wsl2 ]; then
  test "$(docker info --format '{{.DockerRootDir}}')" = /home/xtrapec-build/.local/share/docker
  test "$(systemctl --user show docker.service --property=ActiveState --value)" = active
  cg=$(systemctl --user show docker.service --property=ControlGroup --value)
  [[ "$cg" == /user.slice/* ]]
  test -r "/sys/fs/cgroup$cg/cpu.max" && test -r "/sys/fs/cgroup$cg/memory.max"
  test ! -S /var/run/docker.sock
  test "${BUILDX_BUILDER:-}" = default
  test -z "${BUILDX_CONFIG:-}"
  # Drain the full inspection output; grep -q can close the pipe early under pipefail.
  docker buildx inspect default | grep -E '^Driver:[[:space:]]+docker[[:space:]]*$' >/dev/null
  echo 'PASS: dedicated OMEN rootless daemon and default Docker builder'
else
  test "$(docker info --format '{{.DockerRootDir}}')" = "$root/server-docker"
test "$(systemctl --user show xtrapec-server-build-docker.service --property=ActiveState --value)" = active
test "$(systemctl --user show xtrapec-server-build-docker.service --property=MemoryMax --value)" = 8589934592
cg=$(systemctl --user show xtrapec-server-build-docker.service --property=ControlGroup --value)
[[ "$cg" == /user.slice/* ]]
test "$(cat "/sys/fs/cgroup$cg/memory.max")" = 8589934592
awk '$1 ~ /^[0-9]+$/ && $2 > 0 && $1 <= 2*$2 {ok=1} END{exit !ok}' "/sys/fs/cgroup$cg/cpu.max"
fi
# Docker server is dedicated to this local workload. No credentials in build contexts.
echo 'PASS: private local rootless Docker, exact remote commit and release hold context'
