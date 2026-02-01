from __future__ import annotations

import sqlite3

import pytest

from src.shared.paths import ProjectPaths
from src.shared.persistence.sqlite_db import connect, init_schema


def test_project_paths_resolve_from_entry_file(tmp_path):
    # Simulate repo structure: <root>/main.py
    main_py = tmp_path / "main.py"
    main_py.write_text("# entry")

    p = ProjectPaths.from_file(main_py)

    assert p.root == tmp_path
    assert p.datasets_dir == tmp_path / "datasets"
    assert p.persistence_dir == tmp_path / "src" / "shared" / "persistence"
    assert p.sqlite_db_path == tmp_path / "data" / "chargehub.db"


def test_sqlite_schema_created_and_unique_constraint_enforced(tmp_path):
    db_path = tmp_path / "data" / "test.db"
    con = connect(db_path)
    init_schema(con)

    # Tables exist
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert {"ratings", "user_profiles", "station_stats"}.issubset(tables)

    # Unique(user_id, station_id) enforced
    con.execute(
        "INSERT INTO ratings (rating_id, user_id, station_id, stars, review, created_at, charged_within_last_30_days, is_flagged) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("r1", "u1", "s1", 5, "ok", "2026-01-06T12:00:00", 1, 0),
    )
    con.commit()

    with pytest.raises(sqlite3.IntegrityError):
        con.execute(
            "INSERT INTO ratings (rating_id, user_id, station_id, stars, review, created_at, charged_within_last_30_days, is_flagged) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("r2", "u1", "s1", 4, "dup", "2026-01-06T12:05:00", 1, 0),
        )
        con.commit()

    con.close()
