#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
bash scripts/security_runtime_083/local-guard.sh
S="$PWD/scripts/security_runtime_083"
root=$(python3 "$S/local_storage.py" --root)
inputs="$root/server-inputs"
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
python3 "$S/local_combined_inputs.py" gateway "$RUNNER_TEMP" "$inputs/grpc-frozen-46426879274-1.zip" vendor
mkdir "$ctx/native" "$ctx/recipes"
vendor_archive="$inputs/xtrapec-083-vendor-inputs-evidence.tar.gz"
if [ ! -e "$vendor_archive" ] && [ "$root" = /srv/media/.xtrapec-build ]; then
  vendor_archive="$root/server-runs/vendor-inputs-ea2b836.Guy0Kh6b/xtrapec-083-vendor-inputs-evidence.tar.gz"
fi
python3 scripts/native_candidate_083/vendor_inputs.py prepare "$vendor_archive" "$ctx/crypto"
python3 scripts/native_candidate_083/vendor_inputs.py stage-sqlite "$inputs/sqlite-libs-3.54.1-r0.apk" "$ctx/crypto"
cp -a "$RUNNER_TEMP/grpc-source-wheel" "$ctx/crypto/grpc"
python3 backend/psycopg-build/locked_inputs.py prepare "$inputs/native-input-lock-46384007280.zip" "$ctx/native/out"
python3 scripts/native_crypto_083/prepare-locked-api.py "$inputs/rclone-qualified.zip" "$ctx/rclone" "$ctx/rclone-evidence"
for component in api web postgres gateway; do
  case "$component" in api) dir=backend;; web) dir=frontend;; postgres) dir=postgres;; gateway) dir=push-gateway;; esac
  args=()
  if [ "$component" = gateway ]; then args=(combined-local); fi
  mkdir "$ctx/recipes/$component"
  python3 "$S/prepare.py" "$component" "$dir/Dockerfile" "$ctx/recipes/$component/Dockerfile" apk "${args[@]}"
  python3 scripts/native_candidate_083/vendor_inputs.py recipe "$component" "$ctx/recipes/$component/Dockerfile"
done
(cd "$ctx/recipes"; sha256sum -- */Dockerfile > SHA256SUMS)
echo 'PASS: frozen official vendor APKs and wheels plus exact supplemental SQLite APK; retained gRPC, libpq and rclone; effective recipes generated'
