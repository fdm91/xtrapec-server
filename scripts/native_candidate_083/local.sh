#!/usr/bin/env bash
# Private candidate only; never use the production Docker engine.
set -Eeuo pipefail
umask 077
profile=$(python3 scripts/security_runtime_083/local_storage.py --profile)
root=$(python3 scripts/security_runtime_083/local_storage.py --root)
mode=${1:-preflight}
case "$mode" in preflight|build) ;; *) exit 2;; esac
test "$(id -un)" = xtrapec-build
test "$(pwd -P)" = "$root/xtrapec-server"
test "${GITHUB_ACTIONS:-}" != true
python3 scripts/security_runtime_083/local_storage.py
unset DOCKER_CONTEXT DOCKER_CERT_PATH DOCKER_TLS_VERIFY DOCKER_TLS DOCKER_API_VERSION BUILDKIT_HOST BUILDX_BUILDER BUILDX_CONFIG GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN
export DOCKER_CONFIG="$root/server-docker-config"
case "$profile" in
  media-server) export DOCKER_HOST="unix:///run/user/$(id -u)/xtrapec-server/docker.sock";;
  omen-wsl2) export DOCKER_HOST="unix:///run/user/1000/docker.sock" BUILDX_BUILDER=default;;
  *) exit 2;;
esac
test -d "$DOCKER_CONFIG" && test -O "$DOCKER_CONFIG" && test ! -L "$DOCKER_CONFIG"
test "$(stat -c %a "$DOCKER_CONFIG")" = 700
test "$(realpath "$DOCKER_CONFIG")" = "$DOCKER_CONFIG"
export XDG_RUNTIME_DIR="/run/user/$(id -u)" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus"
export GH_PROMPT_DISABLED=1 GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
export XTRAPEC_LOCAL_LAB=1 RUNNER_ENVIRONMENT=local-private
branch=$(git branch --show-current)
case "$branch" in develop|release-integration-083|security/vendor-runtime|feature/provider-retention|release/1.0.0) ;; *) exit 2;; esac
export GITHUB_REPOSITORY=fdm91github/xtrapec GITHUB_REF="refs/heads/$branch"
export GITHUB_SHA="$(git rev-parse HEAD)" GITHUB_RUN_ATTEMPT=1
export GITHUB_RUN_ID="local-$(date -u +%Y%m%dT%H%M%SZ)-$(git rev-parse --short=12 HEAD)"
for d in server-runs server-inputs; do
  test -d "$root/$d" && test ! -L "$root/$d" && test -O "$root/$d"
done
test ! -L "$root/server-build.lock"
exec 9>"$root/server-build.lock"
flock -n 9 || { echo 'STOP: another server build is active' >&2; exit 1; }
if pgrep -u "$(id -u)" -f 'GradleDaemon|qemu-system-x86_64|org.gradle.launcher' >/dev/null; then
  echo 'STOP: Android build/emulator active' >&2; exit 1
else
  test "$?" = 1
fi
test "$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)" -ge 8388608 || { echo "STOP: less than 8 GiB available memory" >&2; exit 1; }
test "$(df -Pk "$root" | awk 'NR==2{print $4}')" -ge 52428800
export RUNNER_TEMP="$root/server-runs/$GITHUB_RUN_ID" TMPDIR="$root/server-runs/$GITHUB_RUN_ID"
mkdir -m 0700 "$RUNNER_TEMP"
exec > >(tee -a "$RUNNER_TEMP/local-candidate.log") 2>&1
trap 'rc=$?; printf "candidate_exit=%s\npublic_release=BLOCKED\n" "$rc"; echo "Private run: $RUNNER_TEMP"' EXIT
bash scripts/security_runtime_083/local-guard.sh
sha256sum -c SOURCE_SHA256SUMS.txt >/dev/null
for s in scripts/native_candidate_083/*.sh scripts/build_private_candidate.sh; do bash -n "$s"; done
python3 -m unittest discover -s scripts/native_candidate_083 -p 'test_*.py'
python3 -m unittest discover -s backend/rclone-build -p 'test_*.py'
python3 -m unittest discover -s scripts -p 'test_candidate_security.py'
bash scripts/native_candidate_083/prepare-inputs.sh
if [ "$mode" = preflight ]; then
  echo 'PASS: original input bytes and effective candidate recipes; no image build'
  exit 0
fi
bash scripts/build_private_candidate.sh --local-native
