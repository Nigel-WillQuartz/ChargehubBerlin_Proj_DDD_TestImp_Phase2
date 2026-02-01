from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from ..entities.charging_station import ChargingStation


@dataclass(frozen=True)
class AvailabilityStatus:
    score: float
    category: str  # 'GREEN', 'RED', 'GRAY'

    @property
    def pin_color(self) -> str:
        # folium marker colors: green, red, gray
        return {
            "GREEN": "green",
            "RED": "red",
            "GRAY": "gray",
        }.get(self.category, "blue")


class AvailabilityService:
    """Approximate availability using operational status + capacity + peak hours.

    Real-time occupancy is not provided by the register dataset, so we model
    "availability" as a demand-adjusted capacity indicator.
    """

    def compute(self, station: ChargingStation, now: datetime | None = None) -> AvailabilityStatus:
        now = now or datetime.utcnow()

        # Base: operational -> positive, non-operational -> gray
        status_text = station.status.strip().lower()
        if status_text and (not status_text.startswith("in betrieb")) and status_text not in {"active", "unknown"}:
            return AvailabilityStatus(score=0.0, category="GRAY")

        # Capacity signal: more charging points => more likely to have an open spot
        points = max(int(station.charging_points or 0), 0)
        capacity = min(points / 8.0, 1.0)  # saturate at 8 points

        # Peak-hour adjustment: reduce availability during typical commuting peaks
        hour = now.hour
        peak = (7 <= hour <= 9) or (16 <= hour <= 19)
        peak_factor = 0.7 if peak else 1.0

        score = capacity * peak_factor

        # Category thresholds
        if score >= 0.5:
            cat = "GREEN"
        else:
            cat = "RED"

        return AvailabilityStatus(score=score, category=cat)
