# Optimal Samples Selection System - Final Submission

This package contains the runnable system, source code, database/result files,
user manual, project report, and supporting documents for the Optimal Samples
Selection System project.

## Quick Start

1. Open `01_Runnable_System/Windows-Desktop/OptimalSamplesDesktop.exe`.
2. Choose parameters such as `m`, `n`, `k`, `j`, and `s`.
3. Click `Randomly Select n Numbers` if no sample pool is entered manually.
4. Click `Solve and Save`.
5. Check the result summary, group list, validation status, and saved-run list.
6. Use `Open Export Folder` to view saved `.db` result files.

The Windows executable is the easiest version to demonstrate. It does not
require installing Python.

## Folder Guide

- `01_Runnable_System`: runnable Windows, Android, and mobile HTML versions.
- `02_Source_Code`: full project source code and a zipped source archive.
- `03_Dependencies`: dependency and installation notes for running from source.
- `04_Database_and_Result_Files`: SQLite database and generated result files.
- `05_User_Manual`: formal user manual.
- `06_Project_Report`: formal project report.
- `07_Presentation`: presentation-related files if available.
- `08_Extra_Docs`: supporting notes and checklists.

## Parameter Range Used by the System

- `45 <= m <= 54`
- `7 <= n <= 25`
- `4 <= k <= 7`
- `3 <= s <= 7`
- `s <= j <= k <= n <= m`

## Notes

The system saves results using names similar to:

`m-n-k-j-s-run-result.db`

For example, `45-8-6-5-5-1-12.db` means:

- `m = 45`
- `n = 8`
- `k = 6`
- `j = 5`
- `s = 5`
- first run
- 12 result groups
