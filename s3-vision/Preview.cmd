@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0switch.ps1" -Mode Preview
if errorlevel 1 pause
