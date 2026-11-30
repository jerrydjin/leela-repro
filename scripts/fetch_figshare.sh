#!/usr/bin/env bash
# Wrapper — checksums in manifests/figshare_29959928_minimum.json
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec python3 "$ROOT/scripts/fetch_figshare.py" "$@"