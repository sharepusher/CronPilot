# shellcheck shell=bash
# Read-only interpreter selection. No bootstrap, port probing, Docker or EXIT trap.
cronpilot_acceptance_python() {
  local root="$1" candidate
  for candidate in "$root/.venv-py311/bin/python" "$root/.venv-py310/bin/python" python3; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -B -c 'import sys; assert (3,10)<=sys.version_info[:2]<=(3,11)' 2>/dev/null; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  echo 'ERROR: installed Python 3.10–3.11 required; no automatic install' >&2
  return 2
}
