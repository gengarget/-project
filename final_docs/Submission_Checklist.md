# Submission Checklist

## Required Items

| Requirement | Status | Location |
| --- | --- | --- |
| Runnable developed system | Included | `01_Runnable_System` |
| Windows desktop executable | Included | `01_Runnable_System/Windows-Desktop/OptimalSamplesDesktop.exe` |
| Android APK | Included | `01_Runnable_System/Android-Mobile/OptimalSamples-Android.apk` |
| iPhone/mobile HTML version | Included | `01_Runnable_System/iPhone-Mobile/OptimalSamples-iPhone.html` |
| Front-end source code | Included | `02_Source_Code/Project_Source/static`, `templates`, `phone_standalone.html`, Android assets |
| Back-end source code | Included | `02_Source_Code/Project_Source/app/main.py` |
| Algorithm source code | Included | `02_Source_Code/Project_Source/app/solver.py`, `coverage.py`, `verifier.py` |
| Database connection/storage code | Included | `02_Source_Code/Project_Source/app/database.py`, `paths.py` |
| Configuration/build files | Included | `requirements.txt`, `.spec`, Android Gradle files, build scripts |
| Required software/dependencies | Included | `03_Dependencies/Dependency_Installation_Guide.md` |
| Database files | Included | `04_Database_and_Result_Files` |
| k=6 result files | Included | `04_Database_and_Result_Files/Windows-Desktop-Runs` and `Sample-Results/runs` |
| User manual | Included | `05_User_Manual/User_Manual.docx` |
| Project report | Included | `06_Project_Report/Project_Report.docx` |
| README | Included | `README.md` and `00_README/README.md` |

## Recommended Extra Items

| Item | Status | Notes |
| --- | --- | --- |
| PPT presentation | Not found in project folder | No `.ppt` or `.pptx` file was found under `D:\人工智能project` during packaging. If the team already has a PPT, copy it into `07_Presentation`. |
| Presentation script/outline | Included | `07_Presentation` |

## Packaging Notes

Old sample result files whose names started with `9-...` were excluded from the
clean final package because the final project parameter range uses `45 <= m <= 54`.
