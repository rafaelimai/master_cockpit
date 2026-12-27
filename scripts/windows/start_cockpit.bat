@echo off
setlocal
set "ROOT_DIR=%~dp0..\.."
set "VENV_DIR=%COCKPIT_VENV%"
if "%VENV_DIR%"=="" set "VENV_DIR=%ROOT_DIR%\.venv"
if not exist "%VENV_DIR%\Scripts\python.exe" ( echo Ambiente virtual nao encontrado: %VENV_DIR% & exit /b 1 )
start "Master Cockpit" /b "%VENV_DIR%\Scripts\python.exe" -m uvicorn master_cockpit.api.app:app --app-dir "%ROOT_DIR%\src" --host 127.0.0.1 --port 8765
echo Master Cockpit iniciado em http://127.0.0.1:8765
endlocal
