# Optimal Samples Selection System

This project implements a course project system for selecting near-optimal
groups of samples under configurable coverage constraints.

## Features

- FastAPI web application with a mobile-friendly UI
- Installable PWA support for phone demos
- Random or manual selection of `n` numbers from `1..m`
- Pure Python solver with:
  - multi-profile solving (`FAST`, `BALANCED`, `STRONG`)
  - multi-start greedy construction
  - redundancy pruning
  - pair-repair improvement
  - bounded exact search for small instances
  - heuristic sampling for large instances
- Side-by-side profile comparison for quality and runtime demos
- SQLite persistence for run history
- Per-run export database files named in the required style
- Regression tests built from the PDF examples

## Project Layout

- `app/`: FastAPI backend, solver, data models, and persistence layer
- `templates/`: HTML template for the web UI
- `static/`: frontend styles, scripts, manifest, and icon assets
- `tests/`: regression tests based on the project examples
- `docs/`: report and user manual source files
- `scripts/`: helper scripts such as seeded reference data generation
- `android-native/`: native Android wrapper project

## Requirements

- Python 3.12 or newer
- `pip`
- Optional: `PyInstaller` for desktop packaging
- Optional: Android Studio / Android SDK for Android packaging

## Quick Start

Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

Run the web app:

```powershell
python -m uvicorn app.main:app --reload
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000).

You can also start it with:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_app.ps1
```

Or double-click:

- `Launch_Optimal_Samples.bat`

That launcher will use the packaged `.exe` if it exists, otherwise it will fall
back to a local Python interpreter.

## Native Desktop App

Run the desktop app directly:

```powershell
python .\desktop_app.py
```

Or double-click:

- `Launch_Optimal_Samples_Desktop.bat`

## Build Desktop Packages

Create the launcher bundle:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

Create the native desktop bundle:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_desktop_native_exe.ps1
```

Build outputs are generated under `dist/`.

## Android Native Track

The Android wrapper project lives in `android-native/` and loads the phone UI
inside a native `WebView`.

Available helper scripts from the repository root:

- `Build_Android_APK.bat`
- `Build_Android_Release.bat`
- `Install_Android_APK.bat`
- `Sign_Android_Release.bat`

Expected Android build outputs:

- Debug APK: `android-native/app/build/outputs/apk/debug/app-debug.apk`
- Release APK: `android-native/app/build/outputs/apk/release/app-release-unsigned.apk`

## Tests

Run the test suite with:

```powershell
python -m pytest
```

## Notes

- `data/` stores runtime SQLite data and export files; it is created and updated
  automatically by the application.
- Generated delivery folders, packaged binaries, and archives are intentionally
  excluded from version control.
- Small and medium cases attempt a stronger search for near-optimal results.
- Large cases automatically fall back to heuristic candidate sampling so the app
  remains usable during demos.
