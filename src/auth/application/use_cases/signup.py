from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from datetime import datetime

from ...domain.entities.user import User, UserRole, UserStatus
from ...domain.ports.user_repository import UserRepository
from ...domain.services.password_hasher import hash_password


@dataclass(frozen=True)
class SignUpResult:
    user_pk: str
    email: str
    role: UserRole
    status: UserStatus


@dataclass
class SignUpUseCase:
    users: UserRepository

    def execute(self, *, email: str, password: str, role: UserRole) -> SignUpResult:
        email = (email or "").strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise ValueError("Invalid email")
        if len(password or "") < 3:
            raise ValueError("Password too short")

        if self.users.get_by_email(email) is not None:
            raise ValueError("Email already registered")

        # Residents can be auto-approved. Operators require admin approval.
        status = UserStatus.APPROVED if role == UserRole.RESIDENT else UserStatus.PENDING
        approved_at = datetime.utcnow() if status == UserStatus.APPROVED else None

        user_pk = secrets.token_hex(8)
        salt = secrets.token_hex(16)
        pwd_hash = hash_password(password, salt)
        user = User(
            user_pk=user_pk,
            email=email,
            password_hash=pwd_hash,
            password_salt=salt,
            role=role,
            status=status,
            created_at=datetime.utcnow(),
            approved_at=approved_at,
        )
        self.users.add(user)
        return SignUpResult(user_pk=user.user_pk, email=user.email, role=user.role, status=user.status)
