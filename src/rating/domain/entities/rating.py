from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Rating:
    rating_id: str
    user_id: str
    station_id: str
    stars: int
    review: str | None
    created_at: datetime
    charged_within_last_30_days: bool
    is_flagged: bool = False
