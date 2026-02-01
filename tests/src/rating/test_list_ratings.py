from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from src.rating.application.use_cases.list_ratings import ListStationRatingsUseCase
from src.rating.domain.entities.rating import Rating


@dataclass
class _RatingsRepo:
    ratings: list[Rating]

    def list_for_station(self, station_id: str, limit: int = 50):
        # mimic real repo behavior: filter + limit
        out = [r for r in self.ratings if r.station_id == station_id]
        return out[:limit]


def test_list_station_ratings_formats_output():
    r1 = Rating(
        rating_id="r1",
        user_id="u1",
        station_id="s1",
        stars=5,
        review="Great",
        created_at=datetime(2026, 1, 6, 12, 30),
        charged_within_last_30_days=True,
        is_flagged=False,
    )
    r2 = Rating(
        rating_id="r2",
        user_id="u2",
        station_id="s1",
        stars=1,
        review=None,
        created_at=datetime(2026, 1, 5, 9, 5),
        charged_within_last_30_days=True,
        is_flagged=True,
    )

    uc = ListStationRatingsUseCase(_RatingsRepo([r1, r2]))
    dtos = uc.execute("s1", limit=10)

    assert len(dtos) == 2
    assert dtos[0].user_id == "u1"
    assert dtos[0].created_at == "2026-01-06 12:30"
    assert dtos[1].is_flagged is True
