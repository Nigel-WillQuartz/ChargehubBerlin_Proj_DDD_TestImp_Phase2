from __future__ import annotations

from dataclasses import dataclass

from ...domain.ports.repositories import RatingSummaryPort
from ....rating.domain.ports.repositories import StationStatsRepository


@dataclass
class RatingSummaryACL(RatingSummaryPort):
    """Anti-Corruption Layer adapter to the Rating Management bounded context.

    Station Discovery is allowed to depend on a *port* (RatingSummaryPort). This ACL
    wraps the Rating context's repository implementation and exposes only the summary
    information that Station Discovery needs.
    """

    station_stats_repo: StationStatsRepository

    def get_average_rating(self, station_id: str) -> float:
        return float(self.station_stats_repo.get_average_rating(station_id))
