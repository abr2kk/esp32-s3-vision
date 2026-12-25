@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0switch.ps1" -Mode YOLO
if errorlevel 1 pause
