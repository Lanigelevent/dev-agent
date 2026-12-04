#!/usr/bin/env sh
# run-mcp.sh — 跨平台 MCP 启动包装（A-09，Linux/macOS）
# 用法: sh scripts/run-mcp.sh
# 退出码: 透传 review_mcp.py
set -e
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "python3/python not found" >&2
  exit 2
fi
exec "$PY" "$ROOT/mcp/review_mcp.py" "$@"
