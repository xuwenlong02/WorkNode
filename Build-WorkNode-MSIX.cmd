@echo off
setlocal
call "%~dp0Build-WorkNode.cmd" --format msix %*
set "build_result=%errorlevel%"
if "%~1"=="" pause
exit /b %build_result%
