# CronPilot Python 3.10–3.11 自动检测（默认无需设置 PY）

cronpilot_python_ok() {
  "$1" -c 'import sys; v = sys.version_info; raise SystemExit(0 if (3, 10) <= v[:2] <= (3, 11) else 1)' 2>/dev/null
}

# 按 3.11→3.10→python3 探测（跳过 3.12+）
cronpilot_pick_python() {
  local explicit="${CRONPILOT_PY_OVERRIDE:-${PY:-}}"
  if [ -n "$explicit" ]; then
    if command -v "$explicit" >/dev/null 2>&1 && cronpilot_python_ok "$explicit"; then
      echo "$explicit"
      return 0
    fi
    echo "指定 Python=$explicit 不可用或版本不在 3.10–3.11" >&2
    return 1
  fi
  local cand
  for cand in python3.11 python3.10 python3; do
    if command -v "$cand" >/dev/null 2>&1 && cronpilot_python_ok "$cand"; then
      echo "$cand"
      return 0
    fi
  done
  echo "未找到 Python 3.10–3.11。请预置 python3.10 或 python3.11；旧环境保持原样。" >&2
  return 1
}

cronpilot_venv_dir() {
  local py="$1"
  local tag
  tag=$("$py" -c 'import sys; print(f"py{sys.version_info.major}{sys.version_info.minor}")')
  echo ".venv-${tag}"
}

# 若已有 .venv-py* 且 Python 可用，优先复用（避免重复建环境）
cronpilot_pick_existing_venv() {
  local d py
  for d in .venv-py311 .venv-py310; do
    py="$d/bin/python"
    if [ -x "$py" ] && cronpilot_python_ok "$py"; then
      echo "$d"
      return 0
    fi
  done
  return 1
}

# 输出两行：PY 路径、VENV 目录（自动匹配，一般无需 export PY）
cronpilot_resolve_runtime() {
  local py venv existing
  if [ -n "${CRONPILOT_PY_OVERRIDE:-${PY:-}}" ]; then
    py=$(cronpilot_pick_python) || return 1
    venv=$(cronpilot_venv_dir "$py") || return 1
  elif existing=$(cronpilot_pick_existing_venv); then
    py="$existing/bin/python"
    venv="$existing"
  else
    py=$(cronpilot_pick_python) || return 1
    venv=$(cronpilot_venv_dir "$py") || return 1
  fi
  printf '%s\n%s\n' "$py" "$venv"
}

cronpilot_ensure_venv() {
  local py venv resolved
  resolved=$(cronpilot_resolve_runtime) || return 1
  py=$(printf '%s\n' "$resolved" | sed -n '1p')
  venv=$(printf '%s\n' "$resolved" | sed -n '2p')
  if [ ! -d "$venv" ]; then
    "$py" -m venv "$venv" || return 1
    "$venv/bin/pip" install -q --upgrade 'pip<25' || return 1
    "$venv/bin/pip" install -q -r requirements-core.txt || return 1
  elif ! cronpilot_python_ok "$venv/bin/python"; then
    echo "现有 $venv 不是受支持的 Python 3.10/3.11；请保留旧环境并在新目录安装。" >&2
    return 1
  fi
  printf '%s\n%s\n' "$py" "$venv"
}

# 兼容 bash 3.2（macOS）：设置全局 CRONPILOT_PY / CRONPILOT_VENV
cronpilot_load_runtime() {
  local lines
  lines=$(cronpilot_ensure_venv) || return 1
  CRONPILOT_PY=$(printf '%s\n' "$lines" | sed -n '1p')
  CRONPILOT_VENV=$(printf '%s\n' "$lines" | sed -n '2p')
}
