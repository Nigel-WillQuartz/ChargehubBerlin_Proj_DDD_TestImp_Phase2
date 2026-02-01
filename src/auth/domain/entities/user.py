from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    RESIDENT = "resident"
    OPERATOR = "operator"
    ADMIN = "admin"


class UserStatus(str, Enum):
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"


@dataclass(frozen=True)
class User:
    """User entity for the shared auth kernel.

    We keep this intentionally lightweight for a course project.
    """

    user_pk: str
    email: str
    password_hash: str
    password_salt: str
    role: UserRole
    status: UserStatus
    created_at: datetime
    approved_at: datetime | None = None

    @property
    def is_active(self) -> bool:
        return self.status == UserStatus.APPROVED
