from __future__ import annotations

from dataclasses import dataclass


@dataclass
class StationRatingStats:
    station_id: str
    total_ratings: int = 0
    total_stars: int = 0

    @property
    def average_rating(self) -> float:
        if self.total_ratings <= 0:
            return 0.0
        return self.total_stars / self.total_ratings

    def apply_new_rating(self, stars: int) -> None:
        self.total_ratings += 1
        self.total_stars += stars
