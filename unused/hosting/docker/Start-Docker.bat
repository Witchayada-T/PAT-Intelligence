@echo off
cd /d "%~dp0"
docker compose -f compose.local.yaml up -d --build
if errorlevel 1 (
 echo Start failed. Make sure Docker Desktop is running.
 pause
 exit /b 1
)
start http://localhost:8080
pause
