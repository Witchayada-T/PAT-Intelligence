@echo off
cd /d "%~dp0"
set "PAT_PYTHON="
python -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=python"
if defined PAT_PYTHON goto ready
py -3 -c "import sys; assert sys.version_info >= (3,11)" >nul 2>&1
if not errorlevel 1 set "PAT_PYTHON=py -3"
if defined PAT_PYTHON goto ready
echo Windows Python 3.11+ was not found. Python inside Ubuntu is a separate runtime.
echo The app server has not started. Keep this message for diagnosis.
pause
exit /b 1
:ready
if not exist collector\__main__.py goto missing
if not exist config\sources.json goto missing
if exist pat-intelligence.exe goto backend_ready
if exist dist\pat-intelligence.exe goto backend_ready
if exist cmd\pat\main.go (
 echo PAT application source is present, but the Windows executable has not been built.
 echo From a source checkout run: go build -o dist/pat-intelligence.exe ./cmd/pat
 echo Or use the Windows application ZIP, which already contains the executable.
 pause
 exit /b 1
)
goto missing
:backend_ready
%PAT_PYTHON% setup_admin.py
if errorlevel 1 (
 echo Administrator setup failed. The server has not started. Read the error above.
 pause
 exit /b 1
)
rem Use the actual Python executable rather than a Windows Store alias.
%PAT_PYTHON% launch_pat.py
pause
exit /b
:missing
echo PAT application files are missing from this folder. Extract the complete current Windows app ZIP.
echo Expected: pat-intelligence.exe, collector, config, web and setup_admin.py.
echo A web folder alone cannot run the app.
pause
exit /b 1
