# User Manual

## System Title

An Optimal Samples Selection System

## 1. System Overview

This system helps users select groups of samples under configurable coverage
constraints. It supports:

- entering parameters `m`, `n`, `k`, `j`, and `s`
- randomly selecting `n` numbers from `1..m`
- manually entering `n` numbers
- solving the sample-group selection problem under multiple coverage modes
- choosing different solver profiles for speed versus result quality
- comparing solver profiles side by side
- saving runs into SQLite databases
- viewing, deleting, and exporting saved runs
- using the system on desktop or mobile browsers
- installing the system as a browser app on supported phones

## 2. Software Requirements

- Windows 10 or later
- Python 3.13
- Installed packages:
  - `fastapi`
  - `uvicorn`
  - `pydantic`

## 3. Project Folder

The system is stored in:

`D:\人工智能project`

Important files:

- `app/main.py`: backend entrypoint
- `app/solver.py`: solving logic
- `app/database.py`: database storage
- `templates/index.html`: user interface
- `static/app.js`: frontend interaction
- `data/optimal_samples.db`: main database
- `data/runs/*.db`: exported per-run result databases

## 4. How to Start the System

Open PowerShell and run:

```powershell
& 'C:\Users\kyle\AppData\Local\Programs\Python\Python313\python.exe' -m uvicorn app.main:app --reload --app-dir 'D:\人工智能project'
```

After the server starts, open:

- `http://127.0.0.1:8000`

To access the same interface from a phone connected to the same local network,
run the server with a public host:

```powershell
& 'C:\Users\kyle\AppData\Local\Programs\Python\Python313\python.exe' -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir 'D:\人工智能project'
```

Then open `http://<your-computer-ip>:8000` on the phone browser.

## 5. Parameter Meanings

- `m`: the maximum available sample label, using integer values from `1..m`
- `n`: the number of selected samples used in the current run
- `k`: the size of each result group
- `j`: the size of the intermediate subsets checked by the coverage rule
- `s`: the size of the subsets that must be covered

Rules:

- PDF baseline ranges: `45 <= m <= 54`, `7 <= n <= 25`, `4 <= k <= 7`, `3 <= s <= 7`
- `n <= m`
- `s <= j <= k <= n`
- all selected numbers must be unique integers in `1..m`

## 6. Coverage Modes

The system supports three coverage modes so that different interpretations from
the project sheet can be demonstrated.

### `ONE`

Each `j`-subset must have at least one covered `s`-subset.

### `AT_LEAST_T`

Each `j`-subset must receive at least `T` distinct covered `s`-subsets.  
Repeated hits on the same `s`-subset are not counted multiple times.  
When this mode is selected, the user must enter a quota value, and `T` must not exceed `C(j, s)`.

### `ALL`

All `s`-subsets inside each `j`-subset must be covered.

## 7. Solver Profiles

### `FAST`

Designed for quick demonstrations and broader parameter exploration.

### `BALANCED`

The default profile. It aims for a practical tradeoff between speed and quality.

### `STRONG`

Uses more restarts and stronger improvement steps to push toward better
near-optimal results.

## 8. How to Use the System

### Option A: Random Selection

1. Enter `m` and `n`.
2. Click `Randomly Select n Numbers`.
3. The system fills the selected numbers box automatically.

### Option B: Manual Selection

1. Enter `m`, `n`, `k`, `j`, `s`, and the coverage mode.
2. Type exactly `n` unique integers in the selected numbers box.
3. Use commas or spaces between numbers.

### Solve

1. Click `Solve and Save`.
2. The system computes result groups.
3. The system displays:
   - result count
   - solver profile
   - strategy used
   - estimated lower bound
   - runtime in milliseconds
   - repair improvements and restart count
   - whether exact search was attempted
   - whether candidate sampling was used
4. The run is saved automatically in the database.

### Compare Profiles

1. Set one parameter combination and one selected number set.
2. Click `Compare Profiles`.
3. The system runs `FAST`, `BALANCED`, and `STRONG`.
4. The comparison cards show which profile gives the best result count and speed.

## 9. Saved Runs

Each run appears in the `Saved Runs` panel.

Available actions:

- `View`: show a saved run on screen
- `Export DB`: download the per-run database file
- `Delete`: remove the run from the main database and delete the exported file

## 10. Mobile App Installation

On supported browsers, click `Install App` to install the system like a mobile
app. This is useful for classroom demonstrations on a phone.

## 11. Result Database Files

The system exports each run as a separate SQLite database file using the project
style:

`m-n-k-j-s-x-y.db`

Where:

- `x` is the run index for the same parameter set
- `y` is the number of result groups found

Example:

`45-9-6-4-4-1-12.db`

## 12. Notes for Demonstration

- Small cases may use stronger exact-search refinement.
- Large cases may use candidate sampling to keep runtime practical.
- The interface is responsive and can be demonstrated on a phone browser.
- The `FAST`, `BALANCED`, and `STRONG` comparison view helps demonstrate both
  running time and solution quality.
- The PWA install flow makes the system feel closer to a mobile app.
- The PDF example cases are covered by regression tests in `tests/test_pdf_examples.py`.

## 13. Troubleshooting

### The page does not open

- Check whether the PowerShell server command is still running.
- Confirm the browser address is `http://127.0.0.1:8000`.

### A solve request fails

- Check that the count of selected numbers is exactly `n`.
- Check that all selected numbers are unique.
- Check that all numbers fall inside `1..m`.
- Check that `s <= j <= k <= n`.

### Phone access does not work

- Start the server with `--host 0.0.0.0`.
- Make sure the phone and the computer are on the same local network.
- Use the computer's local IP address instead of `127.0.0.1`.
