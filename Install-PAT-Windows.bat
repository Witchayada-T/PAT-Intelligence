@echo off
cd /d "%~dp0"
set "PAT_PYTHON="
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=python"
if defined PAT_PYTHON goto ready
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=py -3"
if defined PAT_PYTHON goto ready
echo Windows Python 3.11+ was not found. Install it with Add Python to PATH enabled.
pause
exit /b 1
:ready
%PAT_PYTHON% install_windows.py %*
if errorlevel 1 (
 echo Installation did not complete. Read the error above; existing PAT data was not deleted.
 pause
 exit /b 1
)
echo.
echo PAT Intelligence is ready in C:\PAT.
echo Open C:\PAT and double-click pat-intelligence.exe.
pause
