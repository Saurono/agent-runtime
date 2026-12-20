@echo off
setlocal
chcp 65001 >nul
set "PY=%ProgramFiles%\Python313\python.exe"
"%PY%" -I -B -X utf8 "%~dp0AgentRuntime-1.2.0.pyz" board serve --demo --port 8766
set "rc=%errorlevel%"
pause
exit /b %rc%
