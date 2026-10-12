@echo off
cd /d "%~dp0"
python -m pip install --user -r requirements-import.txt
pause
