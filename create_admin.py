"""Create or reset an admin account.

This mirrors the other team's workflow (admin bootstrap) but is optional
because `init_schema()` already seeds a default admin if none exists.

Usage:
  python create_admin.py --email admin@berlin.de --password 123
"""

from __future__ import annotations

import argparse
import secrets
from datetime import datetime

from src.shared.paths import ProjectPaths
from src.shared.persistence.sqlite_db import connect, init_schema
from src.auth.domain.services.password_hasher import hash_password


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--email", default="admin@berlin.de")
    p.add_argument("--password", default="123")
    args = p.parse_args()

    paths = ProjectPaths.from_file(__file__)
    con = connect(paths.sqlite_db_path)
    init_schema(con)
    cur = con.cursor()

    salt = secrets.token_hex(16)
    pwd_hash = hash_password(args.password, salt)
    now = datetime.utcnow().isoformat(timespec="seconds")

    cur.execute(
        """
        INSERT INTO users (user_pk, email, password_hash, password_salt, role, status, created_at, approved_at)
        VALUES (?, ?, ?, ?, 'admin', 'approved', ?, ?)
        ON CONFLICT(email) DO UPDATE SET
            password_hash=excluded.password_hash,
            password_salt=excluded.password_salt,
            role='admin',
            status='approved',
            approved_at=?
        """,
        (
            "admin",
            args.email.strip().lower(),
            pwd_hash,
            salt,
            now,
            now,
            now,
        ),
    )
    con.commit()
    print(f"Admin ready: {args.email}")


if __name__ == "__main__":
    main()
