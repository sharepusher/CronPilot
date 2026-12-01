#!/bin/bash
# 将 stop/restart/status 合入 root 属主的 cronpilot.sh / start_local.sh（需 sudo）
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ "$(id -u)" -ne 0 ]; then
  echo "请使用 sudo 运行: sudo bash scripts/apply_restart_scripts.sh" >&2
  exit 1
fi

TARGET_USER="${SUDO_USER:-$USER}"
chown "$TARGET_USER" "$ROOT/scripts/process.sh" \
  "$ROOT/scripts/stop_local.sh" \
  "$ROOT/scripts/stop_production.sh" \
  "$ROOT/scripts/restart_local.sh" \
  "$ROOT/scripts/restart_production.sh" \
  "$ROOT/scripts/status.sh" \
  "$ROOT/scripts/start_local_full.sh" \
  "$ROOT/scripts/cronpilot_dev.sh" \
  "$ROOT/scripts/ensure_business_tables.sh" \
  "$ROOT/scripts/ensure_business_tables.py" \
  "$ROOT/scripts/ensure_sqlite_tables.sh" \
  "$ROOT/scripts/ensure_sqlite_tables.py" 2>/dev/null || true
chmod +x "$ROOT/scripts/process.sh" \
  "$ROOT/scripts/stop_local.sh" \
  "$ROOT/scripts/stop_production.sh" \
  "$ROOT/scripts/restart_local.sh" \
  "$ROOT/scripts/restart_production.sh" \
  "$ROOT/scripts/status.sh" \
  "$ROOT/scripts/start_local_full.sh" \
  "$ROOT/scripts/cronpilot_dev.sh" \
  "$ROOT/scripts/ensure_business_tables.sh" \
  "$ROOT/scripts/ensure_sqlite_tables.sh" 2>/dev/null || true

cp -a "$ROOT/scripts/cronpilot.sh" "$ROOT/scripts/cronpilot.sh.bak.$(date +%Y%m%d)" 2>/dev/null || true
cp -a "$ROOT/scripts/start_local.sh" "$ROOT/scripts/start_local.sh.bak.$(date +%Y%m%d)" 2>/dev/null || true

cat >"$ROOT/scripts/cronpilot.sh" <<'EOF'
#!/bin/bash
# CronPilot 统一入口：自动匹配 Python 3.10–3.11，无需手动指定 PY
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
# shellcheck source=lib/python.sh
source "$(dirname "$0")/lib/python.sh"

usage() {
  cat <<'USAGE'
用法: bash scripts/cronpilot.sh <命令>

命令（均自动选择 Python 3.10–3.11，无需 export PY）:
  start [--daemon|-d]   启动本地开发服务 (127.0.0.1:5001)
  stop                  停止本地开发服务
  restart [--daemon|-d] 先停后启（解决端口占用）
  status                查看本地 / 生产端口占用
  install               创建/更新虚拟环境并安装核心依赖
  test                  运行 P0 单元测试
  check                 列出本机可用 Python 版本
  python                打印将使用的 Python 与 venv 路径
  exec <args...>        用项目 venv 执行命令

生产 Gunicorn (:5860):
  bash scripts/run_production.sh
  bash scripts/stop_production.sh
  bash scripts/restart_production.sh

仅当自动检测不符合预期时，可临时覆盖: PY=python3.11 bash scripts/cronpilot.sh start
USAGE
}

cmd="${1:-}"
shift || true

case "$cmd" in
  start)
    exec bash "$ROOT/scripts/start_local_full.sh" "$@"
    ;;
  stop)
    exec bash "$ROOT/scripts/stop_local.sh"
    ;;
  restart)
    exec bash "$ROOT/scripts/restart_local.sh" "$@"
    ;;
  status)
    exec bash "$ROOT/scripts/status.sh"
    ;;
  install)
    exec bash "$ROOT/scripts/install_core_deps.sh"
    ;;
  test)
    cronpilot_load_runtime
    export FLASK_CONFIG=development
    cp -n conf.ini.example conf.ini 2>/dev/null || true
    "$CRONPILOT_VENV/bin/python" -m unittest tests.test_p0_phase_a tests.test_cronpilot_sign -v
    ;;
  check)
    exec bash "$ROOT/scripts/check_python.sh"
    ;;
  python)
    cronpilot_load_runtime
    echo "Python: $CRONPILOT_PY ($("$CRONPILOT_PY" --version 2>&1))"
    echo "Venv:   $CRONPILOT_VENV"
    ;;
  exec)
    if [ $# -eq 0 ]; then
      echo "cronpilot.sh exec: 缺少命令" >&2
      exit 1
    fi
    cronpilot_load_runtime
    exec "$CRONPILOT_VENV/bin/python" "$@"
    ;;
  -h|--help|help|'')
    usage
    ;;
  *)
    echo "未知命令: $cmd" >&2
    usage
    exit 1
    ;;
esac
EOF

cat >"$ROOT/scripts/start_local.sh" <<'EOF'
#!/bin/bash
# 兼容入口 → start_local_full.sh
exec bash "$(dirname "$0")/start_local_full.sh" "$@"
EOF

chmod +x "$ROOT/scripts/cronpilot.sh" "$ROOT/scripts/start_local.sh"
chown "$TARGET_USER" "$ROOT/scripts/cronpilot.sh" "$ROOT/scripts/start_local.sh"

echo "OK: cronpilot.sh / start_local.sh 已更新（含 stop / restart / status）"
echo "试用: bash scripts/cronpilot.sh restart"
