from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ...domain.entities.user import User, UserRole, UserStatus
from ...domain.ports.user_repository import UserRepository


@dataclass
class ListPendingUsersUseCase:
    users: UserRepository

    def execute(self, *, role: UserRole | None = None) -> list[User]:
        return self.users.list_by_status(UserStatus.PENDING, role=role)


@dataclass
class ApproveUserUseCase:
    users: UserRepository

    def execute(self, *, user_pk: str) -> None:
        # Status transition: pending -> approved
        self.users.set_status(user_pk, UserStatus.APPROVED)


@dataclass
class RejectUserUseCase:
    users: UserRepository

    def execute(self, *, user_pk: str) -> None:
        self.users.set_status(user_pk, UserStatus.REJECTED)
