@echo off
setlocal
cd /d "%~dp0" || exit /b 1
".venv\Scripts\python.exe" "panorama-studio\scripts\aufnahme_dialog.py"
if errorlevel 1 pause
