@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -X utf8 scripts\build_installer.py %*
) else (
    py -3 -X utf8 scripts\build_installer.py %*
)
set "build_result=%errorlevel%"
if "%~1"=="" pause
exit /b %build_result%
