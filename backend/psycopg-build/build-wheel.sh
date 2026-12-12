#!/bin/sh
# Build only the qualified official psycopg C source. No generic sdist fallback.
set -eu
umask 022
test "$#" = 1
out=$1
mkdir -p "$out"
test -z "$(ls -A "$out")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
command -v pg_config >/dev/null
python -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --only-binary=:all: setuptools==80.3.1 wheel==0.46.3
"$work/venv/bin/python" -m pip wheel --no-index --no-deps --no-build-isolation --wheel-dir "$out" 'https://files.pythonhosted.org/packages/48/f5/13c6bf88f6ccadc2930066cc5369cee431fc2c87a1ddb621fc27cfe7d8f3/psycopg_c-3.3.2.tar.gz#sha256=a65927731d394cc77bbf85d02d0311d7843616a4a627f3e816e94ad3a052ef83'
(
  cd "$out"
  set -- psycopg_c-3.3.2-*.whl
  test "$#" = 1 && test -f "$1"
  sha256sum "$1" > SHA256SUMS
  pg_config --version > pg-config.txt
)
