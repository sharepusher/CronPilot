#!/bin/bash
# CronPilot — RHEL/Rocky/Alma 安装（须预置 Python 3.10/3.11）
# 用法: sudo bash scripts/install_centos.sh [--production] [--sqlite]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PRODUCTION=0
USE_SQLITE=0
APP_USER="${SUDO_USER:-$USER}"
INSTALL_LABEL="CentOS/RHEL"
EXTRA_PATH=""

# shellcheck source=install_common.sh
source "$(dirname "$0")/install_common.sh"
# shellcheck source=os_detect.sh
source "$(dirname "$0")/os_detect.sh"

for arg in "$@"; do
  case "$arg" in
    --production) PRODUCTION=1 ;;
    --sqlite) USE_SQLITE=1 ;;
    -h|--help)
      echo "用法: sudo bash scripts/install_centos.sh [--production] [--sqlite]"
      echo "  须先预置 Python 3.10/3.11；不再安装 SCL/python39"
      echo "  --production  安装 requirements.txt（Gunicorn+gevent）"
      echo "  --sqlite      conf.ini 使用 SQLite（试用）"
      exit 0
      ;;
  esac
done

if [ "$(id -u)" -ne 0 ]; then
  echo "请使用 root: sudo bash scripts/install_centos.sh" >&2
  exit 1
fi

if ! cronpilot_is_rhel_family; then
  echo "警告: 未检测到 RHEL/CentOS 系，仍尝试 yum/dnf…" >&2
fi

# Fail before package/config/venv changes when the runtime prerequisite is absent.
source "$ROOT/scripts/lib/python.sh"
if ! selected_python=$(cronpilot_pick_python); then
  echo "RHEL/CentOS 自动安装要求预置 Python 3.10/3.11；旧 SCL/python39 保持原样。" >&2
  exit 1
fi
export CRONPILOT_PY_OVERRIDE="$(command -v "$selected_python")"
if ! "$CRONPILOT_PY_OVERRIDE" -m venv --help >/dev/null 2>&1; then
  echo "请为选定 Python 安装 venv 支持后重试。" >&2
  exit 1
fi
if command -v dnf >/dev/null 2>&1; then
  dnf install -y git gcc make libffi-devel openssl-devel libev-devel
else
  yum install -y git gcc make libffi-devel openssl-devel libev-devel
fi
INSTALL_LABEL="$(cronpilot_os_id) $(cronpilot_os_version) / Python 3.10–3.11"

cronpilot_install_app_python "$EXTRA_PATH"
cronpilot_install_conf_and_data

OS_HINT="Python 3.10/3.11 由维护者预置；旧环境保留用于回退。"
cronpilot_install_print_footer "$OS_HINT"
