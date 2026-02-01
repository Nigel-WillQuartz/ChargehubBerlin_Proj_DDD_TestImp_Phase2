from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from ...domain.entities.rating import Rating
from ...domain.entities.station_rating_stats import StationRatingStats
from ...domain.entities.user_profile import UserProfile
from ...domain.ports.repositories import RatingsRepository, StationStatsRepository, UserProfileRepository


@dataclass
class InMemoryRatingsRepository(RatingsRepository):
    by_key: dict[tuple[str, str], Rating] = field(default_factory=dict)

    def add(self, rating: Rating) -> None:
        key = (rating.user_id, rating.station_id)
        if key in self.by_key:
            raise ValueError("Only one rating per user per station")
        self.by_key[key] = rating

    def get_by_user_and_station(self, user_id: str, station_id: str) -> Rating | None:
        return self.by_key.get((user_id, station_id))

    def count_user_ratings_on_date(self, user_id: str, day: date) -> int:
        return sum(1 for r in self.by_key.values() if r.user_id == user_id and r.created_at.date() == day)

    def list_for_station(self, station_id: str, limit: int = 50) -> list[Rating]:
        ratings = [r for r in self.by_key.values() if r.station_id == station_id]
        ratings.sort(key=lambda r: r.created_at, reverse=True)
        return ratings[:limit]


@dataclass
class InMemoryUserProfileRepository(UserProfileRepository):
    profiles: dict[str, UserProfile] = field(default_factory=dict)

    def get_or_create(self, user_id: str) -> UserProfile:
        if user_id not in self.profiles:
            self.profiles[user_id] = UserProfile(user_id=user_id)
        return self.profiles[user_id]

    def save(self, profile: UserProfile) -> None:
        self.profiles[profile.user_id] = profile


@dataclass
class InMemoryStationStatsRepository(StationStatsRepository):
    stats: dict[str, StationRatingStats] = field(default_factory=dict)

    def get_or_create(self, station_id: str) -> StationRatingStats:
        if station_id not in self.stats:
            self.stats[station_id] = StationRatingStats(station_id=station_id)
        return self.stats[station_id]

    def save(self, stats: StationRatingStats) -> None:
        self.stats[stats.station_id] = stats

    def get_average_rating(self, station_id: str) -> float:
        return self.stats.get(station_id, StationRatingStats(station_id=station_id)).average_rating

    def list_all(self, *, min_ratings: int = 0) -> list[StationRatingStats]:
        items = [s for s in self.stats.values() if s.total_ratings >= min_ratings]
        items.sort(key=lambda s: s.total_ratings, reverse=True)
        return items
