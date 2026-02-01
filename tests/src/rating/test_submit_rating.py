from datetime import datetime

import pytest

from src.rating.infrastructure.repositories.in_memory_repositories import (
    InMemoryRatingsRepository,
    InMemoryStationStatsRepository,
    InMemoryUserProfileRepository,
)
from src.rating.application.use_cases.submit_rating import SubmitRatingUseCase


def _uc(daily_limit: int = 5) -> SubmitRatingUseCase:
    return SubmitRatingUseCase(
        ratings_repo=InMemoryRatingsRepository(),
        station_stats_repo=InMemoryStationStatsRepository(),
        user_profile_repo=InMemoryUserProfileRepository(),
        daily_limit=daily_limit,
    )


def test_submit_rating_awards_points_and_updates_average():
    uc = _uc()
    now = datetime(2026, 1, 1, 12, 0)
    res = uc.execute(
        user_id="u1",
        station_id="s1",
        stars=4,
        review="nice",
        charged_within_last_30_days=True,
        now=now,
    )
    assert res.points_awarded == 15
    assert res.station_average_rating == 4.0


def test_one_rating_per_user_per_station_enforced():
    uc = _uc()
    now = datetime(2026, 1, 1, 12, 0)
    uc.execute("u1", "s1", 5, None, True, now=now)
    with pytest.raises(ValueError):
        uc.execute("u1", "s1", 4, "again", True, now=now)


def test_daily_limit_enforced():
    uc = _uc(daily_limit=1)
    now = datetime(2026, 1, 1, 12, 0)
    uc.execute("u1", "s1", 5, None, True, now=now)
    with pytest.raises(ValueError):
        uc.execute("u1", "s2", 5, None, True, now=now)


def test_profanity_flags_review():
    uc = _uc()
    now = datetime(2026, 1, 1, 12, 0)
    res = uc.execute("u1", "s1", 4, "this is shit", True, now=now)
    assert res.is_flagged is True
