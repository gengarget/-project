@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
if not defined ANDROID_SDK_ROOT if defined ANDROID_HOME set "ANDROID_SDK_ROOT=%ANDROID_HOME%"
if not defined ANDROID_SDK_ROOT if exist "%LOCALAPPDATA%\Android\Sdk" set "ANDROID_SDK_ROOT=%LOCALAPPDATA%\Android\Sdk"
if not defined ANDROID_SDK_ROOT if exist "D:\Android\sdk" set "ANDROID_SDK_ROOT=D:\Android\sdk"

set "UNSIGNED_APK=%SCRIPT_DIR%\android-native\app\build\outputs\apk\release\app-release-unsigned.apk"
set "SIGNED_APK=%SCRIPT_DIR%\android-native\app\build\outputs\apk\release\app-release-signed.apk"
set "APKSIGNER="

if defined ANDROID_SDK_ROOT if exist "%ANDROID_SDK_ROOT%\build-tools\34.0.0\apksigner.bat" set "APKSIGNER=%ANDROID_SDK_ROOT%\build-tools\34.0.0\apksigner.bat"

if defined ANDROID_SDK_ROOT if not defined APKSIGNER (
    for /f "delims=" %%I in ('dir /b /ad /o-n "%ANDROID_SDK_ROOT%\build-tools" 2^>nul') do (
        if not defined APKSIGNER if exist "%ANDROID_SDK_ROOT%\build-tools\%%I\apksigner.bat" set "APKSIGNER=%ANDROID_SDK_ROOT%\build-tools\%%I\apksigner.bat"
    )
)

if not defined APKSIGNER (
    echo [Error] apksigner not found. Set ANDROID_SDK_ROOT or ANDROID_HOME first.
    exit /b 1
)

if not exist "%APKSIGNER%" (
    echo [Error] apksigner not found at %APKSIGNER%
    exit /b 1
)

if not exist "%UNSIGNED_APK%" (
    echo [Error] Unsigned release APK not found.
    echo Run Build_Android_Release.bat first.
    exit /b 1
)

set /p KS_PATH=Enter keystore path: 
if not exist "%KS_PATH%" (
    echo [Error] Keystore file not found.
    exit /b 1
)

set /p KS_ALIAS=Enter key alias: 
set /p KS_PASS=Enter keystore password: 
set /p KEY_PASS=Enter key password (press Enter to reuse keystore password): 

if "%KEY_PASS%"=="" set "KEY_PASS=%KS_PASS%"

call "%APKSIGNER%" sign ^
  --ks "%KS_PATH%" ^
  --ks-key-alias "%KS_ALIAS%" ^
  --ks-pass pass:%KS_PASS% ^
  --key-pass pass:%KEY_PASS% ^
  --out "%SIGNED_APK%" ^
  "%UNSIGNED_APK%"

if errorlevel 1 (
    echo [Error] APK signing failed.
    exit /b 1
)

call "%APKSIGNER%" verify "%SIGNED_APK%"
if errorlevel 1 (
    echo [Error] APK verification failed.
    exit /b 1
)

echo.
echo Signed APK created at:
echo %SIGNED_APK%
endlocal
