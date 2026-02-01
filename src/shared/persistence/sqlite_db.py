from __future__ import annotations

import sqlite3
from pathlib import Path


def connect(db_path: Path) -> sqlite3.Connection:
    """Create a SQLite connection suitable for Streamlit reruns.

    Streamlit may rerun scripts across different threads. SQLite connections are, by
    default, thread-affine. We therefore set check_same_thread=False and enable WAL
    to reduce write contention.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(
        str(db_path),
        detect_types=sqlite3.PARSE_DECLTYPES,
        check_same_thread=False,
        timeout=30,
    )
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON;")
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA synchronous=NORMAL;")
    return con


def init_schema(con: sqlite3.Connection) -> None:
    cur = con.cursor()

    # --- Auth / Shared Kernel ---
    # A lightweight user table that enables role-based UI (Resident / Operator / Admin)
    # and an admin approval workflow for Operator registrations.
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_pk TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            password_salt TEXT NOT NULL,
            role TEXT NOT NULL,                 -- resident | operator | admin
            status TEXT NOT NULL,               -- approved | pending | rejected
            created_at TEXT NOT NULL,
            approved_at TEXT
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS ratings (
            rating_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            station_id TEXT NOT NULL,
            stars INTEGER NOT NULL,
            review TEXT,
            created_at TEXT NOT NULL,
            charged_within_last_30_days INTEGER NOT NULL,
            is_flagged INTEGER NOT NULL DEFAULT 0,
            UNIQUE(user_id, station_id)
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS user_profiles (
            user_id TEXT PRIMARY KEY,
            contribution_points INTEGER NOT NULL,
            ratings_count INTEGER NOT NULL
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS station_stats (
            station_id TEXT PRIMARY KEY,
            total_ratings INTEGER NOT NULL,
            total_stars INTEGER NOT NULL
        );
        """
    )

    # Seed a default admin if none exists.
    # This keeps demo/setup simple and mirrors the other team's "create_admin.py" step.
    # Credentials are documented in README and should be changed in production.
    from datetime import datetime
    import secrets
    from src.auth.domain.services.password_hasher import hash_password

    row = cur.execute("SELECT COUNT(*) AS n FROM users WHERE role='admin' AND status='approved'").fetchone()
    n_admin = int(row["n"]) if row else 0
    if n_admin == 0:
        email = "admin@berlin.de"
        pwd = "123"
        salt = secrets.token_hex(16)
        pwd_hash = hash_password(pwd, salt)
        cur.execute(
            """
            INSERT OR IGNORE INTO users (user_pk, email, password_hash, password_salt, role, status, created_at, approved_at)
            VALUES (?, ?, ?, ?, 'admin', 'approved', ?, ?)
            """,
            (
                "admin",
                email,
                pwd_hash,
                salt,
                datetime.utcnow().isoformat(timespec="seconds"),
                datetime.utcnow().isoformat(timespec="seconds"),
            ),
        )

    con.commit()
