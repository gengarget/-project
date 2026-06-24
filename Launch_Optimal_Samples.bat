@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0dist\\OptimalSamplesLauncher\\OptimalSamplesLauncher.exe" (
    start "" "%~dp0dist\\OptimalSamplesLauncher\\OptimalSamplesLauncher.exe"
    exit /b 0
)

where py >nul 2>nul
if "%ERRORLEVEL%"=="0" (
    start "" py -3 "%~dp0launch_app.py"
    exit /b 0
)

where python >nul 2>nul
if "%ERRORLEVEL%"=="0" (
    start "" python "%~dp0launch_app.py"
    exit /b 0
)

echo Python launcher not found in PATH.
echo Please install Python 3 and try again.
pause
