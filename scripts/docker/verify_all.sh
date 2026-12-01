#!/bin/bash
# 在 Docker 中验证 Ubuntu 完整安装及旧解释器拒绝（含 venv、SQLite、gunicorn）
# 用法: bash scripts/docker/verify_all.sh [ubuntu|legacy-rejection|all]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

export PATH="/Applications/Docker.app/Contents/Resources/bin:/usr/local/bin:/opt/homebrew/bin:${PATH:-}"

if ! command -v docker >/dev/null 2>&1; then
  echo "未找到 docker 命令，请先安装 Docker Desktop / docker-ce" >&2
  exit 1
fi

TARGET="${1:-all}"
FAIL=0

build_one() {
  local name="$1" dockerfile="$2" tag="$3"
  echo ""
  echo "========== Docker 验证: $name =========="
  if docker build -f "$dockerfile" -t "$tag-${GITHUB_RUN_ID:-$$}" . ; then
    echo "OK  $name"
  else
    echo "FAIL $name" >&2
    FAIL=$((FAIL+1))
  fi
}

case "$TARGET" in
  ubuntu)
    build_one "Ubuntu 22.04" scripts/docker/Dockerfile.ubuntu cronpilot-verify-ubuntu
    ;;
  legacy-rejection)
    bash scripts/check_python.sh
    source scripts/lib/python.sh
    selected_python=$(cronpilot_pick_python)
    "$selected_python" -m unittest tests.test_python_runtime_policy -v
    ;;
  centos8|centos7)
    echo "旧 CentOS/SCL/python39 安装正控已退役；须预置 Python 3.10/3.11。" >&2
    exit 1
    ;;
  all)
    build_one "Ubuntu 22.04 / Python 3.10" scripts/docker/Dockerfile.ubuntu cronpilot-verify-ubuntu
    bash "$0" legacy-rejection || FAIL=$((FAIL+1))
    ;;
  *)
    echo "用法: $0 [ubuntu|legacy-rejection|all]" >&2
    exit 1
    ;;
esac

echo ""
if [ "$FAIL" -eq 0 ]; then
  echo "全部 Docker 验证通过。"
else
  echo "$FAIL 个镜像构建/验证失败。" >&2
  exit 1
fi
