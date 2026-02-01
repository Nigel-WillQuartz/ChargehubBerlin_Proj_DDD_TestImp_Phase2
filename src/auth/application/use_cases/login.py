from __future__ import annotations

from dataclasses import dataclass

from ...domain.entities.user import UserRole, UserStatus
from ...domain.ports.user_repository import UserRepository
from ...domain.services.password_hasher import verify_password


@dataclass(frozen=True)
class LoginResult:
    user_pk: str
    email: str
    role: UserRole
    status: UserStatus


@dataclass
class LoginUseCase:
    users: UserRepository

    def execute(self, *, email: str, password: str) -> LoginResult:
        email = (email or "").strip().lower()
        user = self.users.get_by_email(email)
        if user is None:
            raise ValueError("Invalid email or password")
        if not verify_password(password or "", user.password_salt, user.password_hash):
            raise ValueError("Invalid email or password")
        if user.status != UserStatus.APPROVED:
            raise ValueError(f"Account is {user.status.value}. Please contact an admin.")
        return LoginResult(user_pk=user.user_pk, email=user.email, role=user.role, status=user.status)
