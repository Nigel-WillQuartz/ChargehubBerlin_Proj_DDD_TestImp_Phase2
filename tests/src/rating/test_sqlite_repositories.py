from __future__ import annotations

from datetime import date, datetime, timedelta

from src.rating.domain.entities.rating import Rating
from src.rating.infrastructure.repositories.sqlite_repositories import (
    SqliteRatingsRepository,
    SqliteStationStatsRepository,
    SqliteUserProfileRepository,
)
from src.shared.persistence.sqlite_db import connect, init_schema


def test_sqlite_repositories_roundtrip(tmp_path):
    con = connect(tmp_path / "data" / "repo.db")
    init_schema(con)

    ratings_repo = SqliteRatingsRepository(con)
    stats_repo = SqliteStationStatsRepository(con)
    profile_repo = SqliteUserProfileRepository(con)

    now1 = datetime(2026, 1, 6, 10, 0)
    now2 = now1 + timedelta(minutes=5)

    r1 = Rating(
        rating_id="r1",
        user_id="u1",
        station_id="s1",
        stars=5,
        review="Great",
        created_at=now1,
        charged_within_last_30_days=True,
        is_flagged=False,
    )
    r2 = Rating(
        rating_id="r2",
        user_id="u2",
        station_id="s1",
        stars=1,
        review=None,
        created_at=now2,
        charged_within_last_30_days=True,
        is_flagged=True,
    )

    # Add + fetch
    ratings_repo.add(r1)
    ratings_repo.add(r2)

    fetched = ratings_repo.get_by_user_and_station("u1", "s1")
    assert fetched is not None
    assert fetched.stars == 5
    assert fetched.review == "Great"

    # Count per day
    assert ratings_repo.count_user_ratings_on_date("u1", date(2026, 1, 6)) == 1

    # List sorted by created_at desc (r2 newer)
    listed = ratings_repo.list_for_station("s1", limit=10)
    assert [r.rating_id for r in listed] == ["r2", "r1"]

    # Station stats: create/update/average
    stats = stats_repo.get_or_create("s1")
    assert stats.total_ratings == 0
    stats.total_ratings += 2
    stats.total_stars += 6
    stats_repo.save(stats)
    assert stats_repo.get_average_rating("s1") == 3.0

    # User profile: create/update
    profile = profile_repo.get_or_create("u1")
    assert profile.contribution_points == 0
    profile.contribution_points += 15
    profile.ratings_count += 1
    profile_repo.save(profile)

    profile2 = profile_repo.get_or_create("u1")
    assert profile2.contribution_points == 15
    assert profile2.ratings_count == 1

    con.close()
