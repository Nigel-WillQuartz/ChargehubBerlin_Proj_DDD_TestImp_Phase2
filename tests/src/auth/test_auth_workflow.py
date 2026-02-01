from __future__ import annotations

import sqlite3

import pytest

from src.auth.application.use_cases.admin_workflow import ApproveUserUseCase, ListPendingUsersUseCase
from src.auth.application.use_cases.login import LoginUseCase
from src.auth.application.use_cases.signup import SignUpUseCase
from src.auth.domain.entities.user import UserRole
from src.auth.infrastructure.repositories.sqlite_user_repository import SqliteUserRepository
from src.shared.persistence.sqlite_db import init_schema


def _mem_con() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:", detect_types=sqlite3.PARSE_DECLTYPES)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON;")
    init_schema(con)
    return con


def test_resident_signup_is_auto_approved_and_can_login():
    con = _mem_con()
    repo = SqliteUserRepository(con)
    signup = SignUpUseCase(users=repo)
    login = LoginUseCase(users=repo)

    out = signup.execute(email="r@example.com", password="pw123", role=UserRole.RESIDENT)
    assert out.status.value == "approved"

    sess = login.execute(email="r@example.com", password="pw123")
    assert sess.role.value == "resident"


def test_operator_signup_requires_admin_approval():
    con = _mem_con()
    repo = SqliteUserRepository(con)
    signup = SignUpUseCase(users=repo)
    login = LoginUseCase(users=repo)
    pending_uc = ListPendingUsersUseCase(users=repo)
    approve_uc = ApproveUserUseCase(users=repo)

    out = signup.execute(email="op@example.com", password="pw123", role=UserRole.OPERATOR)
    assert out.status.value == "pending"

    with pytest.raises(ValueError):
        login.execute(email="op@example.com", password="pw123")

    pending = pending_uc.execute(role=UserRole.OPERATOR)
    assert any(u.email == "op@example.com" for u in pending)

    approve_uc.execute(user_pk=out.user_pk)
    sess = login.execute(email="op@example.com", password="pw123")
    assert sess.role.value == "operator"
