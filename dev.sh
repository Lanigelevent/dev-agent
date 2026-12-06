#!/usr/bin/env bash
# dev-agent 统一入口（D-182 M1-2）。零依赖：Git Bash + 项目 .venv。
# 用法：./dev.sh {setup|lint|test-fast|test-mid|test-full|gate|review-self|lockcheck|flaky|covlinux}
set -euo pipefail
cd "$(dirname "$0")"
PY="./.venv/Scripts/python.exe"

case "${1:-}" in
  setup)
    uv sync
    ;;
  lint)
    "$PY" -m ruff check .
    ;;
  test-fast)
    "$PY" -c "import json,sys,unittest;sys.path.insert(0,'tests');names=json.load(open('tests/smoke-manifest.json',encoding='utf-8'))['tests'];r=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromNames(names));raise SystemExit(0 if r.wasSuccessful() else 1)"
    ;;
  test-mid)
    "$PY" -m pytest tests/test_mcp_async.py tests/test_scripts_selfiter.py \
      tests/test_scripts_cigates_eval.py tests/test_approval.py \
      tests/test_director.py tests/test_repo_rules_inject.py \
      tests/test_code_task_rollback.py tests/test_records_consistency.py -q
    ;;
  test-full)
    "$PY" -m pytest tests -n 2 -q
    ;;
  gate)
    "$PY" skills/self-iteration/scripts/session-probe.py --root .
    "$PY" skills/self-iteration/scripts/doc-freshness.py --root .
    "$PY" skills/self-iteration/scripts/doc-structure.py --root .
    "$PY" skills/self-iteration/scripts/secret-scan.py --root .
    "$PY" skills/self-iteration/scripts/license-check.py --root .
    "$PY" scripts/flaky-registry.py check --root .
    ;;
  lockcheck)
    uv lock --check
    ;;
  flaky)
    "$PY" scripts/flaky-registry.py check --root .
    ;;
  covlinux)
    # 需 Docker；Linux 基线生成器（CI 无 Linux runner，暂不强制）
    MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd):/app" -w /app python:3.12-slim bash -lc \
      "apt-get update -qq >/dev/null 2>&1 && apt-get install -y -qq git >/dev/null 2>&1 && pip install -q --no-cache-dir --require-hashes -r requirements-lock.txt && python skills/self-iteration/scripts/coverage-gate.py measure --root . --out skills/self-iteration/coverage-baseline-linux.json --python python"
    ;;
  review-self)
    "$PY" skills/orchestrator/scripts/runner.py --repo . --range HEAD~1..HEAD \
      --request "self review of latest commit"
    ;;
  *)
    echo "usage: ./dev.sh {setup|lint|test-fast|test-mid|test-full|gate|review-self}" >&2
    exit 2
    ;;
esac