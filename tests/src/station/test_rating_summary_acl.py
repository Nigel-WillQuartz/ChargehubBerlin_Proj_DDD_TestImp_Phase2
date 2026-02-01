from __future__ import annotations

from dataclasses import dataclass

from src.station.infrastructure.acl.rating_summary_acl import RatingSummaryACL


@dataclass
class _StationStatsRepo:
    avg: float
    last_station_id: str | None = None

    def get_average_rating(self, station_id: str) -> float:
        self.last_station_id = station_id
        return self.avg


def test_rating_summary_acl_returns_float_and_delegates():
    stats_repo = _StationStatsRepo(avg=4.25)
    acl = RatingSummaryACL(station_stats_repo=stats_repo)

    out = acl.get_average_rating("station-123")

    assert out == 4.25
    assert isinstance(out, float)
    assert stats_repo.last_station_id == "station-123"
