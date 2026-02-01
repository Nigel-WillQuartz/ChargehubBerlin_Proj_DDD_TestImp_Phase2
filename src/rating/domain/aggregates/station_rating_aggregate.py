from __future__ import annotations

from dataclasses import dataclass

from ..entities.rating import Rating
from ..entities.station_rating_stats import StationRatingStats


@dataclass
class StationRatingAggregate:
    """Aggregate Root for all ratings that belong to a single station.

    This aggregate protects rating-related invariants:
    - A user can only rate a station once.
    - The station's rating statistics (and derived average) are updated whenever a new
      rating is accepted.

    Note: For simplicity (and to keep the aggregate small), we only need the
    station's current stats and knowledge whether the given user already rated.
    The application layer loads that state from repositories and then delegates the
    invariant enforcement to this aggregate.
    """

    station_id: str
    stats: StationRatingStats
    existing_user_rating: Rating | None = None

    def add_rating(self, rating: Rating) -> None:
        if rating.station_id != self.station_id:
            raise ValueError("Rating station_id does not match aggregate station_id")

        # Invariant: one rating per user per station
        if self.existing_user_rating is not None:
            raise ValueError("You have already rated this station")

        # Invariant: stats must be updated when rating is accepted
        self.stats.apply_new_rating(rating.stars)
