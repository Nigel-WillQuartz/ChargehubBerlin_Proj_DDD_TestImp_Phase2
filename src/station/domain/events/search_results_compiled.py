from __future__ import annotations

from dataclasses import dataclass

from .domain_event import DomainEvent


@dataclass(frozen=True)
class SearchResultsCompiled(DomainEvent):
    postal_code: str
    results_count: int
