@echo off
cd /d "%~dp0"
set "PAT_PYTHON="
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=python"
if defined PAT_PYTHON goto ready
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=py -3"
if defined PAT_PYTHON goto ready
echo Windows Python 3.11+ was not found. Ubuntu Python does not automatically provide Windows Python.
pause
exit /b 1
:ready
%PAT_PYTHON% -X utf8 check_collector.py
pause
