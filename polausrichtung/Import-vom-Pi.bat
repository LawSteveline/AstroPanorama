@echo off
setlocal
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "ZEIT=%%t"
set "ZIEL=%~dp0..\data\pi-import-%ZEIT%"
set "SCHLUESSEL=%USERPROFILE%\.ssh\id_ed25519"
set "PI_USER=pi"
if exist "%~dp0..\privat\pi.cmd" call "%~dp0..\privat\pi.cmd"
if exist "%ZIEL%" (
  echo Der Zielordner existiert bereits. Bitte erneut starten.
  pause
  exit /b 1
)
if not exist "%SCHLUESSEL%" (
  echo Der SSH-Schluessel wurde nicht gefunden: %SCHLUESSEL%
  pause
  exit /b 1
)
mkdir "%ZIEL%"
if errorlevel 1 (
  echo Der Zielordner konnte nicht erstellt werden.
  pause
  exit /b 1
)
echo Aufnahmegruppen werden kopiert. Bitte keine Aufnahme gleichzeitig starten.
scp -r -i "%SCHLUESSEL%" -o BatchMode=yes -o ConnectTimeout=8 %PI_USER%@startracker.local:startracker/kalibrierungen "%ZIEL%"
if errorlevel 1 (
  echo Kopieren fehlgeschlagen. Der Zielordner kann unvollstaendige Dateien enthalten: %ZIEL%
  pause
  exit /b 1
)
echo Fertig. Die Aufnahmegruppen liegen in: %ZIEL%\kalibrierungen
pause
