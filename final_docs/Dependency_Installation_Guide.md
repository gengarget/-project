# Dependency and Installation Guide

## Running the Packaged Windows App

The Windows desktop executable is self-contained:

`01_Runnable_System/Windows-Desktop/OptimalSamplesDesktop.exe`

No Python installation is required for normal demonstration.

## Running the Android App

Install the APK on an Android phone:

`01_Runnable_System/Android-Mobile/OptimalSamples-Android.apk`

If Android blocks installation, enable installation from trusted local files in
the phone settings, then install again.

## Running the iPhone/Mobile HTML Version

Open this file in a mobile browser:

`01_Runnable_System/iPhone-Mobile/OptimalSamples-iPhone.html`

This version is provided as a portable mobile-friendly fallback.

## Running From Source

Recommended environment:

- Python 3.11 or newer
- `pip`
- SQLite support, included with Python

Install Python dependencies:

```powershell
pip install -r requirements.txt
```

Run the web/API version:

```powershell
python -m uvicorn app.main:app --reload
```

Run the desktop source version:

```powershell
python desktop_app.py
```

## Building the Windows Desktop Executable

The project includes PyInstaller build scripts:

```powershell
.\build_desktop_native_exe.ps1
```

The generated executable is placed under `dist`.

## Building the Android Project From Source

Building the Android project requires:

- Android Studio or Android SDK
- JDK compatible with the Android Gradle plugin
- Gradle wrapper included in `android-native`

Build from source:

```powershell
cd android-native
.\gradlew.bat assembleDebug
```

The packaged APK is already included, so Android Studio and JDK are only needed
if rebuilding from source.

## Third-Party and Free Software Used

- Python: source runtime and scripting
- FastAPI/Uvicorn: optional web/API runtime
- PyInstaller: Windows executable packaging
- SQLite: database/result storage
- Android Gradle tools: Android APK build

These tools are free/open-source or standard development tools. Runtime users
can use the packaged `.exe` or `.apk` without installing the source build tools.
