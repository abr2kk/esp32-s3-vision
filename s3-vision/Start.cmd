@echo off
if exist "%~dp0dist\S3VisionP6_4\S3VisionP6_4.exe" (
    start "" "%~dp0dist\S3VisionP6_4\S3VisionP6_4.exe" --preview
    exit /b
)
if exist "%~dp0dist\S3VisionP6_3\S3VisionP6_3.exe" (
    start "" "%~dp0dist\S3VisionP6_3\S3VisionP6_3.exe" --preview
    exit /b
)
if exist "%~dp0dist\S3VisionP6_2\S3VisionP6_2.exe" (
    start "" "%~dp0dist\S3VisionP6_2\S3VisionP6_2.exe" --preview
    exit /b
)
if exist "%~dp0dist\S3VisionP6_1\S3VisionP6_1.exe" (
    start "" "%~dp0dist\S3VisionP6_1\S3VisionP6_1.exe" --preview
    exit /b
)
if exist "%~dp0dist\S3VisionP6Plus\S3VisionP6Plus.exe" (
    start "" "%~dp0dist\S3VisionP6Plus\S3VisionP6Plus.exe" --preview
    exit /b
)
if exist "%~dp0dist\S3VisionP6\S3VisionP6.exe" (
    start "" "%~dp0dist\S3VisionP6\S3VisionP6.exe" --preview
    exit /b
)
start "" "%~dp0dist\S3VisionP1\S3VisionP1.exe" --preview
