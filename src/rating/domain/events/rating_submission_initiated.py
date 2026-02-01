from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class RatingSubmissionInitiated(DomainEvent):
    user_id: str
    station_id: str
    stars: int
