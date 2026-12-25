@echo off
powershell.exe -NoProfile -File "%~dp0switch.ps1" -Mode Preview
if errorlevel 1 (
  echo Switch failed.
  pause
  exit /b 1
)
echo Camera preview selected. Please allow about 10 seconds for Wi-Fi to reconnect.
