# shellcheck shell=bash
# Credentials are env-variable names, never positional password values.
# Usage: smoke_http_suite BASE --username USER --expected-role ROLE --profile web --password-env VAR
smoke_http_suite() {
  local base="$1" root python
  shift
  root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  source "$root/scripts/acceptance_entry.sh"
  python="$(cronpilot_acceptance_python "$root")" || return 2
  "$python" -B "$root/scripts/smoke_routes.py" --live --base "$base" "$@"
}
