#!/bin/sh
# Private integration: exact full upstream source and tested module delta.
set -eu
umask 022
export GIT_TERMINAL_PROMPT=0 GOENV=off GOTOOLCHAIN=local GOOS=linux GOARCH=amd64 CGO_ENABLED=0 GOMAXPROCS=6 GOWORK=off
export GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org GOPRIVATE='' GONOPROXY='' GONOSUMDB='' GOINSECURE=''
export GOPATH=/work/gopath GOCACHE=/work/gocache GOMODCACHE=/work/gopath/pkg/mod GOBIN=/work/bin
unset GOFLAGS GOROOT
S=/recipe
E=/out
cd /work
[ "$(uname -m)" = x86_64 ]
curl --proto '=https' --proto-redir '=https' --tlsv1.2 --fail --location --retry 2 --max-time 180 -o go.tgz https://go.dev/dl/go1.27.5.linux-amd64.tar.gz
printf '%s  %s\n' 174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91 go.tgz | sha256sum -c
tar -xzf go.tgz
export PATH="/work/go/bin:/work/bin:$PATH"
go version | grep -Fx 'go version go1.27.5 linux/amd64'
mkdir source
cd source
git init -q
git remote add origin https://github.com/rclone/rclone.git
git fetch --no-tags --depth=1 origin refs/tags/v1.76.0:refs/tags/v1.76.0
[ "$(git rev-parse refs/tags/v1.76.0)" = 7172b5fb648701ec1d6f8c257954e16d35750714 ]
git checkout --detach 'refs/tags/v1.76.0^{commit}'
[ "$(git rev-parse HEAD)" = e982ff36668f5130d94b4f70409babb3d964df42 ]
[ "$(git rev-parse HEAD:go.mod)" = 1196da936a4d93b98a1533d56e0880ea436c2f37 ]
printf '%s  %s\n' 5c5915f6604000f5a6c004c3fa55718c34d18243e00cd27429bf000c92c85186 "$S/module-update.patch" | sha256sum -c
git apply --check "$S/module-update.patch"
git apply "$S/module-update.patch"
[ "$(git diff --name-only | sort | tr '\n' ' ')" = 'go.mod go.sum ' ]
git diff --check
check_lock(){
  printf '%s  %s\n' 39706c2e7757724758267dc9ff4dd2947047d7eb91e251770e3a2cb628c5d304 go.mod 68975b7a86ed5e64b6c06fa12a5132b603e3d79e29d46aef4ebd0478c87ff005 go.sum | sha256sum -c
}
check_lock
export GOFLAGS=-mod=readonly
# No dependency resolution or lock mutation in the integrated recipe.
for spec in crypto:v0.60.0 net:v0.64.0 sys:v0.50.0 term:v0.48.0 text:v0.44.0 sync:v0.25.0; do
  [ "$(go list -m -f '{{.Version}}' "golang.org/x/${spec%:*}")" = "${spec#*:}" ]
done
go list -m all > "$E/module-graph.txt"
printf '%s  %s\n' d90ccc3982aa85c3ab7a0acb535f437d293cc28bff9911130a8206e64825617d "$E/module-graph.txt" | sha256sum -c
if grep -E '^golang\.org/x/crypto/openpgp(/|[[:space:]]|$)' "$E/module-graph.txt"; then exit 3; fi
check_lock
for m in go.opentelemetry.io/otel go.opentelemetry.io/otel/metric go.opentelemetry.io/otel/trace go.opentelemetry.io/otel/log; do
  [ "$(go list -m -f '{{.Version}}' "$m")" = v1.47.0 ]
done
go mod download
go mod verify
go list -deps -f '{{.ImportPath}} {{join .Imports " "}}' . > "$E/full-deps.txt"
python "$S/verify.py" graph "$E/full-deps.txt" "$E/full-legacy-imports.txt"
GOPROXY=off go build -p 6 -trimpath -buildvcs=true -ldflags '-X github.com/rclone/rclone/fs.Version=v1.76.0-xtrapec.lab3' -o "$E/rclone" .
go mod verify
check_lock
go version -m "$E/rclone" > "$E/buildinfo.txt"
python "$S/verify.py" buildinfo "$E/buildinfo.txt" full > "$E/buildinfo-check.txt"
python "$S/qualify.py" binary "$E/buildinfo.txt" > "$E/crypto-buildinfo-check.txt"
go tool nm "$E/rclone" > /work/symbols.txt
if grep -F 'golang.org/x/crypto/openpgp' /work/symbols.txt; then exit 3; fi
GOFLAGS='' go install golang.org/x/vuln/cmd/govulncheck@v1.9.0
timeout 30m govulncheck -show verbose . > "$E/govulncheck-source.txt" 2>&1 || { cat "$E/govulncheck-source.txt"; exit 3; }
timeout 15m govulncheck -mode binary -show verbose "$E/rclone" > "$E/govulncheck-binary.txt" 2>&1 || { cat "$E/govulncheck-binary.txt"; exit 3; }
check_lock
cp go.mod go.sum "$E/"
# Retain the upstream license without guessing its contents.
if [ -f COPYING ]; then cp COPYING "$E/LICENSE"; elif [ -f LICENSE ]; then cp LICENSE "$E/LICENSE"; else exit 3; fi
printf 'upstream_commit=e982ff36668f5130d94b4f70409babb3d964df42\nsource=0\nbinary=0\npublic_release=BLOCKED\n' > "$E/provenance.txt"
(cd "$E"; sha256sum rclone LICENSE go.mod go.sum buildinfo.txt module-graph.txt crypto-buildinfo-check.txt full-deps.txt full-legacy-imports.txt govulncheck-source.txt govulncheck-binary.txt > SHA256SUMS)
