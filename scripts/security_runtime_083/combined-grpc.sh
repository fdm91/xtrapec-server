#!/usr/bin/env bash
# Synthetic loopback only; no real FCM provider or production network.
set -Eeuo pipefail
tag=$1
out=$2
work=$3
expected=${4:-c931290a2d5ec17cc4e2d485ff1ab8f6a8211d1ffc87104b0594bef28efb39c1}
case "$expected" in c931290a2d5ec17cc4e2d485ff1ab8f6a8211d1ffc87104b0594bef28efb39c1|6f1ae5881300d449102c2e0325f34f7f1a39b3412819a107ad10050c27fdf448) ;; *) exit 1;; esac
S="$PWD/scripts/security_runtime_083"
probe="${XTRAPEC_QA_FIXTURES:-$PWD}/scripts/security_runtime_083/combined-grpc-probe.py"
cert="$work/grpc-certs"
mkdir -p "$cert"
chmod 0755 "$work" "$cert"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=XtraPEC-Lab-CA -keyout "$work/grpc-ca.key" -out "$cert/ca.crt" >/dev/null 2>&1
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=XtraPEC-Wrong-CA -keyout "$work/grpc-wrong.key" -out "$cert/wrong-ca.crt" >/dev/null 2>&1
openssl req -new -newkey rsa:2048 -nodes -subj /CN=localhost -keyout "$cert/server.key" -out "$work/grpc-server.csr" >/dev/null 2>&1
printf 'subjectAltName=DNS:localhost\nextendedKeyUsage=serverAuth\n' > "$work/grpc-server.ext"
openssl x509 -req -in "$work/grpc-server.csr" -CA "$cert/ca.crt" -CAkey "$work/grpc-ca.key" -CAcreateserial -days 1 -extfile "$work/grpc-server.ext" -out "$cert/server.crt" >/dev/null 2>&1
chmod 0644 "$cert/"*.crt
bash "$S/lab-key-owner.sh" "$tag" 10001:10001 "$cert/server.key"
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges -e PYTHONPATH=/app -e "LAB_GRPC_NATIVE_SHA256=$expected" --mount "type=bind,src=$cert,dst=/tls,readonly" --mount "type=bind,src=$probe,dst=/probe.py,readonly" --entrypoint python "$tag" /probe.py > "$out/combined-grpc-tls.json" 2> "$out/combined-grpc-tls-stderr.txt" || { tail -n 40 "$out/combined-grpc-tls-stderr.txt"; exit 1; }
grep -Ei 'CERTIFICATE_VERIFY_FAILED|unable to get local issuer certificate' "$out/combined-grpc-tls-stderr.txt" > "$out/combined-grpc-ca-rejection.txt"
native=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["native"])' "$out/combined-grpc-tls.json")
id=$(docker create "$tag")
docker cp "$id:$native" "$work/cygrpc.so"
docker rm "$id"
printf '%s  %s\n' "$expected" "$work/cygrpc.so" | sha256sum -c -
readelf -d "$work/cygrpc.so" > "$out/combined-cygrpc-elf.txt"
if grep -Ei 'NEEDED.*\[lib(ssl|crypto)' "$out/combined-cygrpc-elf.txt"; then exit 1; fi
grep -Fq 'libstdc++.so.6' "$out/combined-cygrpc-elf.txt"
# Inspect the actual installed patched native module, not only its version string.
nm -C "$work/cygrpc.so" > "$work/combined-cygrpc-symbols.txt"
if grep -Fq 'DIST_POINT_set_dpname' "$work/combined-cygrpc-symbols.txt"; then exit 1; fi
grep -F 'bssl::x509v3_cache_extensions' "$work/combined-cygrpc-symbols.txt" > "$out/combined-cygrpc-backport.txt"
printf '%s\n' 'CVE-2026-35189 native symbol absent; X509 positive control present' >> "$out/combined-cygrpc-backport.txt"
rm "$work/cygrpc.so" "$work/combined-cygrpc-symbols.txt"
