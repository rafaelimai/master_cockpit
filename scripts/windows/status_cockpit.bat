@echo off
curl --silent --fail http://127.0.0.1:8765/health
if errorlevel 1 ( echo Readiness: indisponivel & exit /b 1 )
echo Readiness: OK
