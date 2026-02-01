from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class ContributionPointsAwarded(DomainEvent):
    user_id: str
    points: int
