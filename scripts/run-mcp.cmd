@echo off
rem run-mcp.cmd — 跨平台 MCP 启动包装（A-09，Windows）
rem 用法: scripts\run-mcp.cmd
rem 退出码: 透传 review_mcp.py
setlocal
set "ROOT=%~dp0.."
where py >nul 2>nul
if %ERRORLEVEL%==0 (
  py -3 "%ROOT%\mcp\review_mcp.py" %*
  exit /b %ERRORLEVEL%
)
where python >nul 2>nul
if %ERRORLEVEL%==0 (
  python "%ROOT%\mcp\review_mcp.py" %*
  exit /b %ERRORLEVEL%
)
echo python/py not found >&2
exit /b 2
