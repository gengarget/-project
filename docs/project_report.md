# Project Report

## Title

Optimal Samples Selection System

## 1. Introduction

This project focuses on selecting a small set of `k`-sample groups from a chosen
set of `n` integers while satisfying coverage constraints derived from the course
project specification. The goal is to make the selected groups as fair and as
optimal as possible, while providing a complete software system with a user
interface, persistence, and demonstration support.

## 2. Problem Definition

Given:

- `m`: total available sample labels
- `n`: selected working labels from `1..m`
- `k`: size of each output group
- `j`: size of the subsets to be checked
- `s`: size of the subsets that must be covered

The system must choose a subset of `k`-groups such that the required coverage is
met while trying to minimize the number of output groups.

## 3. Design Goals

- provide a user-friendly interface
- support both random and manual selection of numbers
- support the different coverage interpretations found in the project sheet
- produce optimal or near-optimal results where possible
- store runs in a database
- allow result review, export, and deletion
- support desktop and mobile-browser demonstration

## 4. Methodology

### 4.1 Data Representation

- integers `1..m` are used instead of letters
- the selected sample set is a size-`n` integer list
- candidate groups are all or sampled combinations of size `k`
- target groups are all combinations of size `j`
- each target group contributes size-`s` subsets used in coverage checking

### 4.2 Coverage Modes

The system implements three modes:

- `ONE`: each `j`-group must have at least one covered `s`-subset
- `AT_LEAST_T`: each `j`-group must receive at least `T` coverage hits
- `ALL`: all size-`s` subsets inside each `j`-group must be covered

This makes the system robust against the different wording patterns in the PDF,
such as "at least one", "at least four", and "all".

### 4.3 Solving Strategy

The solver uses a layered strategy:

1. Generate candidate `k`-groups.
2. Compute the coverage contribution of each candidate.
3. Build an initial solution using a greedy heuristic.
4. Remove redundant groups through pruning.
5. Attempt bounded exact search for smaller cases.
6. Use sampled candidate groups for large instances to keep runtime practical.

### 4.4 Solver Profiles

To better satisfy the bonus criteria, the system implements three solver
profiles:

- `FAST`: prioritizes speed and broader parameter support
- `BALANCED`: default tradeoff between speed and quality
- `STRONG`: uses more restarts and stronger improvement attempts for better results

The system can compare all three profiles on the same input in one click, which
helps demonstrate both algorithm quality and running-time tradeoffs.

### 4.5 Greedy Construction

At each step, the solver selects the candidate group that contributes the largest
additional coverage to the currently unsatisfied requirements.

### 4.6 Redundancy Pruning

After greedy construction, each selected group is tested for removal. If the
coverage constraints still hold without that group, the group is removed.

### 4.7 Pair-Repair Improvement

For stronger profiles, the solver also tries removing pairs of selected groups
and repairing the solution within a tighter size budget. This can reduce the
final number of groups and improve near-optimality.

### 4.8 Exact Search

For smaller instances, the system performs a bounded exact search using:

- the greedy solution as an upper bound
- a lower-bound estimate based on maximum marginal gain
- target-focused branching

This can improve the final result and provide stronger evidence of optimality.

### 4.9 Candidate Sampling

For larger instances, generating all size-`k` combinations may be too expensive.
In such cases, the system builds a diverse candidate pool through:

- sliding windows
- skip-based constructions
- left-right mixed patterns
- deterministic pseudo-random sampling

This helps keep the system responsive during demonstrations.

## 5. System Architecture

### 5.1 Backend

- `FastAPI` provides the API layer
- `Pydantic` validates requests and responses
- `SQLite` stores run history and exported result files

### 5.2 Frontend

- plain HTML, CSS, and JavaScript are used
- the layout is responsive for both desktop and mobile screens
- the page supports parameter input, run execution, result display, and history management
- the page supports one-click profile comparison
- the page can be installed as a PWA on supported mobile browsers

### 5.3 Persistence

The system uses:

- one main database: `data/optimal_samples.db`
- one per-run exported database in `data/runs/`

Export names follow the specification style:

`m-n-k-j-s-x-y.db`

## 6. Implemented Features

- input fields for `m`, `n`, `k`, `j`, `s`
- support for `ONE`, `AT_LEAST_T`, and `ALL`
- random selection of `n` numbers from `1..m`
- manual number entry
- solver execution and result display
- profile selection (`FAST`, `BALANCED`, `STRONG`)
- one-click profile comparison
- SQLite run storage
- run viewing and deletion
- run export as `.db`
- runtime and lower-bound reporting
- responsive browser interface for mobile access
- installable PWA support for phone demonstrations

## 7. Verification and Testing

Regression tests were created from the PDF examples. The system validates the
given sample-group constructions for the covered example cases.

Current verified examples include:

- Example 1
- Example 2
- Example 3
- Example 4
- Example 5
- Example 6
- Example 7
- Example 8
- Example 9

The test file is:

- `tests/test_pdf_examples.py`

## 8. Sample Results

Summary results are recorded in:

- `docs/example_results.md`

This file can be used during the presentation to show how the implementation
matches the course project examples.

## 9. Strengths of the System

- supports multiple interpretations of the project specification
- provides practical near-optimal solving for larger inputs
- attempts stronger solving for smaller inputs
- compares multiple algorithm profiles on the same instance
- stores and exports results cleanly
- supports mobile-browser demonstrations
- can be installed as a phone-friendly PWA
- includes automated regression tests

## 10. Limitations

- very large instances may still require heuristic solving instead of full optimal search
- exact optimality is not guaranteed for all parameter combinations
- candidate sampling may miss a better solution on hard large cases

## 11. Possible Future Improvements

- integrate an integer programming or SAT-based exact solver
- add charts for runtime versus result quality
- support batch execution over many parameter sets
- package the system as a standalone executable

## 12. Team Contributions

Replace this section with actual group-member tasks.

Suggested format:

- Member A: backend API and database
- Member B: solver and optimization logic
- Member C: frontend and mobile responsiveness
- Member D: testing, documentation, and presentation materials

## 13. Conclusion

The Optimal Samples Selection System provides a complete project solution that
combines combinatorial search, heuristic optimization, data storage, and a
user-friendly interface. It satisfies the major course requirements while also
addressing bonus directions such as broader parameter support, near-optimal
results, and mobile accessibility.
