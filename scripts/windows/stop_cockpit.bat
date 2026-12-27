@echo off
for /f "tokens=5" %%P in ('netstat -ano ^| findstr ":8765" ^| findstr "LISTENING"') do ( taskkill /PID %%P /T & echo Master Cockpit desligado. & exit /b 0 )
echo Master Cockpit nao esta em execucao.
