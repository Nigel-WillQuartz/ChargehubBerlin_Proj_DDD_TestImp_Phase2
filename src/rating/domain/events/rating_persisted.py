from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class RatingPersisted(DomainEvent):
    rating_id: str
    user_id: str
    station_id: str
