# -*- coding: utf-8 -*-
"""dev-agent 统一 CLI（editable 安装；委托 dev.sh 与 MCP 服务器）。

用法：
    dev-agent --help
    dev-agent lint | test-fast | test-mid | test-full | gate | review-self
    dev-agent mcp          # 启动 MCP stdio 服务器
    dev-agent doctor       # 打印仓库根/解释器/关键路径

退出码：透传被委托命令；2 = 用法或环境错误。
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path


def _root() -> Path:
    env = os.environ.get("DEV_AGENT_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    cand = Path(__file__).resolve().parents[1]
    if (cand / "skills").is_dir() and (cand / "dev.sh").is_file():
        return cand
    raise SystemExit("dev-agent: 找不到仓库根；请用 editable 安装或设置 "
                     "DEV_AGENT_ROOT")


def _py(root: Path) -> str:
    exe = root / ".venv" / ("Scripts/python.exe" if os.name == "nt"
                            else "bin/python")
    return str(exe) if exe.is_file() else sys.executable


def _run(argv, root: Path) -> int:
    return subprocess.run(argv, cwd=str(root), shell=False).returncode


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="dev-agent")
    parser.add_argument("command", nargs="?", default="help",
                        choices=["help", "lint", "test-fast", "test-mid",
                                 "test-full", "gate", "review-self", "mcp",
                                 "doctor"])
    ns = parser.parse_args(argv)
    root = _root()
    if ns.command == "help":
        parser.print_help()
        return 0
    if ns.command == "doctor":
        print("root=%s" % root)
        print("python=%s" % _py(root))
        print("mcp=%s" % (root / "mcp" / "review_mcp.py"))
        return 0
    if ns.command == "mcp":
        return _run([_py(root), str(root / "mcp" / "review_mcp.py")], root)
    return _run(["bash", str(root / "dev.sh"), ns.command], root)


if __name__ == "__main__":
    sys.exit(main())