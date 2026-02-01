from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class PostalCodeSearchInitiated(DomainEvent):
    postal_code: str
