#!/usr/bin/env bash
# Owned acceptance only; legacy resource cleanup deliberately removed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/acceptance_entry.sh"
PYTHON="$(cronpilot_acceptance_python "$ROOT")"
exec "$PYTHON" -B "$ROOT/scripts/verify_acceptance.py" --entry compose "$@"
