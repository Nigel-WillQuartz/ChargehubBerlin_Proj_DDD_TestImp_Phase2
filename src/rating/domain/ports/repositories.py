from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from ..entities.rating import Rating
from ..entities.station_rating_stats import StationRatingStats
from ..entities.user_profile import UserProfile


class RatingsRepository(ABC):
    @abstractmethod
    def add(self, rating: Rating) -> None:
        ...

    @abstractmethod
    def get_by_user_and_station(self, user_id: str, station_id: str) -> Rating | None:
        ...

    @abstractmethod
    def count_user_ratings_on_date(self, user_id: str, day: date) -> int:
        ...

    @abstractmethod
    def list_for_station(self, station_id: str, limit: int = 50) -> list[Rating]:
        ...


class UserProfileRepository(ABC):
    @abstractmethod
    def get_or_create(self, user_id: str) -> UserProfile:
        ...

    @abstractmethod
    def save(self, profile: UserProfile) -> None:
        ...


class StationStatsRepository(ABC):
    @abstractmethod
    def get_or_create(self, station_id: str) -> StationRatingStats:
        ...

    @abstractmethod
    def save(self, stats: StationRatingStats) -> None:
        ...

    @abstractmethod
    def get_average_rating(self, station_id: str) -> float:
        ...

    @abstractmethod
    def list_all(self, *, min_ratings: int = 0) -> list[StationRatingStats]:
        """Return stats for all stations that have at least `min_ratings` ratings."""
        ...
