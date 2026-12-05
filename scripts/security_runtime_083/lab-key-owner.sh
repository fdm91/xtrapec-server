#!/usr/bin/env bash
# Synthetic fixture key only; no host sudo in the private rootless lab.
set -Eeuo pipefail
image=$1
owner=$2
key=$3
[[ "$owner" =~ ^[0-9]+:[0-9]+$ ]]
test -f "$key" && test -O "$key" && test ! -L "$key"
if [ "${XTRAPEC_LOCAL_LAB:-}" = 1 ]; then
  test "$RUNNER_ENVIRONMENT" = local-private
  profile=$(python3 "$(dirname "${BASH_SOURCE[0]}")/local_storage.py" --profile)
  case "$profile" in
    media-server) expected_socket="unix:///run/user/$(id -u)/xtrapec-server/docker.sock";;
    omen-wsl2) expected_socket="unix:///run/user/1000/docker.sock";;
    *) exit 2;;
  esac
  test "$DOCKER_HOST" = "$expected_socket"
  [[ "$(realpath "$key")" == "$RUNNER_TEMP/"* ]]
  test "$(basename "$key")" = server.key
  chmod 0600 "$key"
  docker run --rm --network none --read-only --user 0:0 \
    --cap-drop ALL --cap-add CHOWN --security-opt no-new-privileges \
    --mount "type=bind,src=$key,dst=/tls-key" --entrypoint sh "$image" -ec \
    'chown "$1" /tls-key; test "$(stat -c "%u:%g:%a" /tls-key)" = "$1:600"' sh "$owner"
else
  sudo chown "$owner" "$key"
  sudo chmod 0600 "$key"
fi
