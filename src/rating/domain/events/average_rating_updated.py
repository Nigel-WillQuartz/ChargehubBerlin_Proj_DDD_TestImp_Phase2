from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class AverageRatingUpdated(DomainEvent):
    station_id: str
    average_rating: float
