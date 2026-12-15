#!/usr/bin/env bash
# Exact runtime qualification; private CI only, no registry writes.
set -Eeuo pipefail
test "$GITHUB_REPOSITORY" = fdm91github/xtrapec
test "$GITHUB_REF" = refs/heads/release-integration-083
test "$RUNNER_ENVIRONMENT" = github-hosted
sha256sum -c SOURCE_SHA256SUMS.txt >/dev/null
out="$RUNNER_TEMP/rclone-integration"
work=$(mktemp -d "$RUNNER_TEMP/rclone-runtime.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
api="xtrapec-rclone-integrated:api-$GITHUB_RUN_ID"
build_contexts=()
if [[ -n ${XTRAPEC_NATIVE_INPUTS_CONTEXT:-} || -n ${XTRAPEC_RCLONE_CONTEXT:-} ]]; then
  [[ -d "${XTRAPEC_NATIVE_INPUTS_CONTEXT:?missing native context}/out" && -d "${XTRAPEC_RCLONE_CONTEXT:?missing rclone context}/out" ]]
  build_contexts=(--build-context "native_inputs=$XTRAPEC_NATIVE_INPUTS_CONTEXT" --build-context "rclone_build=$XTRAPEC_RCLONE_CONTEXT")
fi
printf 'commit=%s\nrun=%s\nattempt=%s\npublic_release=BLOCKED\n' "$GITHUB_SHA" "$GITHUB_RUN_ID" "$GITHUB_RUN_ATTEMPT" > "$out/identity.txt"
docker buildx build "${build_contexts[@]}" --platform linux/amd64 --load --target runtime --label "org.opencontainers.image.revision=$GITHUB_SHA" -t "$api" backend > "$out/api-build.log" 2>&1 || { tail -n 80 "$out/api-build.log"; exit 1; }
docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}' "$api" > "$out/image.txt"
id=$(docker create "$api")
docker cp "$id:/usr/local/bin/rclone" "$work/runtime-rclone"
docker rm "$id"
cmp "$out/rclone" "$work/runtime-rclone"
sha256sum "$work/runtime-rclone" | sed 's@  .*@  /usr/local/bin/rclone@' > "$out/runtime-rclone.sha256"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001:10001 --tmpfs /tmp:rw,noexec,nosuid,nodev,size=33554432,mode=1777 --mount "type=bind,src=$PWD/backend/rclone-build/smoke.sh,dst=/smoke.sh,readonly" --entrypoint /bin/sh "$api" /smoke.sh > "$out/runtime-smoke.txt" 2>&1
bash scripts/native_crypto_083/check-runtime.sh "$api" "$out"
curl --fail --silent --show-error --location --proto '=https' --tlsv1.2 --retry 2 --max-time 300 https://github.com/aquasecurity/trivy/releases/download/v0.76.2/trivy_0.76.2_Linux-64bit.tar.gz -o "$work/trivy.tgz"
printf '%s  %s\n' bc0fc726e017b8927a62b2d3531d7a84ee01769daf5c99ed866dced54089fdbf "$work/trivy.tgz" | sha256sum -c -
tar -xzf "$work/trivy.tgz" -C "$work" trivy
export TRIVY_CACHE_DIR="$work/trivy-cache"
"$work/trivy" image --download-db-only --timeout 10m
"$work/trivy" --version > "$out/trivy-version.txt"
"$work/trivy" fs --scanners secret,misconfig --ignorefile /dev/null --format json --output "$out/source-scan.json" --timeout 10m backend
docker save "$api" -o "$work/image.tar"
"$work/trivy" image --input "$work/image.tar" --scanners vuln,secret --list-all-pkgs --ignorefile /dev/null --format json --output "$out/image-scan.json" --timeout 10m
"$work/trivy" image --input "$work/image.tar" --format cyclonedx --output "$out/sbom.cdx.json" --timeout 10m
python3 backend/rclone-build/qualify.py scan "$out/image-scan.json" "$out/source-scan.json" "$out/sbom.cdx.json" > "$out/raw-gate.txt"
printf 'qualification=PASS_RCLONE_INTEGRATION_ONLY\npublic_release=BLOCKED\n' > "$out/result.txt"
