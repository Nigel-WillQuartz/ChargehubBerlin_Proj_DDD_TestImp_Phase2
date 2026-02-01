from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class BadgeEarned(DomainEvent):
    user_id: str
    badge_name: str
