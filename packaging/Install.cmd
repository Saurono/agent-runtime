@echo off
setlocal
cd /d "%~dp0"
set "PY=%ProgramFiles%\Python313\python.exe"
if not exist "%PY%" (
 echo Python 3.13 missing from Program Files\Python313
 pause
 exit /b 1
)
"%PY%" -I -B setup120.py
set "result=%errorlevel%"
pause
exit /b %result%
