from __future__ import annotations

from datetime import datetime

import pytest

from src.rating.application.use_cases.submit_rating import SubmitRatingUseCase
from src.rating.infrastructure.repositories.in_memory_repositories import (
    InMemoryRatingsRepository,
    InMemoryStationStatsRepository,
    InMemoryUserProfileRepository,
)


def _make_uc(daily_limit: int = 5) -> SubmitRatingUseCase:
    return SubmitRatingUseCase(
        ratings_repo=InMemoryRatingsRepository(),
        station_stats_repo=InMemoryStationStatsRepository(),
        user_profile_repo=InMemoryUserProfileRepository(),
        daily_limit=daily_limit,
    )


def test_submit_rating_requires_user_id():
    uc = _make_uc()
    with pytest.raises(ValueError):
        uc.execute(
            user_id="   ",
            station_id="s1",
            stars=5,
            review="ok",
            charged_within_last_30_days=True,
            now=datetime(2026, 1, 6, 10, 0),
        )


def test_submit_rating_requires_recent_charging_attestation():
    uc = _make_uc()
    with pytest.raises(ValueError):
        uc.execute(
            user_id="u1",
            station_id="s1",
            stars=5,
            review="ok",
            charged_within_last_30_days=False,
            now=datetime(2026, 1, 6, 10, 0),
        )


def test_submit_rating_rejects_non_integer_stars_and_invalid_range():
    uc = _make_uc()

    with pytest.raises(ValueError):
        uc.execute(
            user_id="u1",
            station_id="s1",
            stars="5",  # type: ignore[arg-type]
            review="ok",
            charged_within_last_30_days=True,
            now=datetime(2026, 1, 6, 10, 0),
        )

    with pytest.raises(ValueError):
        uc.execute(
            user_id="u1",
            station_id="s2",
            stars=0,
            review="ok",
            charged_within_last_30_days=True,
            now=datetime(2026, 1, 6, 10, 0),
        )


def test_submit_rating_requires_explanation_for_one_star():
    uc = _make_uc()
    with pytest.raises(ValueError):
        uc.execute(
            user_id="u1",
            station_id="s1",
            stars=1,
            review="too short",
            charged_within_last_30_days=True,
            now=datetime(2026, 1, 6, 10, 0),
        )


def test_submit_rating_can_earn_badge_when_threshold_reached():
    ratings_repo = InMemoryRatingsRepository()
    stats_repo = InMemoryStationStatsRepository()
    profiles_repo = InMemoryUserProfileRepository()

    # Pre-seed profile close to rating threshold so the next rating triggers a badge.
    profile = profiles_repo.get_or_create("u1")
    profile.ratings_count = 9
    profile.contribution_points = 95
    profiles_repo.save(profile)

    uc = SubmitRatingUseCase(
        ratings_repo=ratings_repo,
        station_stats_repo=stats_repo,
        user_profile_repo=profiles_repo,
        daily_limit=5,
    )

    res = uc.execute(
        user_id="u1",
        station_id="s1",
        stars=5,
        review="A" * 30,
        charged_within_last_30_days=True,
        now=datetime(2026, 1, 6, 10, 0),
    )

    assert any(b.name == "RatingExpert" for b in res.badges_earned)
