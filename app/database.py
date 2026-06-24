from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import List

from app.models import RunDetail, RunSummary, SolveRequest
from app.paths import runtime_root


BASE_DIR = runtime_root()
DATA_DIR = BASE_DIR / "data"
RUN_EXPORT_DIR = DATA_DIR / "runs"
MAIN_DB_PATH = DATA_DIR / "optimal_samples.db"


def initialize_database() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RUN_EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                storage_name TEXT NOT NULL,
                created_at TEXT NOT NULL,
                m INTEGER NOT NULL,
                n INTEGER NOT NULL,
                k INTEGER NOT NULL,
                j INTEGER NOT NULL,
                s INTEGER NOT NULL,
                mode TEXT NOT NULL,
                quota INTEGER,
                numbers_json TEXT NOT NULL,
                groups_json TEXT NOT NULL,
                result_count INTEGER NOT NULL
            )
            """
        )
        connection.commit()


def save_run(request: SolveRequest, groups: List[List[int]]) -> tuple[int, str]:
    initialize_database()
    created_at = datetime.now().isoformat(timespec="seconds")
    result_count = len(groups)
    run_index = next_run_index(request)
    storage_name = f"{request.m}-{request.n}-{request.k}-{request.j}-{request.s}-{run_index}-{result_count}"
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        cursor = connection.execute(
            """
            INSERT INTO runs (
                storage_name,
                created_at,
                m, n, k, j, s,
                mode,
                quota,
                numbers_json,
                groups_json,
                result_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                storage_name,
                created_at,
                request.m,
                request.n,
                request.k,
                request.j,
                request.s,
                request.mode.value,
                request.quota,
                json.dumps(request.numbers),
                json.dumps(groups),
                result_count,
            ),
        )
        run_id = int(cursor.lastrowid)
        connection.commit()
    export_run_database(run_id, storage_name, request, groups, created_at)
    return run_id, storage_name


def next_run_index(request: SolveRequest) -> int:
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        row = connection.execute(
            """
            SELECT COUNT(*)
            FROM runs
            WHERE m = ? AND n = ? AND k = ? AND j = ? AND s = ?
            """,
            (request.m, request.n, request.k, request.j, request.s),
        ).fetchone()
    return int(row[0]) + 1


def export_run_database(
    run_id: int,
    storage_name: str,
    request: SolveRequest,
    groups: List[List[int]],
    created_at: str,
) -> None:
    export_path = RUN_EXPORT_DIR / f"{storage_name}.db"
    if export_path.exists():
        export_path.unlink()
    with closing(sqlite3.connect(export_path)) as connection:
        connection.execute(
            """
            CREATE TABLE run_meta (
                run_id INTEGER,
                storage_name TEXT,
                created_at TEXT,
                m INTEGER,
                n INTEGER,
                k INTEGER,
                j INTEGER,
                s INTEGER,
                mode TEXT,
                quota INTEGER,
                numbers_json TEXT,
                result_count INTEGER
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE result_groups (
                group_index INTEGER,
                group_numbers TEXT
            )
            """
        )
        connection.execute(
            """
            INSERT INTO run_meta (
                run_id, storage_name, created_at, m, n, k, j, s,
                mode, quota, numbers_json, result_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                storage_name,
                created_at,
                request.m,
                request.n,
                request.k,
                request.j,
                request.s,
                request.mode.value,
                request.quota,
                json.dumps(request.numbers),
                len(groups),
            ),
        )
        connection.executemany(
            "INSERT INTO result_groups (group_index, group_numbers) VALUES (?, ?)",
            [(index + 1, json.dumps(group)) for index, group in enumerate(groups)],
        )
        connection.commit()


def list_runs() -> List[RunSummary]:
    initialize_database()
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        rows = connection.execute(
            """
            SELECT
                id, storage_name, created_at, m, n, k, j, s,
                mode, quota, result_count, numbers_json
            FROM runs
            ORDER BY id DESC
            """
        ).fetchall()
    return [
        RunSummary(
            run_id=row[0],
            storage_name=row[1],
            created_at=row[2],
            m=row[3],
            n=row[4],
            k=row[5],
            j=row[6],
            s=row[7],
            mode=row[8],
            quota=row[9],
            result_count=row[10],
            numbers=json.loads(row[11]),
        )
        for row in rows
    ]


def get_run(run_id: int) -> RunDetail | None:
    initialize_database()
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        row = connection.execute(
            """
            SELECT
                id, storage_name, created_at, m, n, k, j, s,
                mode, quota, result_count, numbers_json, groups_json
            FROM runs
            WHERE id = ?
            """,
            (run_id,),
        ).fetchone()
    if row is None:
        return None
    return RunDetail(
        run_id=row[0],
        storage_name=row[1],
        created_at=row[2],
        m=row[3],
        n=row[4],
        k=row[5],
        j=row[6],
        s=row[7],
        mode=row[8],
        quota=row[9],
        result_count=row[10],
        numbers=json.loads(row[11]),
        groups=json.loads(row[12]),
    )


def delete_run(run_id: int) -> bool:
    initialize_database()
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        row = connection.execute(
            "SELECT storage_name FROM runs WHERE id = ?",
            (run_id,),
        ).fetchone()
        if row is None:
            return False
        storage_name = row[0]
        connection.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        connection.commit()
    export_path = RUN_EXPORT_DIR / f"{storage_name}.db"
    if export_path.exists():
        export_path.unlink()
    return True


def get_export_path(run_id: int) -> Path | None:
    initialize_database()
    with closing(sqlite3.connect(MAIN_DB_PATH)) as connection:
        row = connection.execute(
            "SELECT storage_name FROM runs WHERE id = ?",
            (run_id,),
        ).fetchone()
    if row is None:
        return None
    export_path = RUN_EXPORT_DIR / f"{row[0]}.db"
    if not export_path.exists():
        return None
    return export_path
