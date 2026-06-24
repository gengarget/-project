@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0dist\\OptimalSamplesDesktop\\OptimalSamplesDesktop.exe" (
    start "" "%~dp0dist\\OptimalSamplesDesktop\\OptimalSamplesDesktop.exe"
    exit /b 0
)

where py >nul 2>nul
if "%ERRORLEVEL%"=="0" (
    start "" py -3 "%~dp0desktop_app.py"
    exit /b 0
)

where python >nul 2>nul
if "%ERRORLEVEL%"=="0" (
    start "" python "%~dp0desktop_app.py"
    exit /b 0
)

echo Python desktop launcher not found in PATH.
pause
