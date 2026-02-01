from __future__ import annotations

from abc import ABC, abstractmethod

from ..entities.user import User, UserRole, UserStatus


class UserRepository(ABC):
    @abstractmethod
    def add(self, user: User) -> None:
        ...

    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        ...

    @abstractmethod
    def get_by_pk(self, user_pk: str) -> User | None:
        ...

    @abstractmethod
    def list_by_status(self, status: UserStatus, *, role: UserRole | None = None) -> list[User]:
        ...

    @abstractmethod
    def set_status(self, user_pk: str, status: UserStatus) -> None:
        ...