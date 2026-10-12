@echo off
cd /d "%~dp0"
set "PAT_PYTHON="
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=python"
if defined PAT_PYTHON goto ready
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=py -3"
if not defined PAT_PYTHON exit /b 11
:ready
if not exist pat-intelligence.exe exit /b 12
if not exist collector\__main__.py exit /b 12
%PAT_PYTHON% setup_admin.py --check >nul 2>&1
if errorlevel 2 exit /b 13
%PAT_PYTHON% launch_pat.py
exit /b %errorlevel%
