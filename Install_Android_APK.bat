@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
if not defined ANDROID_SDK_ROOT if defined ANDROID_HOME set "ANDROID_SDK_ROOT=%ANDROID_HOME%"
if not defined ANDROID_SDK_ROOT if exist "%LOCALAPPDATA%\Android\Sdk" set "ANDROID_SDK_ROOT=%LOCALAPPDATA%\Android\Sdk"
if not defined ANDROID_SDK_ROOT if exist "D:\Android\sdk" set "ANDROID_SDK_ROOT=D:\Android\sdk"
set "ADB_EXE=%ANDROID_SDK_ROOT%\platform-tools\adb.exe"
set "APK_PATH=%SCRIPT_DIR%\android-native\app\build\outputs\apk\debug\app-debug.apk"

if not defined ANDROID_SDK_ROOT (
    echo [Error] Android SDK not found. Set ANDROID_SDK_ROOT or ANDROID_HOME first.
    exit /b 1
)

if not exist "%ADB_EXE%" (
    echo [Error] adb not found at %ADB_EXE%
    exit /b 1
)

if not exist "%APK_PATH%" (
    echo [Error] APK not found. Run Build_Android_APK.bat first.
    exit /b 1
)

echo Checking connected devices...
"%ADB_EXE%" devices

echo.
echo Installing APK...
"%ADB_EXE%" install -r "%APK_PATH%"
set "INSTALL_CODE=%ERRORLEVEL%"

if not "%INSTALL_CODE%"=="0" (
    echo [Error] APK install failed.
    exit /b %INSTALL_CODE%
)

echo.
echo Installation completed.
endlocal
