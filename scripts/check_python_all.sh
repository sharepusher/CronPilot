#!/bin/bash
# 检查 Python 3.10–3.11（RHEL须预置合格解释器）
set -e
cd "$(dirname "$0")/.."
# shellcheck source=lib/python.sh
source "$(dirname "$0")/lib/python.sh"
# shellcheck source=os_detect.sh
source "$(dirname "$0")/os_detect.sh"

echo "探测: 显式Python → python3.11 → python3.10 → python3"
echo "---"
for cand in python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    if cronpilot_python_ok "$cand"; then
      echo "OK   $cand  $($cand --version 2>&1)"
    else
      echo "SKIP $cand  $($cand --version 2>&1)"
    fi
  else
    echo "MISS $cand"
  fi
done
if cronpilot_is_rhel_family; then
  echo "提示: RHEL/CentOS须预置Python3.10/3.11；旧SCL环境保持原样"
fi
echo "---"
PY=$(cronpilot_pick_python)
echo "将选用: $PY → $(cronpilot_venv_dir "$PY")"
