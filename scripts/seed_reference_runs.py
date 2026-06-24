from __future__ import annotations

from pathlib import Path

import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.database import save_run
from app.models import CoverageMode, SolveRequest


REFERENCE_CASES = [
    {
        "name": "Example 1",
        "request": SolveRequest(
            m=45,
            n=7,
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ALL,
            numbers=[1, 2, 3, 4, 5, 6, 7],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 4, 5, 7],
            [1, 2, 3, 4, 6, 7],
            [1, 2, 3, 5, 6, 7],
            [1, 2, 4, 5, 6, 7],
            [1, 3, 4, 5, 6, 7],
            [2, 3, 4, 5, 6, 7],
        ],
    },
    {
        "name": "Example 2",
        "request": SolveRequest(
            m=45,
            n=8,
            k=6,
            j=5,
            s=5,
            mode=CoverageMode.ALL,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 4, 6, 7],
            [1, 2, 3, 4, 5, 8],
            [1, 2, 3, 5, 6, 8],
            [1, 2, 3, 5, 7, 8],
            [1, 2, 4, 5, 6, 7],
            [1, 2, 4, 6, 7, 8],
            [1, 3, 4, 5, 6, 8],
            [1, 3, 5, 6, 7, 8],
            [1, 3, 4, 5, 7, 8],
            [2, 3, 4, 6, 7, 8],
            [2, 3, 4, 5, 6, 7],
            [2, 4, 5, 6, 7, 8],
        ],
    },
    {
        "name": "Example 3",
        "request": SolveRequest(
            m=45,
            n=8,
            k=6,
            j=4,
            s=4,
            mode=CoverageMode.ALL,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 4, 7, 8],
            [1, 2, 3, 5, 7, 8],
            [1, 2, 3, 6, 7, 8],
            [1, 2, 4, 5, 6, 7],
            [1, 3, 4, 5, 6, 8],
            [2, 3, 4, 5, 6, 8],
            [3, 4, 5, 6, 7, 8],
        ],
    },
    {
        "name": "Example 4",
        "request": SolveRequest(
            m=45,
            n=9,
            k=6,
            j=4,
            s=4,
            mode=CoverageMode.ALL,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 4, 5, 9],
            [1, 2, 3, 5, 7, 8],
            [1, 2, 3, 6, 8, 9],
            [1, 2, 4, 5, 6, 7],
            [1, 2, 4, 7, 8, 9],
            [1, 3, 4, 5, 6, 8],
            [1, 3, 4, 6, 7, 9],
            [1, 5, 6, 7, 8, 9],
            [2, 3, 4, 6, 7, 8],
            [2, 3, 5, 6, 7, 9],
            [2, 4, 5, 6, 8, 9],
            [3, 4, 5, 7, 8, 9],
        ],
    },
    {
        "name": "Example 5",
        "request": SolveRequest(
            m=45,
            n=8,
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.ONE,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 5, 7, 8],
            [1, 2, 4, 6, 7, 8],
            [1, 3, 4, 5, 6, 8],
            [2, 3, 4, 5, 6, 7],
        ],
    },
    {
        "name": "Example 6",
        "request": SolveRequest(
            m=45,
            n=8,
            k=6,
            j=6,
            s=5,
            mode=CoverageMode.AT_LEAST_T,
            quota=4,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 3, 4, 5, 8],
            [1, 2, 3, 5, 6, 8],
            [1, 2, 3, 5, 7, 8],
            [1, 2, 4, 5, 6, 7],
            [1, 2, 4, 6, 7, 8],
            [1, 3, 4, 5, 6, 7],
            [1, 4, 5, 6, 7, 8],
            [2, 3, 4, 5, 7, 8],
            [2, 3, 4, 6, 7, 8],
            [2, 4, 5, 6, 7, 8],
        ],
    },
    {
        "name": "Example 7",
        "request": SolveRequest(
            m=45,
            n=9,
            k=6,
            j=5,
            s=4,
            mode=CoverageMode.ONE,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 4, 6, 7, 8],
            [1, 3, 5, 7, 8, 9],
            [2, 3, 4, 5, 6, 9],
        ],
    },
    {
        "name": "Example 8",
        "request": SolveRequest(
            m=45,
            n=10,
            k=6,
            j=6,
            s=4,
            mode=CoverageMode.ONE,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 5, 7, 9, 10],
            [1, 3, 5, 7, 8, 10],
            [2, 3, 4, 6, 8, 9],
        ],
    },
    {
        "name": "Example 9",
        "request": SolveRequest(
            m=45,
            n=12,
            k=6,
            j=6,
            s=4,
            mode=CoverageMode.ONE,
            numbers=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
            allow_exact=False,
        ),
        "groups": [
            [1, 2, 4, 7, 11, 12],
            [1, 3, 4, 8, 10, 12],
            [1, 4, 5, 6, 9, 12],
            [2, 3, 7, 8, 10, 11],
            [2, 5, 6, 7, 9, 11],
            [3, 5, 6, 8, 9, 10],
        ],
    },
]


def main() -> None:
    print("Seeding reference runs from the project PDF...")
    for case in REFERENCE_CASES:
        run_id, storage_name = save_run(case["request"], case["groups"])
        print(f"{case['name']}: run_id={run_id}, file={storage_name}.db")
    print("Done.")


if __name__ == "__main__":
    main()
