@echo off
setlocal
chcp 65001 >nul
set "PY=%ProgramFiles%\Python313\python.exe"
if "%~1"=="" (echo Drag a plan.json file here & pause & exit /b 2)
"%PY%" -I -B -X utf8 "%~dp0AgentRuntime-1.2.0.pyz" board add "%~1"
set "rc=%errorlevel%"
pause
exit /b %rc%
