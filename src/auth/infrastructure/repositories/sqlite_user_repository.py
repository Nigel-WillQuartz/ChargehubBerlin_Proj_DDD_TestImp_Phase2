from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from ...domain.entities.user import User, UserRole, UserStatus
from ...domain.ports.user_repository import UserRepository


@dataclass
class SqliteUserRepository(UserRepository):
    con: sqlite3.Connection

    def add(self, user: User) -> None:
        cur = self.con.cursor()
        cur.execute(
            """
            INSERT INTO users (user_pk, email, password_hash, password_salt, role, status, created_at, approved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user.user_pk,
                user.email,
                user.password_hash,
                user.password_salt,
                user.role.value,
                user.status.value,
                user.created_at.isoformat(timespec="seconds"),
                user.approved_at.isoformat(timespec="seconds") if user.approved_at else None,
            ),
        )
        self.con.commit()

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            user_pk=row["user_pk"],
            email=row["email"],
            password_hash=row["password_hash"],
            password_salt=row["password_salt"],
            role=UserRole(row["role"]),
            status=UserStatus(row["status"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            approved_at=datetime.fromisoformat(row["approved_at"]) if row["approved_at"] else None,
        )

    def get_by_email(self, email: str) -> User | None:
        cur = self.con.cursor()
        row = cur.execute("SELECT * FROM users WHERE email=?", ((email or "").strip().lower(),)).fetchone()
        return None if row is None else self._row_to_user(row)

    def get_by_pk(self, user_pk: str) -> User | None:
        cur = self.con.cursor()
        row = cur.execute("SELECT * FROM users WHERE user_pk=?", (user_pk,)).fetchone()
        return None if row is None else self._row_to_user(row)

    def list_by_status(self, status: UserStatus, *, role: UserRole | None = None) -> list[User]:
        cur = self.con.cursor()
        if role is None:
            rows = cur.execute(
                "SELECT * FROM users WHERE status=? ORDER BY created_at ASC", (status.value,)
            ).fetchall()
        else:
            rows = cur.execute(
                "SELECT * FROM users WHERE status=? AND role=? ORDER BY created_at ASC",
                (status.value, role.value),
            ).fetchall()
        return [self._row_to_user(r) for r in rows]

    def set_status(self, user_pk: str, status: UserStatus) -> None:
        cur = self.con.cursor()
        approved_at = datetime.utcnow().isoformat(timespec="seconds") if status == UserStatus.APPROVED else None
        cur.execute(
            "UPDATE users SET status=?, approved_at=? WHERE user_pk=?",
            (status.value, approved_at, user_pk),
        )
        self.con.commit()
