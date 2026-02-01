from __future__ import annotations

from dataclasses import dataclass

from ...domain.ports.repositories import RatingsRepository


@dataclass(frozen=True)
class RatingDTO:
    user_id: str
    stars: int
    review: str | None
    created_at: str
    is_flagged: bool


class ListStationRatingsUseCase:
    """UC2 helper: show latest ratings for a station."""

    def __init__(self, ratings_repo: RatingsRepository):
        self.ratings_repo = ratings_repo

    def execute(self, station_id: str, limit: int = 20) -> list[RatingDTO]:
        ratings = self.ratings_repo.list_for_station(station_id, limit=limit)
        return [
            RatingDTO(
                user_id=r.user_id,
                stars=r.stars,
                review=r.review,
                created_at=r.created_at.strftime("%Y-%m-%d %H:%M"),
                is_flagged=r.is_flagged,
            )
            for r in ratings
        ]
