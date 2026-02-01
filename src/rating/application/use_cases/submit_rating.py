from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from ...domain.aggregates.station_rating_aggregate import StationRatingAggregate
from ...domain.events import (
    AverageRatingUpdated,
    BadgeEarned,
    ContributionPointsAwarded,
    RatingPersisted,
    RatingSubmissionInitiated,
)
from ...domain.services.badge_service import Badge, BadgeService
from ...domain.services.profanity_filter import ProfanityFilter
from ...domain.services.rating_validation_service import RatingValidationService
from ...domain.entities.rating import Rating
from ...domain.ports.repositories import RatingsRepository, StationStatsRepository, UserProfileRepository


@dataclass(frozen=True)
class SubmitRatingResultDTO:
    rating_id: str
    points_awarded: int
    station_average_rating: float
    badges_earned: list[Badge]
    is_flagged: bool


class SubmitRatingUseCase:
    """UC2: Submit a rating for a charging station.

    Application-layer responsibilities:
    - orchestration across repositories and domain services
    - enforcing application policies (e.g., daily rating limit)

    Domain-layer invariants are enforced inside StationRatingAggregate.
    """

    def __init__(
        self,
        ratings_repo: RatingsRepository,
        station_stats_repo: StationStatsRepository,
        user_profile_repo: UserProfileRepository,
        validation_service: RatingValidationService | None = None,
        profanity_filter: ProfanityFilter | None = None,
        badge_service: BadgeService | None = None,
        daily_limit: int = 5,
    ):
        self.ratings_repo = ratings_repo
        self.station_stats_repo = station_stats_repo
        self.user_profile_repo = user_profile_repo
        self.validation_service = validation_service or RatingValidationService()
        self.profanity_filter = profanity_filter or ProfanityFilter()
        self.badge_service = badge_service or BadgeService()
        self.daily_limit = daily_limit

    def execute(
        self,
        user_id: str,
        station_id: str,
        stars: int,
        review: str | None,
        charged_within_last_30_days: bool,
        now: datetime | None = None,
    ) -> SubmitRatingResultDTO:
        now = now or datetime.utcnow()

        user_id = (user_id or "").strip()
        if not user_id:
            raise ValueError("User id is required")

        # Domain event
        _ = RatingSubmissionInitiated(occurred_at=now, user_id=user_id, station_id=station_id, stars=stars)

        # Eligibility (domain policy encapsulated in a domain service)
        elig = self.validation_service.is_within_last_30_days(charged_within_last_30_days)
        if not elig.ok:
            raise ValueError(elig.error or "Not eligible")

        # Application policy: daily limit per user
        today = self.validation_service.today(now)
        if self.ratings_repo.count_user_ratings_on_date(user_id, today) >= self.daily_limit:
            raise ValueError(f"Daily limit reached: max {self.daily_limit} ratings per day")

        # Validate stars + review
        vstars = self.validation_service.validate_stars(stars)
        if not vstars.ok:
            raise ValueError(vstars.error or "Invalid stars")

        vreview = self.validation_service.validate_review(stars, review)
        if not vreview.ok:
            raise ValueError(vreview.error or "Invalid review")

        flagged = self.profanity_filter.contains_profanity(review)

        rating = Rating(
            rating_id=str(uuid.uuid4()),
            user_id=user_id,
            station_id=station_id,
            stars=stars,
            review=(review or "").strip() or None,
            created_at=now,
            charged_within_last_30_days=charged_within_last_30_days,
            is_flagged=flagged,
        )

        # Load aggregate state
        existing = self.ratings_repo.get_by_user_and_station(user_id, station_id)
        stats = self.station_stats_repo.get_or_create(station_id)

        # Aggregate Root enforces invariants and updates derived state (average rating)
        agg = StationRatingAggregate(station_id=station_id, stats=stats, existing_user_rating=existing)
        agg.add_rating(rating)

        # Persist changes
        self.ratings_repo.add(rating)
        _ = RatingPersisted(occurred_at=now, rating_id=rating.rating_id, user_id=user_id, station_id=station_id)

        self.station_stats_repo.save(stats)
        _ = AverageRatingUpdated(occurred_at=now, station_id=station_id, average_rating=stats.average_rating)

        # Points + badges (kept inside Rating Management context)
        profile = self.user_profile_repo.get_or_create(user_id)
        points = 10 + (5 if rating.review else 0)
        profile.contribution_points += points
        profile.ratings_count += 1
        self.user_profile_repo.save(profile)
        _ = ContributionPointsAwarded(occurred_at=now, user_id=user_id, points=points)

        badges = self.badge_service.evaluate(profile)
        for b in badges:
            _ = BadgeEarned(occurred_at=now, user_id=user_id, badge_name=b.name)

        return SubmitRatingResultDTO(
            rating_id=rating.rating_id,
            points_awarded=points,
            station_average_rating=stats.average_rating,
            badges_earned=badges,
            is_flagged=flagged,
        )
