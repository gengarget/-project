@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"
set "PROJECT_DIR=%SCRIPT_DIR%\android-native"

if not defined JAVA_HOME if exist "%ProgramFiles%\Android\Android Studio\jbr" set "JAVA_HOME=%ProgramFiles%\Android\Android Studio\jbr"
if not defined ANDROID_SDK_ROOT if defined ANDROID_HOME set "ANDROID_SDK_ROOT=%ANDROID_HOME%"
if not defined ANDROID_SDK_ROOT if exist "%LOCALAPPDATA%\Android\Sdk" set "ANDROID_SDK_ROOT=%LOCALAPPDATA%\Android\Sdk"
if not defined ANDROID_SDK_ROOT if exist "D:\Android\sdk" set "ANDROID_SDK_ROOT=D:\Android\sdk"
if not defined ANDROID_HOME if defined ANDROID_SDK_ROOT set "ANDROID_HOME=%ANDROID_SDK_ROOT%"
if not defined GRADLE_USER_HOME set "GRADLE_USER_HOME=%USERPROFILE%\.gradle"

if not exist "%PROJECT_DIR%\gradlew.bat" (
    echo [Error] gradlew.bat not found in %PROJECT_DIR%
    exit /b 1
)

if not defined ANDROID_SDK_ROOT (
    echo [Error] Android SDK not found. Set ANDROID_SDK_ROOT or ANDROID_HOME first.
    exit /b 1
)

if not exist "%ANDROID_SDK_ROOT%\platform-tools\adb.exe" (
    echo [Error] Android SDK not found at %ANDROID_SDK_ROOT%
    exit /b 1
)

pushd "%PROJECT_DIR%"
call gradlew.bat assembleDebug
set "BUILD_CODE=%ERRORLEVEL%"
popd

if not "%BUILD_CODE%"=="0" (
    echo [Error] APK build failed.
    exit /b %BUILD_CODE%
)

echo.
echo APK created at:
echo %PROJECT_DIR%\app\build\outputs\apk\debug\app-debug.apk
endlocal
