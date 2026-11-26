#!/usr/bin/env bash
echo 'BLOCKED: 0.8.2 development source; original RC2 tooling is historical. No publish/deploy.' >&2
exit 3
set -Eeuo pipefail
cd "$(dirname "$0")/.."
exec python3 scripts/publish_rc2.py "$@"
