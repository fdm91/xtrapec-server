#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
bash scripts/security_runtime_083/local-guard.sh
S="$PWD/scripts/security_runtime_083"
inputs=/srv/media/.xtrapec-build/server-inputs
ctx="$RUNNER_TEMP/candidate-contexts"
mkdir "$ctx"
retrieve(){
  local id=$1 name=$2 digest=$3 target="$inputs/$2" tmp
  if [ ! -e "$target" ]; then
    tmp=$(mktemp "$inputs/.candidate-download.XXXXXXXX")
    if ! gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "$tmp"; then
      rm -f "$tmp"; echo "STOP: restore exact original $name from private Drive" >&2; return 1
    fi
    if ! printf '%s  %s\n' "$digest" "$tmp" | sha256sum -c -; then rm -f "$tmp"; return 1; fi
    mv -n "$tmp" "$target"
  fi
  test -f "$target" && test ! -L "$target"
  printf '%s  %s\n' "$digest" "$target" | sha256sum -c -
}
retrieve 15360376456 native-input-lock-46384007280.zip 80a343975462eb10f893a3a66d858893f2d21583afb0636bbcbd2afada455f5a
retrieve 15314219590 rclone-qualified.zip c8553fc8a427a66216a6fd77680c2ffdaebadfb425d235e5d6ee242727faf478
retrieve 15386397344 grpc-frozen-46426879274-1.zip 20db1ec4f7eae25d03b6196f36343e59d56e6caf7ef7df4b404f783d44801789
python3 "$S/local_combined_inputs.py" gateway "$RUNNER_TEMP" "$inputs/grpc-frozen-46426879274-1.zip"
mkdir "$ctx/crypto" "$ctx/native" "$ctx/recipes"
python3 "$S/unpack.py" "$RUNNER_TEMP/runtime-apk-bundle" "$ctx/crypto/apk" apk qualified-local
python3 "$S/unpack.py" "$RUNNER_TEMP/runtime-crypto-40" "$ctx/source40" 4.0 qualified-local
cmp "$S/apk-lock.json" "$ctx/crypto/apk/evidence/apk-lock.json"
cp -a "$ctx/source40/wheelhouse" "$ctx/crypto/"
cp "$ctx/source40/wheel-native.sha256" "$ctx/crypto/"
cp -a "$RUNNER_TEMP/grpc-source-wheel" "$ctx/crypto/grpc"
printf '%s  %s\n' 45aaf3b863117ea7f6b6db0105ef76a0812c8fd6a0d6572e8f1ea6b5b2922625 "$ctx/crypto/wheelhouse/"cryptography-50.0.2-*.whl | sha256sum -c -
test "$(cat "$ctx/crypto/wheel-native.sha256")" = 04d31ec9b59cec898117899712ac4b9f6b23a1b38998a6d99e430af82c26ea7f
python3 backend/psycopg-build/locked_inputs.py prepare "$inputs/native-input-lock-46384007280.zip" "$ctx/native/out"
python3 scripts/native_crypto_083/prepare-locked-api.py "$inputs/rclone-qualified.zip" "$ctx/rclone" "$ctx/rclone-evidence"
for component in api web postgres gateway; do
  case "$component" in api) dir=backend;; web) dir=frontend;; postgres) dir=postgres;; gateway) dir=push-gateway;; esac
  args=()
  if [ "$component" = gateway ]; then args=(combined-local); fi
  mkdir "$ctx/recipes/$component"
  python3 "$S/prepare.py" "$component" "$dir/Dockerfile" "$ctx/recipes/$component/Dockerfile" apk "${args[@]}"
done
(cd "$ctx/recipes"; sha256sum -- */Dockerfile > SHA256SUMS)
echo 'PASS: frozen APK, Cryptography, gRPC, libpq and rclone inputs; effective recipes generated'
