# Android Native Package Track

This folder contains the Android native packaging track for the project. The app
wraps the phone version of the solver inside a native `WebView`, so it can be
installed on Android devices like a normal app.

## Current State

- Android Studio, SDK, Gradle wrapper, and APK build chain are working
- The app loads `app/src/main/assets/index.html` inside a native `WebView`
- A custom launcher icon and native splash screen are included
- App name is localized for English and Simplified Chinese
- Debug and release APK outputs can be generated from the project root scripts

## Build Outputs

- Debug APK:
  - `app\build\outputs\apk\debug\app-debug.apk`
- Release APK:
  - `app\build\outputs\apk\release\app-release-unsigned.apk`

## Root Scripts

- `Build_Android_APK.bat`
  - builds the debug APK
- `Build_Android_Release.bat`
  - builds the unsigned release APK
- `Install_Android_APK.bat`
  - installs the debug APK onto a connected Android device with USB debugging
- `Sign_Android_Release.bat`
  - signs the release APK if you already have a keystore

## Main Files

- `app/src/main/java/com/optimalsamples/app/MainActivity.kt`
- `app/src/main/AndroidManifest.xml`
- `app/src/main/assets/index.html`
- `app/src/main/res/values/strings.xml`
- `app/src/main/res/values-zh-rCN/strings.xml`
- `app/src/main/res/values/themes.xml`
- `app/build.gradle.kts`

## Notes

- The current release artifact is unsigned by default, which is normal before
  applying your own keystore.
- The root helper scripts prefer existing `ANDROID_SDK_ROOT`, `ANDROID_HOME`,
  and `JAVA_HOME` environment variables and fall back to common local paths.
- For class submission or phone testing, the debug APK is usually enough.
- For distribution to others, sign the release APK with your own keystore.
