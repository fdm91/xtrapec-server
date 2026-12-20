#!/usr/bin/env bash
# Maintain one interactive entry point for release publication from WSL.
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# != 1 && $# != 2 ]] || [[ $# == 2 && "$2" != --check ]]; then
    echo "Usage: bash scripts/publish-wsl.sh /absolute/path/manifest.json [--check]" >&2
    exit 2
fi
manifest="$(realpath -e -- "$1")"
if [[ ! -f "$manifest" ]]; then
    echo "Release manifest is missing" >&2
    exit 2
fi
# A release-independent CLI can be installed locally without replacing system gh.
local_tools="${XDG_DATA_HOME:-$HOME/.local/share}/xtrapec-release/bin"
export PATH="$local_tools:$PATH"
if ! gh api --help | grep -- '--slurp' >/dev/null; then
    echo "Install GitHub CLI with gh api --slurp support in $local_tools or on PATH." >&2
    exit 2
fi
cd -- "$root"
exec python3 -B release/publisher/wsl.py "$manifest" "${@:2}"
