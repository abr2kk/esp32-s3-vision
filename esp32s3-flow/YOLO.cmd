@echo off
powershell.exe -NoProfile -File "%~dp0switch.ps1" -Mode YOLO
if errorlevel 1 (
  echo Switch failed.
  pause
  exit /b 1
)
echo YOLO selected. Please allow about 10 seconds for Wi-Fi to reconnect.
